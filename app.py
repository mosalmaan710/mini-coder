"""mini-coder web UI (a ChatGPT-style chat page for the agent).
Run:  streamlit run app.py
"""
import streamlit as st
from google import genai
from minicoder import config, sandbox
from minicoder.agent import Agent

st.set_page_config(page_title="mini-coder", page_icon="🤖", layout="wide")

MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"]
EXAMPLES = [
    "Write a Python program that prints the first 10 prime numbers, then run it",
    "Write a C program that reverses a string, then compile and run it",
    "Write a Java class that checks if a word is a palindrome, then run it",
]
LANG = {".py": "python", ".c": "c", ".h": "c", ".cpp": "cpp", ".java": "java",
        ".json": "json", ".md": "markdown", ".txt": "text"}


@st.cache_resource
def setup():
    """Runs ONCE (not on every click): start the Docker sandbox and the Gemini client."""
    config.WORKSPACE.mkdir(exist_ok=True)
    sandbox.start()
    return genai.Client()


class UIAgent(Agent):
    """The same agent, but its tool-call messages go to the web page instead of the terminal."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.box = None     # where to show tool calls (a box on the page)
        self.lines = []     # remember them, to show again later

    def log(self, msg: str) -> None:
        msg = msg.strip()
        self.lines.append(msg)
        if self.box is not None:
            self.box.text(msg)


def workspace_files() -> list[str]:
    files = [p for p in config.WORKSPACE.rglob("*")
             if p.is_file() and ".build" not in p.parts and not p.name.endswith(".class")]
    return sorted(str(p.relative_to(config.WORKSPACE)) for p in files)


client = setup()

# st.session_state = memory that survives between clicks (the page re-runs on every click)
if "messages" not in st.session_state:
    st.session_state.messages = []      # what's shown on screen
    st.session_state.history = []       # what the model sees (Gemini format)

# ---------------- sidebar ----------------
with st.sidebar:
    st.title("🤖 mini-coder")
    st.caption("A coding agent built from scratch")
    if st.button("➕ New chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history = []
        st.rerun()

    st.subheader("⚙️ Settings")
    model = st.selectbox("Model", MODELS)
    prompt_style = st.radio("System prompt", ["full", "bare"], horizontal=True,
                            help="full = my rules 1-9, bare = no rules (ablation test)")
    allow_shell = st.toggle("Allow shell commands (run_shell)", value=True,
                            help="Off = the agent can still read/write files and run code, but not run_shell")

    st.subheader("🛡️ Sandbox")
    if config.SANDBOX == "docker":
        st.success("Docker: no network, 512 MB RAM, 1 CPU", icon="🐳")
    else:
        st.warning("Running locally (no sandbox)")
    st.caption(f"Messages in memory: {len(st.session_state.history)}")

task = st.chat_input("Ask mini-coder to write, fix or run code...")
task = task or st.session_state.pop("pending", None)

# ---------------- main page ----------------
chat_tab, files_tab = st.tabs(["💬 Chat", "📁 Workspace files"])

with files_tab:
    files = workspace_files()
    if not files:
        st.info("No files yet. Ask the agent to write some code!")
    else:
        name = st.selectbox("File", files)
        path = config.WORKSPACE / name
        st.code(path.read_text(errors="replace"), language=LANG.get(path.suffix, "text"),
                line_numbers=True)

with chat_tab:
    # draw the conversation so far
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            if m.get("tools"):
                with st.expander(f"🔧 {m['steps']} steps, {len(m['tools']) // 2} tool calls"):
                    st.text("\n".join(m["tools"]))
            st.markdown(m["content"])

    # empty chat: show example tasks (like ChatGPT's suggestions)
    if not st.session_state.messages and not task:
        st.markdown("### What should I code today?")
        st.caption("I write, run and fix code in Python, C, C++ and Java, inside a Docker sandbox.")
        for ex in EXAMPLES:
            if st.button(ex, use_container_width=True):
                st.session_state.pending = ex
                st.rerun()

if task:
    st.session_state.messages.append({"role": "user", "content": task})
    with chat_tab:
        with st.chat_message("user"):
            st.markdown(task)

        with st.chat_message("assistant"):
            config.PROMPT_STYLE = prompt_style
            agent = UIAgent(client, model=model, approve=lambda name, args: allow_shell)
            agent.history = st.session_state.history    # continue the same conversation

            status = st.status("Working...", expanded=True)
            agent.box = status
            try:
                reply = agent.run(task)
                status.update(label=f"Done in {agent.steps_used} steps", state="complete",
                              expanded=False)
            except Exception as e:      # API errors, rate limits, timeouts
                reply = f"⚠️ API error: {e}"
                status.update(label="Failed", state="error", expanded=False)
            st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply,
                                      "tools": agent.lines, "steps": agent.steps_used})
    st.rerun()      # redraw so the new files show up in the Files tab