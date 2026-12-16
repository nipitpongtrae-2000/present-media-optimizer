"""results.json -> token_runs.csv (one row per case x approach x step)."""
import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
d = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
kinds = {c["case"]: {f"edit{e['k']}": e["kind"] for e in c["edits"]} for c in d["cases"]}
agg = defaultdict(lambda: [0, 0, 0, 0])
for c in d["calls"]:
    a = agg[(c["case"], c["approach"], c["phase"])]
    a[0] += 1; a[1] += c["input"]; a[2] += c["cached"]; a[3] += c["output"]
# price of a cache read relative to fresh input: 0.1 on most models, 0.05 on Opus 5.5 / Sonnet 5.5
# (platform.claude.com/docs/en/build-with-claude/prompt-caching). Pass e.g. --cache-read 0.05
import sys
CACHE_READ = float(sys.argv[sys.argv.index("--cache-read") + 1]) if "--cache-read" in sys.argv else 0.1
rows = []
for (case, ap, ph), (n, i, ca, o) in sorted(agg.items()):
    rows.append(dict(case=case, approach=ap, step=ph, step_order=0 if ph == "create" else int(ph[4:]),
                     kind="create" if ph == "create" else kinds[case][ph], calls=n, input=i, cached=ca, output=o,
                     tokens=i + o, cost=round((i - ca) + CACHE_READ * ca + 5 * o)))
with open(HERE / "token_runs.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for ap in sorted({r["approach"] for r in rows}):
    mine = [r for r in rows if r["approach"] == ap]
    cr = [r for r in mine if r["step"] == "create"]; ed = [r for r in mine if r["step"] != "create"]
    print(f"{ap:15} create {sum(r['tokens'] for r in cr):>8,} cost {sum(r['cost'] for r in cr):>8,} | "
          f"per edit {sum(r['tokens'] for r in ed) // len(ed):>6,} cost {sum(r['cost'] for r in ed):>8,} | calls {sum(r['calls'] for r in mine)}")
