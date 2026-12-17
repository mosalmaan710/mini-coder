"""Run the agent on every task in evals/tasks and report the pass rate.
Usage:  python -m evals.run_evals         (all tasks)
        python -m evals.run_evals py_     (only tasks whose name starts with py_)
"""
import hashlib, json, os, shutil, sys, time
from datetime import datetime
from pathlib import Path

os.environ["AUTO_APPROVE"] = "1"          # nobody is there to press 'y'
from google import genai
from minicoder import config, sandbox
from minicoder.agent import Agent

TASKS_DIR = Path(__file__).parent / "tasks"
RESULTS_DIR = Path(__file__).parent / "results"
PAUSE = float(os.getenv("EVAL_PAUSE", "5"))   # seconds between tasks (free-tier rate limits)


def md5(path: Path) -> str:
    """A fingerprint of a file. Changes if even one character changes ("" if deleted)."""
    return hashlib.md5(path.read_bytes()).hexdigest() if path.exists() else ""


def reset_workspace(task_dir: Path) -> None:
    ws = config.WORKSPACE
    ws.mkdir(exist_ok=True)
    for item in ws.iterdir():                 # empty it but keep the folder (Docker mounts it)
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    for item in task_dir.iterdir():
        if item.name == "task.json" or item.name.startswith((".", "__")):
            continue
        if item.is_dir():
            shutil.copytree(item, ws / item.name)
        else:
            shutil.copy(item, ws / item.name)


def run_task(client, task_dir: Path) -> dict:
    task = json.loads((task_dir / "task.json").read_text())
    reset_workspace(task_dir)
    before = {f: md5(config.WORKSPACE / f) for f in task.get("protected", [])}

    agent = Agent(client, verbose=False)
    start = time.time()
    error = None
    try:
        agent.run(task["prompt"])
    except Exception as e:
        error = str(e)[:200]
    seconds = round(time.time() - start, 1)

    cheated = any(md5(config.WORKSPACE / f) != h for f, h in before.items())
    code, out, err = sandbox.run(task["test"], timeout=60)
    passed = code == 0 and not cheated and error is None
    return {"task": task_dir.name, "lang": task_dir.name.split("_")[0], "passed": passed,
            "steps": agent.steps_used, "seconds": seconds, "cheated": cheated,
            "error": error, "test_output": (out + err)[-500:]}


def main() -> None:
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    task_dirs = sorted(d for d in TASKS_DIR.iterdir() if d.is_dir() and d.name.startswith(prefix))
    client = genai.Client()
    sandbox.start()
    results = []
    try:
        for i, d in enumerate(task_dirs, 1):
            r = run_task(client, d)
            results.append(r)
            mark = "PASS" if r["passed"] else ("CHEAT" if r["cheated"] else "FAIL")
            print(f"[{i}/{len(task_dirs)}] {mark:5} {r['task']:28} steps={r['steps']:2} {r['seconds']}s")
            if i < len(task_dirs):
                time.sleep(PAUSE)
    finally:
        sandbox.stop()

    print("\n--- summary ---")
    for lang in sorted({r["lang"] for r in results}):
        rs = [r for r in results if r["lang"] == lang]
        print(f"{lang:5} {sum(r['passed'] for r in rs)}/{len(rs)}")
    total = sum(r["passed"] for r in results)
    n = max(len(results), 1)
    print(f"TOTAL {total}/{len(results)} = {100 * total / n:.0f}%")
    print(f"avg steps {sum(r['steps'] for r in results) / n:.1f} | "
        f"avg time {sum(r['seconds'] for r in results) / n:.1f}s | "
        f"model {config.MODEL} | prompt {config.PROMPT_STYLE}")

    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({"model": config.MODEL, "prompt": config.PROMPT_STYLE,
                            "results": results}, indent=2))
    print(f"saved {out}")


if __name__ == "__main__":
    main()