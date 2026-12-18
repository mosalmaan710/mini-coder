# mini-coder: Dev Log

My day-by-day diary of building a coding agent from scratch (Python + Gemini API),
with a Docker sandbox and an eval benchmark. Each day: what I did, problems, fixes, lessons.

Setup: GitHub Codespaces, Python 3.14, Gemini API (free tier), Docker.

---

## Day 1: Setup + first Gemini call
- Tried WSL on my Windows laptop: Ubuntu install kept looping, and the laptop has only 3.9 GB RAM.
  **Fix:** moved the whole project to GitHub Codespaces (Linux in the cloud).
- Stored the API key as a Codespaces secret (`GEMINI_API_KEY`), never in code or git.
- `uv` could not download packages from PyPI (timeouts).
  **Fix:** used plain `python -m venv .venv` + `pip install -r requirements.txt`.
- Bug: two lines in `.gitignore` got merged into one, so `.env` wasn't ignored. Split them.
- First call to Gemini worked (`day1.py`).
- **Lesson:** pick the environment that works, not the "ideal" one. Keep secrets out of git.

## Day 2: Choosing a model + tool calling basics
- `gemini-flash-latest` gave 404, `gemini-3.8-flash` gave 503 (busy), `gemini-2.5-flash`
  was "not available to new users".
- Wrote `list_models.py` to see which models my key can use. Settled on `gemini-3.5-flash-lite`.
- Bug: my one-liner failed with "client has been closed". The client must be saved in a
  variable before using it.
- Learned function calling: the model doesn't run code, it *asks* me to run a tool, and I send back the result.
- **Lesson:** model names and availability change; check what's actually available.

## Day 3: The agent loop
- Built the core loop: ask model -> run the tools it asks for -> send results back -> repeat
  until it answers with plain text.
- Keep the model's reply in history exactly as returned (it can carry hidden "thought signatures").
- **Lesson:** an "agent" is just an LLM in a loop with tools.

## Day 4: File tools + path safety
- Tools: `list_files`, `read_file` (with line numbers), `write_file`.
- `safe_path()` blocks path traversal (`../../etc/passwd`), so the agent stays in `workspace/`.
- `truncate()` cuts long outputs to 8000 chars so they don't flood the model.
- **Lesson:** every tool is an attack surface; validate inputs.

## Day 5: edit_file + run_shell
- `edit_file`: find-and-replace that must match **exactly once** (safer than rewriting whole files).
- `run_shell` with `subprocess`: returns stdout, stderr and exit code; timeout returns 124.
- `run_shell` needs user approval (y/N) before it runs.
- **Lesson:** give the model precise feedback (exit codes, errors) so it can fix its own mistakes.

## Day 6: CLI + first real task
- Built `cli.py`: a REPL with `/reset` and `/exit`.
- The agent wrote and ran a calculator program by itself.
- **Lesson:** a small working loop beats a big unfinished design.

## Day 7: System prompt + bug-fixing test
- Wrote the system prompt (rules for how the agent should work).
- Problem: `bug.c` didn't exist, so the agent ran `find /` and `ls ..` searching my whole system,
  then created its own `bug.c`.
  **Fix:** rule 8 (stay inside the workspace) and rule 9 (if a file is missing, ask the user).
- **Lesson:** agents take creative shortcuts; the shell can escape your folder.

## Day 8: Multi-language run_code (Python, C, C++, Java)
- `run_code` compiles and runs `.py`, `.c`, `.cpp`, `.java` (build files go in `.build/`), with stdin support.
- Problem: the agent used `run_shell` for Java instead of `run_code`.
  **Fix:** rule 7: always use run_code for single files.
- Bugs in `tools.py`: forgot to add run_code to TOOLS, then a missing `]`, then a duplicate `]`.
  **Fix:** pasted the whole bottom section cleanly; checked that 6 tools = 6 declarations.
- **Lesson:** small syntax slips break everything; verify with a quick check script.

## Day 9: Retries + robustness
- Rewrote `agent.py`: retry on 429/500/503 with backoff (wait 5s, then 10s, max 3 tries).
- Errors that aren't "busy" (like 404) are not retried.
- **Lesson:** cloud APIs fail sometimes; production code must expect it.

## Day 10: Docker sandbox
- Wrote a `Dockerfile` (Ubuntu 24.04 + python3, gcc, g++, Java 21).
- `sandbox.py` runs commands inside the container with `docker exec`.
- Limits: `--network none`, `--memory 512m`, `--cpus 1`, `--pids-limit 256`.
- **Lesson:** never run AI-written code directly on your machine.

## Day 11: Testing the sandbox
- The model refused to run `rm -rf` (good), so I tested the sandbox directly with `docker exec`.
- Confirmed no internet inside ("Temporary failure in name resolution").
- After `/exit`, `docker ps` was empty, so `stop()` cleans up correctly.
- **Lesson:** defence in depth: prompt rules + approval + sandbox, so no single layer has to be perfect.

## Day 12: README
- Wrote README.md: what it does, a mermaid diagram of the loop, a tools table, safety, how to run.

## Day 13: Eval harness
- Built `evals/run_evals.py`: each task is a folder with `task.json` (prompt + test command).
- Protected files: MD5 fingerprint before and after; if the agent edits them, it's cheating = FAIL.
- Problem: pasting a long heredoc into the terminal scrambled the files.
  **Fix:** wrote `make_tasks.py` in the editor to generate the tasks.
- **Lesson:** "it works" is not a measurement; benchmarks are.

## Day 14: First eval run (3/3) + file ownership bug
- First run: 3/3 (Python, C, Java).
- Problem: files created inside the container were owned by root, so I couldn't edit or delete them.
  **Fix:** run the container with `--user uid:gid` (least privilege); cleaned up with `sudo rm -rf workspace`.
- **Lesson:** containers run as root by default; that's a security and usability problem.

## Day 15: 15-task benchmark
- Added 12 tasks (5 per language): hidden bug in another file, protected headers,
  stdin input, `==` vs `.equals()` in Java, a TODO to fill, etc.
- `verify_tasks.py` checks every task FAILS before the agent touches it (otherwise it measures nothing).
- **Result: 15/15 = 100%**, avg 7.5 steps, avg 27s per task (slowest: c_04 74s, java_04 54s).

---

## Day 16: Experiments (ablation + model comparison)

### Results
| Model | Prompt | Pass | Avg steps | Avg time | Notes |
|---|---|---|---|---|---|
| gemini-3.5-flash-lite | full (rules 1-9) | 15/15 | 7.5 | 27.0s | baseline (Day 15) |
| gemini-3.5-flash-lite | bare (no rules) | 14/15 | 8.7 | 25.7s | failed java_01_reverse |
| gemini-3.1-flash-lite | full | 12/15 | 6.7 | 12.6s | all 3 fails were 429 rate-limit errors, not wrong answers |
| gemini-3.5-flash / 3.6-flash | full | - | - | - | could not run: free-tier quota is 20 requests/day |

### 1. Ablation test: do my prompt rules help?
- Removed rules 1-9 and used a one-line "bare" prompt.
- Bare prompt: 14/15 (vs 15/15) and 8.7 steps (vs 7.5), about 16% more steps.
- Conclusion: the rules made the agent a bit more reliable and more efficient.
- Caveat: a 1-task difference is small and could be random; would need repeated runs to be sure.

### 2. Model comparison
- gemini-3.1-flash-lite was about 2x faster (12.6s vs 27s per task).
- It passed every task that was not interrupted by a rate limit (12/12).
- Trade-off: the faster model sends requests faster, so it hits the per-minute free-tier limit.
- Bigger models (3.5-flash, 3.6-flash) answered a simple "hi", but the free tier allows only
  ~20 requests/day, while one eval run needs ~120 requests (15 tasks x ~8 steps).
  So they cannot be benchmarked on the free tier.

### 3. Bugs and lessons
- Bug: the Gemini API call had no timeout, so a stuck request made the eval hang forever.
  **Fix:** added API_TIMEOUT (90s) in config.py, plus a retry on timeout in agent.py call_model().
- A long copy-paste of agent.py got cut off, so `run` was missing ("'Agent' object has no attribute 'run'").
  Found it with `grep -n "def " minicoder/agent.py`.
- Lesson: a FAIL can mean "the model was wrong" OR "the infrastructure failed" (rate limit,
  timeout). I first misread the 3.1-flash-lite fails as model mistakes; the saved error
  messages showed they were 429s. Always check the error before drawing conclusions.
- Lesson: for an agent, cost (API calls per task) and rate limits matter as much as accuracy.

### New code today
- config.py: PROMPT_STYLE (full/bare) and API_TIMEOUT settings
- agent.py: BARE_PROMPT, request timeout, retry on timeout
- run_evals.py: prints avg steps/time/model/prompt; saves "prompt" in the results JSON
- evals/compare.py: prints all saved runs side by side