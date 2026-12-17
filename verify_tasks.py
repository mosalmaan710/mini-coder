"""Checks every eval task is really broken (its test must FAIL before the agent runs)."""
import json, shutil, subprocess
from pathlib import Path

for task_dir in sorted(Path("evals/tasks").iterdir()):
    if not task_dir.is_dir():
        continue
    test = json.loads((task_dir / "task.json").read_text())["test"]
    shutil.rmtree("/tmp/verify", ignore_errors=True)
    shutil.copytree(task_dir, "/tmp/verify")          # test a copy, keep the task clean
    r = subprocess.run(["bash", "-c", test], cwd="/tmp/verify",
                       capture_output=True, text=True, timeout=60)
    status = "OK (fails)" if r.returncode != 0 else "PROBLEM: already passes!"
    print(f"{task_dir.name:24} {status}")