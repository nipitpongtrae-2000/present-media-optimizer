"""Edit a slide element by address without anyone reading the slide file.

Address: S03.title · S03.bullets[2] (1-based) · S04.left.bullets[1] · S03.chart.type · S03 (whole slide)
Value: parsed as YAML, so  "text", 42, [a, b] and {layout: bullets, ...} all work.
"""
import datetime as dt
import json
import re

import yaml

from . import theme as th
from .deck import Deck

import shutil
import time

PART = re.compile(r"([^.\[\]]+)|\[(\d+)\]")


def parse(address: str):
    sid, _, rest = address.partition(".")
    sid = "S%02d" % int(sid.upper().lstrip("S"))
    path = []
    for name, idx in PART.findall(rest):
        path.append(name if name else int(idx) - 1)
    return sid, path


def _dump(v):
    return yaml.safe_dump(v, allow_unicode=True, default_flow_style=True, width=10_000).strip().removesuffix("\n...")


def _log(deck, address, old, new):
    with open(deck.path / "CHANGELOG.md", "a", encoding="utf-8") as f:
        f.write(f"{dt.date.today()} | {address} | {_dump(old)[:80]} -> {_dump(new)[:80]}\n")


def snapshot(deck: Deck, theme_name: str = None):
    """Keep a copy of slides (and theme) before every change, so `pmo undo` can restore it."""
    hist = deck.path / ".history" / f"{time.time_ns()}"
    shutil.copytree(deck.path / "slides", hist / "slides")
    name = theme_name or deck.theme_name
    src = th.find(name)
    if src.exists():
        (hist / "theme").mkdir()
        shutil.copy(src, hist / "theme" / "theme.json")
        (hist / "theme" / "name").write_text(name, encoding="utf-8")
    snaps = sorted((deck.path / ".history").iterdir())
    for old in snaps[:-20]:  # keep the last 20 steps
        shutil.rmtree(old)


def undo(deck: Deck) -> str:
    hist = deck.path / ".history"
    snaps = sorted(hist.iterdir()) if hist.exists() else []
    if not snaps:
        return "nothing to undo"
    last = snaps[-1]
    shutil.rmtree(deck.path / "slides")
    shutil.copytree(last / "slides", deck.path / "slides")
    if (last / "theme").exists():
        name = (last / "theme" / "name").read_text(encoding="utf-8")
        shutil.copy(last / "theme" / "theme.json", th.writable(name))
    shutil.rmtree(last)
    _log(deck, "undo", None, None)
    return "undone last change"


def get(deck: Deck, address: str):
    sid, path = parse(address)
    node = deck.slide(sid)
    for k in path:
        node = node[k]
    return node


TEXT_KEYS = {"title", "subtitle", "caption", "note", "label", "number", "quote", "by", "heading", "notes", "text"}


def _value(raw: str, path):
    """YAML for structures; plain text (even with ':' like 'โทร: 099...') for text elements."""
    if not raw.strip():
        return ""
    last = path[-1] if path else None
    if last in TEXT_KEYS or (isinstance(last, int) and "bullets" in path):
        return raw
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError:
        return raw


class NeedsAsk(SystemExit):
    """Refused until the user confirms: the AI must ask, then rerun with --ok."""


def new_numbers(deck: Deck, value, old) -> list:
    """Numbers in the new text that are not in facts.md and were not already there. Years and 1-digit counts pass."""
    from .check import _is_year, _numbers, _rounded_from

    facts = deck.facts_text()
    if not re.search(r"^- F\d+", facts, re.M):
        return []
    known = _numbers(facts) | _numbers(_dump(old) if old is not None else "")
    return sorted(n for n in _numbers(_dump(value)) - known if not _is_year(n) and not _rounded_from(n, known))


def set_(deck: Deck, address: str, raw: str, ok: bool = False):
    sid, path = parse(address)
    value = _value(raw, path)
    f = deck.path / "slides" / f"{sid}.yaml"
    if not f.exists() and path:
        raise SystemExit(f"{sid} doesn't exist (pmo outline {deck.name} lists the slides)")
    if path:
        node = yaml.safe_load(f.read_text(encoding="utf-8"))
        for k in path[:-1]:
            try:
                node = node[k]
            except (KeyError, IndexError, TypeError):
                lay = yaml.safe_load(f.read_text(encoding="utf-8")).get("layout")
                raise SystemExit(f"{sid} has no {k} (layout {lay}); `pmo get {deck.name} {sid}` shows its fields")
    if not ok:
        try:
            before = get(deck, address)
        except (KeyError, IndexError, TypeError, FileNotFoundError, SystemExit):
            before = None
        nums = new_numbers(deck, value, before)
        if nums:
            raise NeedsAsk(f"NOT CHANGED: {', '.join(nums)} is not in facts.md. Ask the user first "
                           f"(ตัวเลข {', '.join(nums)} ไม่มีในข้อมูลอ้างอิง ใช้ตัวเลขนี้เลยไหม หรือมีที่มา?). "
                           f"After they confirm: add it to facts.md, or rerun with --ok.")
    snapshot(deck)
    if not path:
        old = yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else None
        data = value
    else:
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        node = data
        for k in path[:-1]:
            node = node[k]
        last = path[-1]
        if isinstance(node, list) and last == len(node):
            node.append(value)
            old = None
        else:
            old = node.get(last) if isinstance(node, dict) else node[last]
            node[last] = value
    f.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    _log(deck, address, old, value)
    return sid, old


PLAIN = {"title": "หัวข้อ", "subtitle": "หัวข้อรอง", "bullets": "รายการ", "left": "ฝั่งซ้าย", "right": "ฝั่งขวา",
         "heading": "หัวคอลัมน์", "chart": "กราฟ", "type": "ชนิด", "table": "ตาราง", "notes": "โน้ตผู้พูด",
         "caption": "คำบรรยายรูป", "image": "รูป", "background": "รูปพื้นหลัง", "side": "ด้านของรูป",
         "style": "รูปแบบ", "number": "ตัวเลข", "label": "คำอธิบาย", "quote": "คำพูด", "by": "ผู้พูด",
         "note": "หมายเหตุ", "text": "ข้อความ", "fit": "การจัดรูป", "layout": "layout", "header": "หัวตาราง",
         "rows": "แถว", "categories": "หมวด", "series": "ข้อมูล"}


def describe(address: str) -> str:
    """S03.left.bullets[2] -> 'หน้า 3 ฝั่งซ้าย ข้อ 2' (for the one-line edit summary)."""
    sid, path = parse(address)
    out = [f"หน้า {int(sid[1:])}"]
    for i, k in enumerate(path):
        if isinstance(k, int):
            prev = path[i - 1]
            if prev == "bullets":
                out[-1] = (out[-1].replace("รายการ", "").strip() + f" ข้อ {k + 1}").strip()
            elif prev == "rows":
                out[-1] = f"แถว {k + 1}"
            elif prev in ("header",) or isinstance(prev, int):
                out.append(f"ช่อง {k + 1}")
            else:
                out[-1] += f" [{k + 1}]"
        else:
            out.append(PLAIN.get(k, k))
    return " ".join(w for w in out if w)


def short(v, n=60) -> str:
    t = _dump(v).strip() if v is not None else "(ว่าง)"
    t = t.replace("\n", " ")
    return t if len(t) <= n else t[: n - 1] + "…"


def insert(deck: Deck, after: str, raw: str):
    """Insert a new slide after `after` (e.g. S07) and renumber the ones behind it."""
    pos = int(after.upper().lstrip("S"))
    snapshot(deck)
    files = deck.slide_files()
    for f in reversed(files):
        n = int(f.stem[1:])
        if n > pos:
            f.rename(f.with_name(f"S{n + 1:02d}.yaml"))
    sid = f"S{pos + 1:02d}"
    (deck.path / "slides" / f"{sid}.yaml").write_text(
        yaml.safe_dump(yaml.safe_load(raw), allow_unicode=True, sort_keys=False), encoding="utf-8")
    _log(deck, f"{sid} (new)", None, yaml.safe_load(raw).get("title", ""))
    return sid


def delete(deck: Deck, sid: str):
    sid, _ = parse(sid)
    snapshot(deck)
    f = deck.path / "slides" / f"{sid}.yaml"
    f.unlink()
    pos = int(sid[1:])
    for g in deck.slide_files():
        n = int(g.stem[1:])
        if n > pos:
            g.rename(g.with_name(f"S{n - 1:02d}.yaml"))
    _log(deck, f"{sid} (deleted)", None, None)


def theme_set(name: str, key: str, raw: str, deck: Deck = None):
    """key like colors.primary or fonts.heading or sizes.body"""
    if deck:
        snapshot(deck, name)
    path = th.writable(name)
    data = json.loads(path.read_text(encoding="utf-8"))
    node = data
    parts = key.split(".")
    for k in parts[:-1]:
        node = node.setdefault(k, {})
    old = node.get(parts[-1])
    node[parts[-1]] = yaml.safe_load(raw)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return old
