"""mini-coder web app: the backend (an API the web page talks to).
Run:  uvicorn minicoder.server:app --port 8000
"""
import json
import queue
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from google import genai
from pydantic import BaseModel

from minicoder import config, sandbox, tools
from minicoder.agent import Agent

STATIC = Path(__file__).parent / "static"
RESULTS = Path(__file__).parent.parent / "evals" / "results"
MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"]

# This app has one user (you), so one conversation is kept in memory.
state = {"client": None, "history": [], "transcript": []}
pending = {}                    # approval id -> {"event": ..., "allow": ...}
busy = threading.Lock()         # only one agent run at a time


@asynccontextmanager
async def lifespan(app):
    """Runs once when the server starts (before yield) and once when it stops (after)."""
    config.WORKSPACE.mkdir(exist_ok=True)
    sandbox.start()
    state["client"] = genai.Client()
    yield
    sandbox.stop()


app = FastAPI(title="mini-coder", lifespan=lifespan)


class WebAgent(Agent):
    """The same agent, but every tool call is sent to the web page as an event."""
    def __init__(self, *args, emit, **kwargs):
        super().__init__(*args, verbose=False, **kwargs)
        self.emit = emit

    def execute(self, name: str, args: dict) -> str:
        self.emit({"type": "tool", "name": name, "args": args})
        result = super().execute(name, args)
        self.emit({"type": "result", "name": name, "text": result[:4000]})
        return result


class ChatIn(BaseModel):
    message: str
    model: str = MODELS[0]
    prompt: str = "full"
    auto_approve: bool = False


class ApproveIn(BaseModel):
    id: str
    allow: bool


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/info")
def info():
    return {"models": MODELS, "default_model": config.MODEL if config.MODEL in MODELS else MODELS[0],
            "sandbox": config.SANDBOX, "transcript": state["transcript"]}


@app.post("/api/chat")
def chat(req: ChatIn):
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "The agent is still working on the last task.")
    events = queue.Queue()          # the agent thread puts events in, the web page reads them out
    tool_log = []                   # saved so the chat looks the same after a page refresh

    def emit(event: dict) -> None:
        if event["type"] in ("tool", "result"):
            tool_log.append(event)
        events.put(event)

    def approve(name: str, args: dict) -> bool:
        """Called by the agent before run_shell. Waits for you to click Allow or Deny."""
        if req.auto_approve:
            return True
        aid = uuid.uuid4().hex[:8]
        pending[aid] = {"event": threading.Event(), "allow": False}
        events.put({"type": "approve", "id": aid, "name": name, "args": args})
        pending[aid]["event"].wait(timeout=300)      # 5 minutes, then treat as "deny"
        return pending.pop(aid)["allow"]

    def work() -> None:
        state["transcript"].append({"role": "user", "text": req.message})
        msg = {"role": "assistant", "text": "", "steps": 0, "tools": tool_log, "error": False}
        try:
            config.PROMPT_STYLE = req.prompt
            agent = WebAgent(state["client"], model=req.model, approve=approve, emit=emit)
            agent.history = state["history"]          # continue the same conversation
            msg["text"] = agent.run(req.message)
            msg["steps"] = agent.steps_used
            events.put({"type": "reply", "text": msg["text"], "steps": msg["steps"]})
        except Exception as e:                        # API errors, rate limits, timeouts
            msg["text"], msg["error"] = f"API error: {e}", True
            events.put({"type": "error", "text": msg["text"]})
        finally:
            state["transcript"].append(msg)
            events.put(None)                          # "no more events"
            busy.release()

    threading.Thread(target=work, daemon=True).start()

    def stream():
        # one JSON object per line, sent the moment it happens
        while (event := events.get()) is not None:
            yield json.dumps(event, default=str) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.post("/api/approve")
def approve_tool(req: ApproveIn):
    if req.id not in pending:
        raise HTTPException(404, "Nothing is waiting for approval.")
    pending[req.id]["allow"] = req.allow
    pending[req.id]["event"].set()
    return {"ok": True}


@app.post("/api/reset")
def reset():
    if busy.locked():
        raise HTTPException(409, "Wait for the agent to finish first.")
    state["history"].clear()
    state["transcript"].clear()
    return {"ok": True}


@app.get("/api/files")
def files():
    found = [p for p in config.WORKSPACE.rglob("*")
             if p.is_file() and ".build" not in p.parts and not p.name.endswith(".class")]
    return [{"path": str(p.relative_to(config.WORKSPACE)), "size": p.stat().st_size}
            for p in sorted(found)]


@app.get("/api/file")
def file(path: str):
    try:
        p = tools.safe_path(path)                     # same path-traversal guard as the agent
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not p.is_file():
        raise HTTPException(404, "File not found")
    return {"path": path, "content": p.read_text(errors="replace")}


@app.get("/api/evals")
def evals():
    runs = []
    for f in sorted(RESULTS.glob("*.json")):
        data = json.loads(f.read_text())
        rs = data["results"]
        n = max(len(rs), 1)
        runs.append({"run": f.stem, "model": data["model"], "prompt": data.get("prompt", "full"),
                     "passed": sum(r["passed"] for r in rs), "total": len(rs),
                     "avg_steps": round(sum(r["steps"] for r in rs) / n, 1),
                     "avg_time": round(sum(r["seconds"] for r in rs) / n, 1),
                     "tasks": [{"task": r["task"], "passed": r["passed"],
                                "error": bool(r.get("error"))} for r in rs]})
    return runs