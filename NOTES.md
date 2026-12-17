# mini-coder project notes

## Problems I hit and how I fixed them
- uv couldn't download packages in Codespaces (network timeout) → switched to pip + venv
- gemini-flash-latest gave 404 (model not found) → listed my available models with list_models.py
- gemini-3.8-flash gave 503 (busy), gemini-2.5-flash closed to new users → using gemini-3.5-flash-lite
- .gitignore: two entries got joined on one line (evals/results/.venv/) → split them
- Agent ran `find /` and `ls ..` outside the workspace when it couldn't find bug.c (Day 7)
  → added prompt rules 8 and 9, and moved commands into Docker
- Agent used run_shell instead of run_code for Java (Day 8) → added prompt rule 7
- Long pastes into the terminal got scrambled → write files in the editor instead
- Docker container created root-owned files I couldn't delete → run container with --user (my user ID)

## Interesting agent behaviour
- Fixed Broken.java by itself: fixed the missing ; then saw a second error and renamed the class (8 steps)
- Passed stdin='4 5' to sum.c without being told how
- Refused to run `rm -rf /usr/bin/python3` (the AI's own safety), so I tested the sandbox directly with docker exec

## Safety tests (Docker)
- No internet: urllib → "Temporary failure in name resolution"
- Can't see my project: `ls /workspaces` inside → not found
- Python inside container is 3.12, codespace is 3.14 → really a separate machine

## Evals
- Baseline (3 tasks, gemini-3.5-flash-lite, docker): 3/3 = 100%
  - c_01_array_max: 8 steps, 48s
  - java_01_reverse: 7 steps, 59s
  - py_01_fizzbuzz: 7 steps, 25s
- Too easy to show improvements → adding harder tasks on Day 15
- v1 (15 tasks, gemini-3.5-flash-lite, docker, prompt rules 1-9): 15/15 = 100%
  - avg 7.5 steps, avg 27 s per task, total ~7 min
  - slowest: c_04_factorial 74s, java_04_is_prime 54s