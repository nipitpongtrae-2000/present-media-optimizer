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
    src = th.THEMES / name / "theme.json"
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
        shutil.copy(last / "theme" / "theme.json", th.THEMES / name / "theme.json")
    shutil.rmtree(last)
    _log(deck, "undo", None, None)
    return "undone last change"


def get(deck: Deck, address: str):
    sid, path = parse(address)
    node = deck.slide(sid)
    for k in path:
        node = node[k]
    return node


TEXT_KEYS = {"title", "subtitle", "caption", "note", "label", "number", "quote", "by", "heading", "notes"}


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


def set_(deck: Deck, address: str, raw: str):
    sid, path = parse(address)
    value = _value(raw, path)
    snapshot(deck)
    f = deck.path / "slides" / f"{sid}.yaml"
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
            old = node[last]
            node[last] = value
    f.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    _log(deck, address, old, value)
    return sid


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
    path = th.THEMES / name / "theme.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    node = data
    parts = key.split(".")
    for k in parts[:-1]:
        node = node.setdefault(k, {})
    old = node.get(parts[-1])
    node[parts[-1]] = yaml.safe_load(raw)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return old
