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
h
