"""Replay each case with 3 ways of working and count the tokens every model call would use.

  framework     this repo: wizard, Researcher/Writer/Designer subagents, YAML slides, scripted render
  chat          one chat: paste brief + references, model writes a full python-pptx script,
                every edit regenerates the full script (the common "make me a deck" pattern)
  agent         Claude Code without the framework: model writes the script file once,
                then edits only the changed lines (a strong baseline)

Every edit is applied for real to the framework deck, rebuilt and checked; the baseline script
is regenerated from the edited deck and executed, so all three describe the same final deck.

Per call we record input tokens (whole context), the part of it that repeats the previous call
of the same context (cacheable prefix), and output tokens. The fixed harness prompt is NOT included
here: the dashboard adds it per call with a slider, because its size depends on the tool you use.
"""
import difflib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from baseline import emit  # noqa: E402
from tokens import est  # noqa: E402
from pmo import check as qa  # noqa: E402
from pmo.deck import Deck  # noqa: E402
from pmo.layouts import describe  # noqa: E402
from pmo.render import build  # noqa: E402

WORK = Path("/tmp/pmo-sim")
read = lambda p: Path(p).read_text(encoding="utf-8")  # noqa: E731
V01 = HERE / "v01"
CLAUDE_MD = read(V01 / "CLAUDE.md")
AGENT = {n: read(V01 / f"{n}.md") for n in ("researcher", "writer", "designer", "qa")}
CMD = {n: read(V01 / f"{n}.md") for n in ("new-deck", "edit", "build")}
V02 = HERE / "v02"
CLAUDE2 = read(V02 / "CLAUDE.md")
AGENT2 = {n: read(V02 / f"{n}.md") for n in ("researcher", "writer", "designer", "qa")}
CMD2 = {n: read(V02 / f"{n}.md") for n in ("new-deck", "edit", "build")}
CLAUDE3 = read(ROOT / "skills" / "presentation-framework" / "SKILL.md")
AGENT3 = {n: read(ROOT / "agents" / f"{n}.md") for n in ("researcher", "writer", "designer", "qa")}
CMD3 = {n: read(ROOT / "commands" / f"{n}.md") for n in ("new-deck", "edit", "build")}


def pmo_cmd(cmd, base, theme, name):
    """Run one pmo edit command for real; return (shown command, stdout)."""
    verb, *args = cmd
    argv = [verb, theme, args[1], args[2], "--deck", str(base)] if verb == "theme-set" else [verb, str(base), *args]
    res = subprocess.run([sys.executable, "-m", "pmo", *argv], cwd=ROOT, capture_output=True, text=True, check=True)
    return "python -m pmo " + " ".join(argv).replace(str(base), name).replace(theme, "default"), res.stdout
TOOL_CALL = "x" * 140  # a tool call (Read/Bash with a path) ≈ 40 tokens


class Ctx:
    """One model context (a chat, a session, or a subagent). Each call re-sends the whole context."""

    def __init__(self, log, approach, phase, role):
        self.log, self.approach, self.phase, self.role = log, approach, phase, role
        self.tokens = 0
        self.cached = 0  # tokens that were already sent by the previous call of this context

    def add(self, *texts):
        self.tokens += sum(est(t) for t in texts)

    def call(self, output: str, phase=None):
        out = est(output)
        self.log.append({"approach": self.approach, "phase": phase or self.phase, "role": self.role,
                         "input": self.tokens, "cached": self.cached, "output": out})
        self.tokens += out
        self.cached = self.tokens


def diff_edit(old: str, new: str) -> str:
    """old_string + new_string an agent would send to change old into new (changed lines + 1 context line)."""
    a, b = old.splitlines(), new.splitlines()
    parts = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag != "equal":
            parts += a[max(i1 - 1, 0):i2 + 1] + b[max(j1 - 1, 0):j2 + 1]
    return "\n".join(parts)


# ---------- edits (applied for real) ----------

def first(deck, layout):
    for sid, d in deck.slides():
        if d["layout"] == layout:
            return sid, d
    return None, None


def edits_for(deck):
    out = []
    sid, d = first(deck, "bullets")
    out.append(("text", f"{sid} bullet 2 เปลี่ยนเป็น 'เริ่มทดลองในสาขานำร่อง 3 แห่งก่อน'", "writer",
                lambda D, sid=sid: set_el(D, sid, ["bullets", 1], "เริ่มทดลองในสาขานำร่อง 3 แห่งก่อน"),
                ["set", f"{sid}.bullets[2]", "เริ่มทดลองในสาขานำร่อง 3 แห่งก่อน"]))
    sid, d = first(deck, "chart")
    if sid:
        out.append(("title", f"{sid} เปลี่ยนหัวข้อให้สั้นลง", "writer",
                    lambda D, sid=sid: set_el(D, sid, ["title"], "ภาพรวมตัวเลขสำคัญ"), ["set", f"{sid}.title", "ภาพรวมตัวเลขสำคัญ"]))
        newtype = "line" if d["chart"].get("type") != "line" else "column"
        out.append(("layout", f"{sid} เปลี่ยนกราฟเป็นแบบ {newtype}", "designer",
                    lambda D, sid=sid, t=newtype: set_el(D, sid, ["chart", "type"], t), ["set", f"{sid}.chart.type", newtype]))
    else:
        sid, d = first(deck, "two-col")
        out.append(("title", f"{sid} เปลี่ยนหัวข้อให้สั้นลง", "writer", lambda D, sid=sid: set_el(D, sid, ["title"], "สรุปสั้นๆ"),
                    ["set", f"{sid}.title", "สรุปสั้นๆ"]))
        sid2, _ = first(deck, "quote")
        out.append(("layout", f"{sid2} เปลี่ยนจาก quote เป็น big-number", "designer",
                    lambda D, sid=sid2: replace_slide(D, sid, {"layout": "big-number", "title": "หัวใจของงานบริการ",
                                                                "number": "15 นาที", "label": "ตอบแชทลูกค้าให้ได้ภายในเวลานี้", "src": ["F6"]}),
                    ["set", sid2, "{layout: big-number, title: หัวใจของงานบริการ, number: 15 นาที, label: ตอบแชทลูกค้าให้ได้ภายในเวลานี้, src: [F6]}"]))
    out.append(("theme", "เปลี่ยนสีหลักของ theme เป็นสีเขียว", "designer", lambda D: set_theme(D, "primary", "047857"),
                ["theme-set", "THEME", "colors.primary", "'047857'", "--deck"]))
    last = deck.slide_files()[-1].stem
    out.append(("add", "เพิ่มสไลด์สรุป 3 ข้อก่อนหน้าปิด", "writer", add_summary,
                ["insert", f"S{int(last[1:]) - 1:02d}", "{layout: bullets, title: สรุป 3 ข้อ, bullets: [ตัวเลขหลักไปในทางที่ดี, มีความเสี่ยงที่ต้องติดตาม, ขออนุมัติแผนถัดไป]}"]))
    return out


def set_el(D, sid, path, value):
    f = D.path / "slides" / f"{sid}.yaml"
    data = yaml.safe_load(read(f))
    node = data
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    f.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def replace_slide(D, sid, data):
    (D.path / "slides" / f"{sid}.yaml").write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def set_theme(D, role, value):
    from pmo.theme import writable
    f = writable(D.theme_name)
    t = json.loads(read(f))
    t.setdefault("colors", {})[role] = value
    f.write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")


def add_summary(D):
    files = D.slide_files()
    last = files[-1]
    n = int(last.stem[1:])
    # shift closing slide back by one, insert the summary in its place
    last.rename(D.path / "slides" / f"S{n + 1:02d}.yaml")
    replace_slide(D, f"S{n:02d}", {"layout": "bullets", "title": "สรุป 3 ข้อ",
                                    "bullets": ["ตัวเลขหลักไปในทางที่ดี", "มีความเสี่ยงที่ต้องติดตาม", "ขออนุมัติแผนถัดไป"]})


# ---------- the three approaches ----------

def run_case(src: Path, log: list):
    name = src.name
    base = WORK / name
    if base.exists():
        shutil.rmtree(base)
    shutil.copytree(src, base, ignore=shutil.ignore_patterns("build"))
    # private copy of the theme so the theme edit does not touch the real one
    orig_theme = Deck(base).theme_name
    sim_theme = f"sim-{name}"
    shutil.copytree(ROOT / "pmo" / "themes" / orig_theme, ROOT / "themes" / sim_theme, dirs_exist_ok=True)
    brief_f = base / "brief.md"
    brief_f.write_text(read(brief_f).replace(f"theme: {orig_theme}", f"theme: {sim_theme}"), encoding="utf-8")
    D = Deck(base)

    brief = read(base / "brief.md")
    refs = "\n\n".join(f"### {p.name}\n{read(p)}" for p in sorted((base / "refs").glob("*")) if p.is_file() and p.name != ".gitkeep")
    facts = read(base / "facts.md")
    outline = read(base / "outline.md")
    slides = [(f.stem, read(f)) for f in D.slide_files()]
    layouts_txt = describe()
    theme_txt = read(ROOT / "themes" / sim_theme / "theme.json")
    script0 = emit(D)
    edits = edits_for(D)
    n_slides = len(slides)

    def L(approach):
        return lambda phase, role: Ctx(log, approach, phase, role)

    # ---- chat: one conversation, full script every time
    C = L("chat")("create", "chat")
    C.add(brief, "ช่วยทำ presentation ตาม brief นี้เป็นโค้ด python-pptx ข้อมูลอ้างอิงแนบด้านล่าง", refs)
    C.call(script0)
    # ---- agent: Claude Code without framework
    A = L("agent")("create", "agent")
    A.add(brief, "ทำ presentation จาก brief นี้ reference อยู่ใน refs/")
    A.call(TOOL_CALL); A.add(refs)
    A.call(script0); A.add("File written")
    A.call(TOOL_CALL); A.add("saved deck.pptx")
    A.call("สร้างไฟล์เสร็จแล้ว " * 4)
    # ---- framework
    PM = L("framework")("create", "pm")
    PM.add(CLAUDE_MD, CMD["new-deck"])
    answers = [ln for ln in brief.splitlines() if ln.strip()]
    chunk = max(1, len(answers) // 7)
    for i in range(7):
        PM.call("คำถามข้อถัดไป (ก)(ข)(ค) " * 3)
        PM.add("\n".join(answers[i * chunk:(i + 1) * chunk]) or "ข้าม")
    PM.call(TOOL_CALL + brief); PM.add("created")
    PM.call(TOOL_CALL)  # delegate researcher
    R = L("framework")("create", "researcher")
    R.add(CLAUDE_MD, AGENT["researcher"], TOOL_CALL)
    R.call(TOOL_CALL); R.add(brief, refs)
    R.call(facts); R.add("File written")
    R.call("เพิ่ม sources และ facts แล้ว")
    PM.add("researcher: เพิ่ม facts แล้ว")
    PM.call(TOOL_CALL + facts[:0]); PM.add(facts)  # PM reads facts to write the outline
    PM.call(outline); PM.add("File written")
    PM.call(outline + " ขอ OK ก่อนเขียนสไลด์")
    PM.add("OK")
    for b in range(0, n_slides, 5):
        batch = slides[b:b + 5]
        PM.call(TOOL_CALL)
        W = L("framework")("create", "writer")
        W.add(CLAUDE_MD, AGENT["writer"], TOOL_CALL)
        W.call(TOOL_CALL); W.add(brief, facts, outline, layouts_txt)
        W.call("\n".join(y for _, y in batch)); W.add("Files written")
        W.call(" ".join(s for s, _ in batch) + " เขียนแล้ว")
        PM.add("writer: เขียนแล้ว")
    out = build(D, base / "build" / f"{name}.pptx")
    report = "\n".join(qa.run(D)) or "OK"
    PM.call(TOOL_CALL); PM.add(f"built {out.name} · {n_slides} slides", report)
    PM.call("สร้างไฟล์เสร็จแล้ว " * 4)

    # ---- framework v0.2: same deck, built with the slimmer flow
    base2 = WORK / f"{name}-v02"
    if base2.exists():
        shutil.rmtree(base2)
    shutil.copytree(src, base2, ignore=shutil.ignore_patterns("build"))
    theme2 = f"sim2-{name}"
    shutil.copytree(ROOT / "pmo" / "themes" / orig_theme, ROOT / "themes" / theme2, dirs_exist_ok=True)
    (base2 / "brief.md").write_text(read(base2 / "brief.md").replace(f"theme: {orig_theme}", f"theme: {theme2}"), encoding="utf-8")
    D2 = Deck(base2)
    V2 = L("framework-v0.2")
    P2 = V2("create", "pm")
    P2.add(CLAUDE2, CMD2["new-deck"])
    third = max(1, -(-len(answers) // 3))
    for i in range(3):
        P2.call("คำถามขั้นที่ %d (ก)(ข)(ค) " % (i + 1) * 3)
        P2.add("\n".join(answers[i * third:(i + 1) * third]) or "ข้าม")
    P2.call(TOOL_CALL + brief); P2.add("created")
    if est(refs) > 100:
        P2.call(TOOL_CALL)
        R2 = V2("create", "researcher")
        R2.add(CLAUDE2, AGENT2["researcher"], TOOL_CALL)
        R2.call(TOOL_CALL); R2.add(brief, refs)
        R2.call(facts); R2.add("File written")
        R2.call("เพิ่ม sources และ facts แล้ว")
        P2.add("researcher: เพิ่ม facts แล้ว")
    P2.call(TOOL_CALL); P2.add(facts)
    P2.call(outline); P2.add("File written")
    P2.call("ขอ OK โครงเรื่องด้านบน (ก) OK (ข) แก้")
    P2.add("OK")
    P2.call(TOOL_CALL)
    W2 = V2("create", "writer")
    W2.add(CLAUDE2, AGENT2["writer"], TOOL_CALL)
    W2.call(TOOL_CALL); W2.add(brief, facts, outline, layouts_txt)
    for b in range(0, n_slides, 10):
        W2.call("\n".join(y for _, y in slides[b:b + 10])); W2.add("Files written")
    W2.call(TOOL_CALL); W2.add("OK")
    W2.call("เขียนครบ %d หน้า check OK" % n_slides)
    P2.add("writer: เขียนครบ")
    build(D2, base2 / "build" / f"{name}.pptx")
    P2.call(TOOL_CALL); P2.add(f"built · {n_slides} slides", "\n".join(qa.run(D2)) or "OK")
    P2.call("สร้างไฟล์เสร็จแล้ว " * 4)
    E2 = V2("edit1", "pm")  # fresh session for the editing rounds: all state is in files
    E2.add(CLAUDE2, CMD2["edit"])
    A2 = L("agent")("edit1", "agent")  # the agent baseline also edits in a new session (reads the script once)

    # ---- framework v0.3: one-form wizard, data digested by code, PM writes slides itself
    base3 = WORK / f"{name}-v03"
    if base3.exists():
        shutil.rmtree(base3)
    shutil.copytree(src, base3, ignore=shutil.ignore_patterns("build"))
    theme3 = f"sim3-{name}"
    shutil.copytree(ROOT / "pmo" / "themes" / orig_theme, ROOT / "themes" / theme3, dirs_exist_ok=True)
    (base3 / "brief.md").write_text(read(base3 / "brief.md").replace(f"theme: {orig_theme}", f"theme: {theme3}"), encoding="utf-8")
    D3 = Deck(base3)
    V3 = L("framework-v0.3")
    P3 = V3("create", "pm")
    P3.add(CLAUDE3, CMD3["new-deck"])
    P3.call("กรอกแบบฟอร์มนี้ได้เลย 1 ชื่องาน 2 ข้อความหลัก 3 ผู้ฟัง 4 เวลา 5 ภาษา 6 reference 7 theme (ก)(ข)(ค)")
    P3.add("\n".join(answers))
    P3.call(TOOL_CALL + brief); P3.add("created")
    ref_files = [p for p in (base3 / "refs").glob("*") if p.is_file() and not p.name.startswith((".", "_"))]
    data_refs = [p for p in ref_files if p.suffix in (".csv", ".tsv")]
    text_refs = "\n\n".join(read(p) for p in ref_files if p not in data_refs)
    if data_refs:
        from pmo.digest import run as digest
        P3.call(TOOL_CALL); P3.add(digest(D3))
    if est(text_refs) > 300:
        P3.call(TOOL_CALL)
        R3 = V3("create", "researcher")
        R3.add(CLAUDE3, AGENT3["researcher"], TOOL_CALL)
        R3.call(TOOL_CALL); R3.add(brief, text_refs)
        R3.call(facts); R3.add("File written")
        R3.call("เพิ่ม facts แล้ว")
        P3.add("researcher: เพิ่ม facts แล้ว")
        P3.call(TOOL_CALL); P3.add(facts)
    else:
        P3.call(facts); P3.add("File written")
    P3.call(outline + " (ก) OK (ข) แก้")
    P3.add("ก")
    P3.call(TOOL_CALL); P3.add(layouts_txt)
    for b in range(0, n_slides, 10):
        P3.call("\n".join(y for _, y in slides[b:b + 10])); P3.add("Files written")
    build(D3, base3 / "build" / f"{name}.pptx")
    P3.call(TOOL_CALL); P3.add(f"built · {n_slides} slides", "\n".join(qa.run(D3)) or "OK")
    P3.call("เสร็จแล้ว decks/%s/build/%s.pptx" % (name, name))
    E3 = V3("edit1", "pm")
    E3.add(CLAUDE3, CMD3["edit"])

    script = script0
    results = {"case": name, "slides": n_slides, "refs_tokens": est(refs), "script_tokens": est(script0), "edits": []}
    for k, (kind, request, role, apply, cmd) in enumerate(edits, start=1):
        phase = f"edit{k}"
        # snapshot what the editor will read before the change
        outline_cmd = "\n".join(f"{s} | {yaml.safe_load(y)['layout']}" for s, y in [(f.stem, read(f)) for f in D.slide_files()])
        before = {f.stem: read(f) for f in D.slide_files()}
        theme_before = read(ROOT / "themes" / sim_theme / "theme.json")
        apply(D)
        after = {f.stem: read(f) for f in D.slide_files()}
        theme_after = read(ROOT / "themes" / sim_theme / "theme.json")
        changed = [s for s in after if before.get(s) != after[s]]
        old_el = "\n".join(before.get(s, "") for s in changed)
        fw_edit = diff_edit(old_el, "\n".join(after[s] for s in changed)) if kind != "theme" else diff_edit(theme_before, theme_after)
        build(D, base / "build" / f"{name}.pptx")
        report = "\n".join(qa.run(D, set(changed) or None)) or "OK"
        new_script = emit(D)
        # framework: PM (same session) + one fresh subagent
        PM.phase = phase
        PM.add(CMD["edit"], request)
        PM.call(TOOL_CALL); PM.add(outline_cmd)
        PM.call(TOOL_CALL + request)
        S = L("framework")(phase, role)
        S.add(CLAUDE_MD, AGENT[role], TOOL_CALL, request)
        S.call(TOOL_CALL)
        if kind == "theme":
            S.add(theme_before)
        elif role == "designer":
            S.add(old_el, layouts_txt)
        else:
            S.add(brief, facts, old_el)
        S.call(fw_edit); S.add("edited")
        S.call(TOOL_CALL + f"{phase} | {request}"); S.add("appended")
        S.call("แก้แล้ว " + request)
        PM.add("แก้แล้ว")
        PM.call(TOOL_CALL); PM.add("built", report)
        PM.call("แก้เสร็จ: " + request)
        # chat: regenerate the full script in the same conversation
        C.phase = phase
        C.add(request)
        C.call(new_script)
        # agent: edit only changed lines of the script
        A2.phase = phase
        A2.add(request)
        if k == 1:
            A2.call(TOOL_CALL); A2.add(script)
        A2.call(TOOL_CALL + diff_edit(script, new_script)); A2.add("edited")
        A2.call(TOOL_CALL); A2.add("saved deck.pptx")
        A2.call("แก้เสร็จ: " + request)
        # framework v0.2: one pmo command, run for real
        for E, base_x, theme_x in ((E2, base2, theme2), (E3, base3, theme3)):
            shown, out = pmo_cmd(cmd, base_x, theme_x, name)
            E.phase = phase
            E.add(request)
            E.call(TOOL_CALL[:20] + shown); E.add(out)
            E.call("แก้แล้ว: " + request)
        assert [yaml.safe_load(read(f)) for f in D2.slide_files()] == [yaml.safe_load(read(f)) for f in D3.slide_files()]
        same = [yaml.safe_load(read(f)) for f in D.slide_files()] == [yaml.safe_load(read(f)) for f in D2.slide_files()]
        assert same and json.loads(read(ROOT / "themes" / theme2 / "theme.json"))["colors"].get("primary") == \
            json.loads(read(ROOT / "themes" / sim_theme / "theme.json"))["colors"].get("primary"), (name, phase)
        results["edits"].append({"k": k, "kind": kind, "request": request, "check": report.splitlines()[0]})
        script = new_script

    # prove the final baseline script runs and matches slide count
    sp = base / "baseline.py"
    sp.write_text(script, encoding="utf-8")
    subprocess.run([sys.executable, "-I", sp.name], cwd=base, check=True)
    from pptx import Presentation
    results["final_slides"] = len(Presentation(str(base / f"{name}-baseline.pptx")).slides)
    results["final_slides_framework"] = len(D.slide_files())
    shutil.rmtree(ROOT / "themes" / sim_theme)
    shutil.rmtree(ROOT / "themes" / theme2)
    shutil.rmtree(ROOT / "themes" / theme3)
    return results


def main():
    WORK.mkdir(exist_ok=True)
    log, cases = [], []
    for src in sorted((HERE / "cases").iterdir()):
        if src.is_dir():
            n0 = len(log)
            r = run_case(src, log)
            for row in log[n0:]:
                row["case"] = r["case"]
            cases.append(r)
            print(r["case"], r["slides"], "slides ->", r["final_slides_framework"], "/", r["final_slides"])
    out = HERE / "results.json"
    out.write_text(json.dumps({"cases": cases, "calls": log}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("calls:", len(log), "->", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
