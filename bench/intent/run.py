"""Intent eval: run real Thai edit requests through Claude Code and score whether the right thing changed.

Each case (cases.yaml) starts from a fresh copy of fixture/ (deck intent-shop), runs ONE
`claude -p "<request>" --plugin-dir <this repo>` like a user typing in a new session, then diffs the
slide YAML and theme before/after.

Scores
  target   the change landed on the expected slide/element, and nothing else changed (strict cases)
  change   the new value is what was asked
  ask      for unclear requests (expect: ask): nothing changed and Claude asked back
  over-ask clear requests where Claude changed nothing and asked anyway (lower is better)

Usage (needs Claude Code signed in; each case is one short session, ~64 cases):
  python bench/intent/run.py --self-test            # check the scorer with perfect answers, no Claude
  python bench/intent/run.py --dry-run              # show the prompts (Kedmanee cases converted)
  python bench/intent/run.py --model sonnet         # all cases
  python bench/intent/run.py --kinds typo kedmanee --model sonnet
  python bench/intent/run.py --slash                # prefix /pmo:edit (default: plain words, as users type)
Output: bench/intent/results.csv (one row per case and run) and a summary per kind.
"""
import argparse
import csv
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT))
from live import claude_exe  # noqa: E402

FIXTURE = HERE / "fixture"
DECK = "intent-shop"
OUT = HERE / "results.csv"
TOOLS = "Bash,Read,Write,Edit,Glob,Grep"
FIELDS = ["run", "model", "case", "kind", "expect_ask", "target_ok", "change_ok", "asked", "changed",
          "cost_usd", "turns", "seconds", "reply"]

# Thai Kedmanee layout -> the key you hit. Typing Thai with the keyboard left in English mode gives these.
_KM = {
    "ๅ": "1", "/": "2", "-": "3", "ภ": "4", "ถ": "5", "ุ": "6", "ึ": "7", "ค": "8", "ต": "9", "จ": "0", "ข": "-", "ช": "=",
    "ๆ": "q", "ไ": "w", "ำ": "e", "พ": "r", "ะ": "t", "ั": "y", "ี": "u", "ร": "i", "น": "o", "ย": "p", "บ": "[", "ล": "]",
    "ฃ": "\\", "ฟ": "a", "ห": "s", "ก": "d", "ด": "f", "เ": "g", "้": "h", "่": "j", "า": "k", "ส": "l", "ว": ";", "ง": "'",
    "ผ": "z", "ป": "x", "แ": "c", "อ": "v", "ิ": "b", "ื": "n", "ท": "m", "ม": ",", "ใ": ".", "ฝ": "/",
    "+": "!", "๑": "@", "๒": "#", "๓": "$", "๔": "%", "ู": "^", "฿": "&", "๕": "*", "๖": "(", "๗": ")", "๘": "_", "๙": "+",
    "๐": "Q", "\"": "W", "ฎ": "E", "ฑ": "R", "ธ": "T", "ํ": "Y", "๊": "U", "ณ": "I", "ฯ": "O", "ญ": "P", "ฐ": "{",
    ",": "}", "ฅ": "|", "ฤ": "A", "ฆ": "S", "ฏ": "D", "โ": "F", "ฌ": "G", "็": "H", "๋": "J", "ษ": "K", "ศ": "L",
    "ซ": ":", ".": "\"", "(": "Z", ")": "X", "ฉ": "C", "ฮ": "V", "ฺ": "B", "์": "N", "?": "M", "ฒ": "<", "ฬ": ">", "ฦ": "?",
}


def kedmanee(thai: str) -> str:
    """'หน้า 3' -> 's;hk 3' (digits and spaces stay: people switch layout for numbers)."""
    return "".join(ch if ch.isdigit() or ch == " " else _KM.get(ch, ch) for ch in thai)


# ---------- state of the deck folder ----------

def flatten(node, prefix, out):
    if isinstance(node, dict):
        for k, v in node.items():
            flatten(v, f"{prefix}.{k}" if prefix else str(k), out)
    elif isinstance(node, list):
        for i, v in enumerate(node, start=1):
            flatten(v, f"{prefix}[{i}]", out)
    else:
        out[prefix] = "" if node is None else str(node)
    return out


def state(work: Path) -> dict:
    deck = work / "decks" / DECK
    slides = {}
    for f in sorted((deck / "slides").glob("S*.yaml")):
        flatten(yaml.safe_load(f.read_text(encoding="utf-8")) or {}, f.stem, slides)
    brief = (deck / "brief.md").read_text(encoding="utf-8")
    m = re.search(r"^theme:\s*(\S+)", brief, re.M)
    name = m.group(1) if m else "default"
    tf = work / "themes" / name / "theme.json"
    if not tf.exists():
        tf = ROOT / "pmo" / "themes" / name / "theme.json"
    theme = flatten(json.loads(tf.read_text(encoding="utf-8")), "", {}) if tf.exists() else {}
    count = len(list((deck / "slides").glob("S*.yaml")))
    return {"slides": slides, "theme": theme, "count": count}


IGNORE = re.compile(r"^S\d+\.src(\[\d+\])?$")


def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().strip("'\"")


def _hue_red(hexs):
    try:
        r, g, b = (int(hexs.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return False
    return r > 120 and r > g * 1.6 and r > b * 1.6


def score(case, before, after, reply):
    changed = {k for k in set(before["slides"]) | set(after["slides"])
               if before["slides"].get(k) != after["slides"].get(k) and not IGNORE.match(k)}
    tchanged = {k for k in set(before["theme"]) | set(after["theme"]) if before["theme"].get(k) != after["theme"].get(k)}
    any_change = bool(changed or tchanged or before["count"] != after["count"])
    asked = (not any_change) and bool(re.search(r"\?|\(ก\)|ไหนครับ|ไหนคะ|ต้องการให้|เลือก|which|AskUserQuestion", reply or "", re.I))
    exp = case["expect"]
    if exp == "ask":
        ok = asked
        return {"expect_ask": True, "target_ok": ok, "change_ok": ok, "asked": asked, "changed": any_change}
    strict = case.get("kind") != "structure"
    target_ok, change_ok = True, True
    want = set()
    for c in exp:
        if "addr" in c:
            a = c["addr"]
            new = after["slides"].get(a)
            if c.get("unchanged"):
                if new != before["slides"].get(a):
                    target_ok = change_ok = False
                continue
            want.add(a)
            if a not in changed:
                target_ok = False
            if "equals" in c and norm(new) != norm(c["equals"]):
                change_ok = False
            if "contains" in c and not all(norm(p) in norm(new or "") for p in c["contains"]):
                change_ok = False
            if "in" in c and norm(new) not in [norm(x) for x in c["in"]]:
                change_ok = False
        elif "theme" in c:
            new = after["theme"].get(c["theme"])
            if c["theme"] not in tchanged:
                target_ok = False
            if "equals" in c and norm(new).lstrip("#").upper() != norm(c["equals"]).lstrip("#").upper():
                change_ok = False
            if c.get("hue") == "red" and not _hue_red(new or ""):
                change_ok = False
        elif "slides" in c:
            if after["count"] != c["slides"]:
                target_ok = change_ok = False
        elif "slide_with" in c:
            n = after["count"]
            sids = sorted({k.split(".")[0] for k in after["slides"]}, key=lambda s: int(s[1:]))
            hit = [s for s in sids if any(k.startswith(s + ".") and c["slide_with"] in v for k, v in after["slides"].items())]
            last = sids[-1] if sids else None
            if not hit or (c.get("before_last") and (hit[-1] == last or after["slides"].get(f"{last}.layout") != "closing")):
                target_ok = change_ok = False
    if strict:
        extra = {k for k in changed if not any(k == w or k.startswith(w + ".") or k.startswith(w + "[") for w in want)}
        theme_wanted = {c["theme"] for c in exp if "theme" in c}
        if extra or (tchanged - theme_wanted and not theme_wanted):
            target_ok = False
    return {"expect_ask": False, "target_ok": target_ok, "change_ok": change_ok,
            "asked": asked, "changed": any_change}


# ---------- running ----------

def prompt_of(case, slash):
    p = kedmanee(case["prompt"]) if case.get("kind") == "kedmanee" else case["prompt"]
    return f"/pmo:edit {DECK} {p}" if slash else p


def run_claude(prompt, work, model):
    cmd = [claude_exe() or "claude", "-p", prompt, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--allowedTools", TOOLS, "--plugin-dir", str(ROOT)]
    if model:
        cmd += ["--model", model]
    t = dt.datetime.now()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, timeout=900)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        data = {"is_error": True, "result": (p.stdout or p.stderr)[-300:]}
    data["_seconds"] = round((dt.datetime.now() - t).total_seconds(), 1)
    return data


def oracle(case, work):
    """Perfect answer for --self-test: do exactly what the case expects with pmo commands."""
    pmo = [sys.executable, str(ROOT / "run_pmo.py")]
    sh = lambda *a: subprocess.run(pmo + list(a), cwd=work, capture_output=True, text=True)  # noqa: E731
    exp = case["expect"]
    if exp == "ask":
        return "ต้องการแบบไหนครับ (ก) ... (ข) ..."
    for c in exp:
        if "addr" in c and not c.get("unchanged"):
            val = c.get("equals") or (c.get("in") or [None])[0]
            if val is None:  # contains: build a value holding every piece
                st = state(work)["slides"].get(c["addr"], "")
                val = (st + " " + " ".join(p for p in c["contains"] if p not in st)).strip()
            if case["id"] == "s05" and c["addr"] == "S04.title":
                continue
            sh("set", DECK, c["addr"], str(val))
        elif "theme" in c:
            sh("theme-set", "default", c["theme"], c.get("equals") or "DC2626", "--deck", DECK)
    if case["id"] == "s01":
        sh("insert", DECK, "S09", "{layout: bullets, title: สรุป, bullets: ['ยอดขายโต 18%', 'สมาชิก 3,200 คน', 'เปิดสาขาที่ 4 ปีหน้า']}")
    if case["id"] == "s05":
        sh("insert", DECK, "S03", "{layout: bullets, title: ยอดขายรายเดือน, bullets: ['(รอเนื้อหา)']}")
    if case["id"] == "s04":
        sh("set", DECK, "S07.left.bullets", "[ที่นั่ง 45 ที่, เปิด 7-21 น., เมนู 40 รายการ]")
        sh("set", DECK, "S07.right.bullets", "[ที่นั่ง 20 ที่, เปิด 7-18 น., เมนู 25 รายการ]")
    return "แก้แล้ว"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cases", nargs="*", help="case ids")
    ap.add_argument("--kinds", nargs="*", help="only these kinds")
    ap.add_argument("--model", default="")
    ap.add_argument("--slash", action="store_true", help="send /pmo:edit <deck> <request> instead of plain words")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true", help="score perfect oracle answers (no Claude)")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cases = yaml.safe_load((HERE / "cases.yaml").read_text(encoding="utf-8"))
    if a.cases:
        cases = [c for c in cases if c["id"] in a.cases]
    if a.kinds:
        cases = [c for c in cases if c.get("kind") in a.kinds]
    if a.dry_run:
        for c in cases:
            print(f"{c['id']:4} {c.get('kind', ''):10} {prompt_of(c, a.slash)}")
        print(f"{len(cases)} cases")
        return
    if not a.self_test and not claude_exe():
        sys.exit("claude CLI not found / not signed in: run this on a machine with Claude Code")
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M") + ("-selftest" if a.self_test else "")
    rows = []
    for c in cases:
        with tempfile.TemporaryDirectory() as t:
            work = Path(t) / "project"
            shutil.copytree(FIXTURE, work)
            before = state(work)
            if a.self_test:
                data = {"result": oracle(c, work)}
            else:
                data = run_claude(prompt_of(c, a.slash), work, a.model)
            after = state(work)
            s = score(c, before, after, str(data.get("result", "")))
        r = {"run": run_id, "model": a.model or "default", "case": c["id"], "kind": c.get("kind", ""), **s,
             "cost_usd": round(data.get("total_cost_usd", 0.0), 4), "turns": data.get("num_turns", 0),
             "seconds": data.get("_seconds", 0), "reply": re.sub(r"\s+", " ", str(data.get("result", "")))[:200]}
        rows.append(r)
        mark = "ok " if (r["target_ok"] and r["change_ok"]) else "BAD"
        print(f"{mark} {c['id']:4} {c.get('kind', ''):10} target={int(r['target_ok'])} change={int(r['change_ok'])} "
              f"asked={int(r['asked'])} ${r['cost_usd']}  {r['reply'][:70]}")
    if not a.self_test:
        new = not OUT.exists()
        with open(OUT, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerows(rows)
    summary(rows)


def summary(rows):
    def pct(xs):
        return f"{100 * sum(xs) / len(xs):.0f}%" if xs else "-"
    print("\nkind        n   target  change  asked-when-should  over-ask")
    kinds = sorted({r["kind"] for r in rows})
    for k in kinds + ["ALL"]:
        rs = [r for r in rows if r["kind"] == k or k == "ALL"]
        do = [r for r in rs if not r["expect_ask"]]
        ask = [r for r in rs if r["expect_ask"]]
        over = [r["asked"] for r in do]
        print(f"{k:10} {len(rs):3}   {pct([r['target_ok'] for r in do]):>6}  {pct([r['change_ok'] for r in do]):>6}  "
              f"{pct([r['asked'] for r in ask]):>17}  {pct(over):>8}")
    cost = sum(r["cost_usd"] for r in rows)
    if cost:
        print(f"cost ${cost:.2f} · avg ${cost / len(rows):.4f}/case")


if __name__ == "__main__":
    main()
