"""Compare all saved eval runs side by side.  Run: python -m evals.compare"""
import json
from pathlib import Path

RESULTS_DIR = Path(__file__).parent / "results"

print(f"{'run':17} {'model':24} {'prompt':6} {'pass':>6} {'avg steps':>9} {'avg time':>9}")
print("-" * 76)
for f in sorted(RESULTS_DIR.glob("*.json")):
    data = json.loads(f.read_text())
    rs = data["results"]
    n = max(len(rs), 1)
    passed = sum(r["passed"] for r in rs)
    steps = sum(r["steps"] for r in rs) / n
    secs = sum(r["seconds"] for r in rs) / n
    print(f"{f.stem:17} {data['model']:24} {data.get('prompt', 'full'):6} "
          f"{passed:>3}/{len(rs):<2} {steps:>9.1f} {secs:>8.1f}s")