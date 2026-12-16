"""Measure REAL token use and cost with Claude Code, instead of the character-based estimate in sim.py.

Every step is one `claude -p --output-format json` run; Claude Code reports what the API billed:
input, cache write, cache read, output tokens and total_cost_usd (system prompt + tools included,
which sim.py leaves out). Each edit is a fresh session, the way the framework is meant to be used.

  framework   this repo loaded as the plugin (--plugin-dir): /pmo:new-deck, then plain-Thai edit requests
  plain       Claude Code in an empty folder with the same refs, no framework (python-pptx by itself)

Usage (needs Claude Code signed in, or ANTHROPIC_API_KEY; costs real money/plan usage):
  python bench/cases.py                               # make the 5 sample cases once
  python bench/live.py --dry-run                      # show what would run
  python bench/live.py --cases 1-sales-review --model sonnet
  python bench/live.py                                # all cases, both approaches
Output: bench/live_runs.csv (one row per case x approach x step) and a short summary.
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CASES = HERE / "cases"
OUT = HERE / "live_runs.csv"

# Same requests for both approaches, written the way an end user would type them (no slide ids)
EDITS = [
    ("text", "หน้า 2 ข้อ 2 เปลี่ยนเป็น 'เริ่มทดลองในสาขานำร่อง 3 แห่งก่อน'"),
    ("title", "หัวข้อของหน้าที่มีกราฟหรือตาราง เปลี่ยนให้สั้นลง"),
    ("layout", "เปลี่ยนกราฟเป็นกราฟเส้น ถ้าไม่มีกราฟให้เปลี่ยนหน้า 3 เป็นแบบสองคอลัมน์"),
    ("theme", "เปลี่ยนสีหลักเป็นสีเขียว"),
    ("add", "เพิ่มสไลด์สรุป 3 ข้อก่อนหน้าปิด"),
]
TOOLS = "Bash,Read,Write,Edit,Glob,Grep"
FIELDS = ["case", "approach", "step", "kind", "ok", "turns", "input", "cache_write", "cache_read", "output",
          "cost_usd", "seconds", "pptx"]


def brief_of(case: Path) -> dict:
    text = (case / "brief.md").read_text(encoding="utf-8")

    def section(name):
        m = re.search(rf"## {name}[^\n]*\n(.*?)(?=\n## |\Z)", text, re.S)
        return " ".join(l.lstrip("- ").strip() for l in (m.group(1) if m else "").splitlines() if l.strip())

    return {"message": section("เป้าหมาย"), "audience": section("ผู้ฟัง")}


def setup(case: Path, approach: str, tmp: Path) -> Path:
    name = case.name
    if approach == "framework":
        work = tmp / "project"          # an empty user folder; the framework comes in as the plugin
        work.mkdir()
        subprocess.run([sys.executable, str(ROOT / "run_pmo.py"), "new", name, "--theme", "default"], cwd=work,
                       check=True, capture_output=True)
        shutil.copytree(case / "refs", work / "decks" / name / "refs", dirs_exist_ok=True)
    else:
        work = tmp / "plain"
        work.mkdir()
        shutil.copytree(case / "refs", work / "refs")
    return work


def create_prompt(case: Path, approach: str) -> str:
    b = brief_of(case)
    answers = (f"ข้อความหลัก: {b['message']} · ผู้ฟังและเวลา: {b['audience']} · ภาษาไทย")
    if approach == "framework":
        return (f"/pmo:new-deck {case.name}\n{answers} · ข้อมูลอ้างอิงอยู่ใน decks/{case.name}/refs/ · ธีม default\n"
                "ตอบคำถาม wizard ไว้ให้หมดแล้ว และ outline OK ได้เลย ไม่ต้องถามกลับ สร้างจนได้ไฟล์ .pptx")
    return (f"ทำสไลด์ PowerPoint (.pptx) ด้วย python-pptx ไฟล์ชื่อ deck.pptx\n{answers}\n"
            "ข้อมูลอ้างอิงอยู่ในโฟลเดอร์ refs/ · ไม่ต้องถามกลับ สร้างจนได้ไฟล์ .pptx")


def edit_prompt(case: Path, approach: str, request: str) -> str:
    if approach == "framework":
        return f"/pmo:edit {case.name} {request}\n(ถ้าไม่แน่ใจ เลือกตัวเลือกที่แนะนำเองได้เลย ไม่ต้องถามกลับ)"
    return f"แก้สไลด์ deck.pptx ในโฟลเดอร์นี้: {request}\nไม่ต้องถามกลับ บันทึกทับ deck.pptx"


def claude_exe() -> str | None:
    """Path of the claude executable to run.

    On Windows, npm installs claude as a .cmd shim, which subprocess cannot start without a shell
    (and cmd.exe would mangle multi-line Thai prompts), so use the real claude.exe behind the shim."""
    found = shutil.which("claude")
    if found and found.lower().endswith((".cmd", ".bat")):
        exe = Path(found).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        return str(exe) if exe.exists() else None
    return found


def run_claude(prompt: str, cwd: Path, model: str, dry: bool, plugin: bool = False) -> dict:
    cmd = [claude_exe() or "claude", "-p", prompt, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--allowedTools", TOOLS]
    if plugin:
        cmd += ["--plugin-dir", str(ROOT)]
    if model:
        cmd += ["--model", model]
    if dry:
        print("  $", "claude -p", repr(prompt[:70] + "…"), " ".join(cmd[3:]))
        return {}
    t = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", stdin=subprocess.DEVNULL, timeout=1800)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        data = {"is_error": True, "result": (p.stdout or p.stderr)[-300:]}
    data["_seconds"] = round(time.time() - t, 1)
    return data


def row(case, approach, step, kind, data, work):
    u = data.get("usage") or {}
    pptx = sorted(work.rglob("*.pptx"), key=lambda f: f.stat().st_mtime)
    return {"case": case, "approach": approach, "step": step, "kind": kind, "ok": not data.get("is_error", False),
            "turns": data.get("num_turns", 0), "input": u.get("input_tokens", 0),
            "cache_write": u.get("cache_creation_input_tokens", 0), "cache_read": u.get("cache_read_input_tokens", 0),
            "output": u.get("output_tokens", 0), "cost_usd": round(data.get("total_cost_usd", 0.0), 4),
            "seconds": data.get("_seconds", 0), "pptx": pptx[-1].name if pptx else ""}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cases", nargs="*", help="case folder names (default: all in bench/cases)")
    ap.add_argument("--approach", nargs="*", default=["framework", "plain"], choices=["framework", "plain"])
    ap.add_argument("--model", default="", help="e.g. sonnet, opus (default: your Claude Code default)")
    ap.add_argument("--edits", type=int, default=len(EDITS), help="how many edit steps to run")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if not CASES.exists():
        sys.exit("no cases yet: run  python bench/cases.py  first")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Thai Windows consoles (cp874) cannot print "·"
    if not a.dry_run and not claude_exe():
        sys.exit("claude CLI not found: install Claude Code first")
    cases = [CASES / c for c in a.cases] if a.cases else sorted(p for p in CASES.iterdir() if p.is_dir())
    rows = []
    for case in cases:
        for approach in a.approach:
            print(f"{case.name} · {approach}")
            with tempfile.TemporaryDirectory() as t:
                work = setup(case, approach, Path(t))
                steps = [("create", "create", create_prompt(case, approach))]
                steps += [(f"edit{k}", kind, edit_prompt(case, approach, req))
                          for k, (kind, req) in enumerate(EDITS[:a.edits], start=1)]
                for step, kind, prompt in steps:
                    data = run_claude(prompt, work, a.model, a.dry_run, plugin=approach == "framework")
                    if a.dry_run:
                        continue
                    r = row(case.name, approach, step, kind, data, work)
                    rows.append(r)
                    print(f"  {step:7} ${r['cost_usd']:<7} turns {r['turns']:<3} in {r['input']:>7,} "
                          f"cache r/w {r['cache_read']:>8,}/{r['cache_write']:>7,} out {r['output']:>6,}"
                          + ("" if r["ok"] else "  FAILED"))
    if not rows:
        return
    new = not OUT.exists()
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)
    print(f"\nappended {len(rows)} rows to {OUT.relative_to(ROOT)}")
    for approach in a.approach:
        mine = [r for r in rows if r["approach"] == approach]
        cr = [r for r in mine if r["step"] == "create"]
        ed = [r for r in mine if r["step"] != "create"]
        if mine:
            print(f"{approach:10} create ${sum(r['cost_usd'] for r in cr):.3f} · per edit "
                  f"${sum(r['cost_usd'] for r in ed) / max(1, len(ed)):.4f} · failed {sum(not r['ok'] for r in mine)}")


if __name__ == "__main__":
    main()
