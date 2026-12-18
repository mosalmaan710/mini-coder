# mini-coder

A coding agent I built from scratch in Python. You give it a task in plain
English and it reads, writes, edits, compiles and runs code in **Python, C,
C++ and Java**, fixing its own errors until the code works. Every command it
runs happens inside a locked Docker container.

## How it works

The agent is a loop:

1. My code sends the conversation to the Gemini model, along with a list of tools it can use.
2. The model either asks for a tool (like `read_file` or `run_code`) or gives a final answer.
3. If it asks for a tool, my code runs it safely and sends the result back.
4. This repeats until the model answers without asking for a tool (or hits a 25-step limit).

The model never runs anything itself. It can only ask, and my code decides what actually happens.

```mermaid
flowchart LR
    U[You] -->|task| A[agent.py loop]
    A -->|history + tool list| M[Gemini]
    M -->|tool request| A
    A --> T[tools.py]
    T -->|files| W[(workspace/)]
    T -->|commands| S[sandbox.py]
    S -->|docker exec| D[Docker container<br/>no network, 512 MB, 1 CPU]
    D --> W
    A -->|final answer| U
```

## Tools

| Tool | What it does |
|---|---|
| `list_files` | Lists files in the workspace |
| `read_file` | Reads a file with line numbers |
| `write_file` | Creates or overwrites a file |
| `edit_file` | Find-and-replace that must match exactly once |
| `run_code` | Compiles and runs `.py`, `.c`, `.cpp`, `.java` (with optional input) |
| `run_shell` | Runs a shell command (needs my approval) |

## Safety

- **Workspace only:** every file path is checked so the agent can't leave `workspace/` (blocks things like `../../etc/passwd`)
- **Approval:** shell commands need a `y` from me before they run
- **Docker sandbox:** commands run in a container with no internet, 512 MB RAM, 1 CPU and a process limit, and only the workspace is shared
- **Timeouts:** anything running over 30 seconds is killed
- **Errors as feedback:** a failed tool returns an error message to the model instead of crashing the agent
- **Retries:** if the API is busy (429/503) it waits and retries

## Run it

```bash
git clone https://github.com/mosalmaan710/mini-coder.git
cd mini-coder
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY=your-key
cp .env.example .env
docker build -t minicoder-sandbox .
python -m minicoder.cli
```

## Results

Benchmark: 15 tasks (5 Python, 5 C, 5 Java) — fixing bugs, filling TODOs, reading stdin.
Each task has a test; protected files are fingerprinted (MD5) so the agent can't cheat by editing tests.

| Model | Prompt | Pass | Avg steps | Avg time |
|---|---|---|---|---|
| gemini-3.5-flash-lite | full rules | **15/15** | 7.5 | 27s |
| gemini-3.5-flash-lite | bare (no rules) | 14/15 | 8.7 | 26s |

- **Ablation:** removing the prompt rules cost one task and ~16% more steps.
- **Speed:** gemini-3.1-flash-lite was ~2x faster, but hit free-tier rate limits.
- Full experiment notes: [NOTES.md](NOTES.md)

Run it yourself: `python -m evals.run_evals`, then `python -m evals.compare`

## What I learned

- An agent is just an LLM in a loop with tools — the hard part is making it safe and reliable.
- Defence in depth: prompt rules + human approval + Docker sandbox (no network, memory/CPU limits, non-root user).
- Measure, don't guess: a benchmark showed what actually helped (and what didn't).
- Real-world failures are often infrastructure, not the model: timeouts, rate limits, quotas.
- Full day-by-day dev log with every bug and fix: [NOTES.md](NOTES.md)

---

## UI Session 1: Streamlit chat page (first version)
- Built `app.py` with Streamlit: chat bubbles, example tasks, live tool calls in a "Working..." box,
  sidebar (New chat, model picker, full/bare prompt, shell on/off), Workspace files tab, dark theme.
- 3 Streamlit ideas I learned:
  - the whole script re-runs on every click
  - `st.session_state` = memory that survives re-runs (chat + model history)
  - `@st.cache_resource` = run once (start the Docker sandbox + Gemini client only once)
- `UIAgent` reuses my Agent class unchanged; it only overrides `log()` to show tool calls on the page (inheritance).
- First real run: the agent did 8 tool calls, then hit `503 UNAVAILABLE` (Google overloaded).
  The retry code tried 3 times and showed a clean error instead of crashing. Switched to gemini-3.1-flash-lite and it finished.
- Observation: the lite model sometimes acts like a chatbot ("here's how to run it yourself")
  instead of running the code itself, even with rule 3. Asking "run it" fixed it.
- Limitation: approval was only an on/off switch (pausing the loop for a button needed a different design).

## UI Session 2: custom web app (FastAPI + HTML/CSS/JS)
Replaced Streamlit with a real web app, built the way ChatGPT/Claude-style apps work.

### Architecture
- **Backend** `minicoder/server.py` (FastAPI): my agent behind an API.
  | Endpoint | What it does |
  |---|---|
  | `POST /api/chat` | runs a task, streams events live |
  | `POST /api/approve` | Allow / Deny a shell command |
  | `POST /api/reset` | new chat |
  | `GET /api/files`, `/api/file` | list / open workspace files (uses `safe_path`) |
  | `GET /api/evals` | benchmark results for the dashboard |
  | `GET /api/info` | models, sandbox mode, saved chat |
- **Frontend** `minicoder/static/index.html`: one page of HTML + CSS + JavaScript.
- Run: `uvicorn minicoder.server:app --port 8000`, open port 8000.

### How it works
- **Streaming:** the server sends each event the moment it happens (`tool` → `result` → `reply`),
  one JSON object per line (NDJSON), so tool cards appear live.
- **Approve/Deny buttons with threads:** the agent runs in a background thread. Before `run_shell`,
  it waits on a `threading.Event` until my click reaches `/api/approve`. Auto-approve after 5 min = deny.
- **WebAgent** overrides only `execute()` to announce each tool call. Agent class still unchanged.
- **One run at a time:** a lock returns "agent is busy" if I send a second task too early.
- **Chat survives refresh:** the server keeps a transcript; the page redraws it on load.
- **Security:** model output is rendered as markdown but sanitized with DOMPurify (model text is untrusted);
  user text uses `textContent`; file viewer goes through the same `safe_path` guard
  (tested: `../../etc/passwd` → 400 "outside the workspace").

### Features
- Chat with live tool cards (Wrote / Ran / Shell, with ✓ exit 0 or ✕), code highlighting + Copy button
- Model dropdown, Rules/Bare toggle, Auto-approve switch, Enter to send
- Workspace files page with syntax-highlighted viewer
- **4 themes** (just CSS variables): Ember (warm), Midnight (dark), Forest (green), Mono (black/orange); choice is saved
- **Dashboard** (bento cards): hero banner, KPI cards (best pass rate, avg steps, avg time, tasks),
  bar chart of every benchmark run, "latest run" dot grid (passed / wrong / API error), table of all runs

### Problems + fixes
- Copy-pasting long files from chat sometimes got cut off → always check the last line
  (`tail -1 file`) after pasting.
- Downloading + dragging files into the codespace was confusing → created files with `code <path>` and pasted instead.

## Challenge test: library.py (5 hidden bugs)
- Task: "library.py has several bugs. Run it, fix the real cause, keep going until ALL TESTS PASSED.
  Do not change the tests."
- Model: gemini-3.5-flash-lite, rules on
- Result: found and fixed **all 5 bugs**:
  1. mutable default argument `tags=[]` shared between books
  2. `//` integer division (4.5 became 4)
  3. off-by-one in the late fine (`- 1`)
  4. sort order (lowest first → `reverse=True`)
  5. deleting from a dict while looping over it
- ALL TESTS PASSED: yes   Steps: __   Tests untouched (diff check): __
- My review of fix 1: __ (correct `tags if tags is not None else []` / or `self.tags = []`, which passes the tests but drops passed-in tags)
- Lessons:
  - Never trust the agent's own report — verify by running the tests and diffing the protected part.
  - Passing tests ≠ correct code; tests only check what they check, so human review still matters.

## How to run

### What you need
- A free **Gemini API key** from [Google AI Studio](https://aistudio.google.com) → *Get API key*
- **Docker** (already included in GitHub Codespaces)
- **Python 3.10+**

### Option A: GitHub Codespaces (easiest, nothing to install)

1. **Add your key as a secret:** GitHub → *Settings* → *Codespaces* → *Secrets* → *New secret*
   - Name: `GEMINI_API_KEY`
   - Value: your key
   - Repository access: this repo
2. **Open a codespace:** on this repo, click **Code** → **Codespaces** → **Create codespace on main**.
3. **Set up Python** (in the codespace terminal):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Create the settings file:**
   ```bash
   cp .env.example .env
   ```
   It contains:
   ```
   MODEL=gemini-3.5-flash-lite
   SANDBOX=docker
   ```
5. **Build the sandbox image** (once, about 3 minutes):
   ```bash
   docker build -t minicoder-sandbox .
   ```

### Option B: your own Linux / macOS machine

Same steps 3–5 as above, after cloning the repo and setting your key:
```bash
git clone https://github.com/mosalmaan710/mini-coder.git
cd mini-coder
export GEMINI_API_KEY="your-key-here"
```
Docker Desktop must be running.

### Run the web app 🌐

```bash
uvicorn minicoder.server:app --port 8000
```
Wait for `Application startup complete`, then open **http://localhost:8000**.
In Codespaces: click **Open in Browser** in the popup, or go to the **Ports** tab → **8000** → 🌐.

What you can do:
- **Chat:** type a task (or click a suggestion) and watch each tool call live
- **Allow / Deny:** approve shell commands before they run (or tick *Auto-approve shell*)
- **Workspace files:** see the code the agent wrote
- **Dashboard:** benchmark results as charts
- **Themes:** 4 colour themes at the bottom of the sidebar

Stop the server with `Ctrl + C`.

### Run it in the terminal 💻

```bash
python -m minicoder.cli
```
Type a task, for example:
```
Write a C program that finds all prime numbers below 50, then compile and run it
```
Commands: `/reset` (new conversation) · `/exit` (quit and remove the sandbox container).
If it asks `Allow run_shell(...)? [y/N]`, type `y` to allow.

> Don't run the web app and the terminal version at the same time: they share one sandbox container.

### Run the benchmark 📊

```bash
python -m evals.run_evals                          # all 15 tasks (~7 min, ~120 API calls)
python -m evals.run_evals py_02                    # just one task
PROMPT=bare python -m evals.run_evals              # ablation: no prompt rules
MODEL=gemini-3.1-flash-lite python -m evals.run_evals   # try another model
python -m evals.compare                            # compare all saved runs
```

### Troubleshooting

| Problem | Fix |
|---|---|
| `429 RESOURCE_EXHAUSTED` | Free-tier limit reached: wait, or switch to `gemini-3.1-flash-lite` |
| `503 UNAVAILABLE` | Google is busy: the agent retries 3 times; try again or switch model |
| `(.venv)` missing in the terminal | `source .venv/bin/activate` |
| Sandbox container stuck | `docker rm -f minicoder-sandbox` |
| Port 8000 doesn't open | Codespaces → **Ports** tab → 8000 → 🌐 |