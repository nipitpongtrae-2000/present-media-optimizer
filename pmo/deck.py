"""A deck is a folder. This module only knows how to find and read its files."""
import re
from pathlib import Path

import yaml

from .theme import ROOT

DECKS = ROOT / "decks"
SID = re.compile(r"^S(\d{2,3})$")


class Deck:
    def __init__(self, name_or_path: str):
        p = Path(name_or_path)
        self.path = (p if p.is_dir() else DECKS / name_or_path).resolve()
        if not self.path.is_dir():
            raise SystemExit(f"deck not found: {self.path}")
        self.name = self.path.name

    @property
    def theme_name(self) -> str:
        brief = self.path / "brief.md"
        if brief.exists():
            m = re.search(r"^theme:\s*(\S+)", brief.read_text(encoding="utf-8"), re.M)
            if m:
                return m.group(1)
        return "default"

    def slide_files(self):
        files = [f for f in (self.path / "slides").glob("S*.yaml") if SID.match(f.stem)]
        return sorted(files, key=lambda f: int(f.stem[1:]))

    def slide(self, sid: str):
        f = self.path / "slides" / f"{sid}.yaml"
        return yaml.safe_load(f.read_text(encoding="utf-8")) or {}

    def slides(self):
        return [(f.stem, yaml.safe_load(f.read_text(encoding="utf-8")) or {}) for f in self.slide_files()]

    def facts_text(self) -> str:
        f = self.path / "facts.md"
        return f.read_text(encoding="utf-8") if f.exists() else ""


def texts(data: dict):
    """Yield (element_address, text) for every piece of text on a slide."""
    for key in ("title", "subtitle", "caption", "note", "label", "number", "quote", "by", "text"):
        if data.get(key):
            yield key, str(data[key])
    for i, b in enumerate(data.get("bullets") or [], start=1):
        yield f"bullets[{i}]", str(b)
    for side in ("left", "right"):
        col = data.get(side)
        if isinstance(col, list):
            col = {"bullets": col}
        if isinstance(col, dict):
            if col.get("heading"):
                yield f"{side}.heading", str(col["heading"])
            for i, b in enumerate(col.get("bullets") or [], start=1):
                yield f"{side}.bullets[{i}]", str(b)
    table = data.get("table") or {}
    for c, cell in enumerate(table.get("header") or [], start=1):
        yield f"table.header[{c}]", str(cell)
    for r, row in enumerate(table.get("rows") or [], start=1):
        for c, cell in enumerate(row, start=1):
            yield f"table.rows[{r}][{c}]", str(cell)
    chart = data.get("chart") or {}
    for name, values in (chart.get("series") or {}).items():
        for v in values:
            yield f"chart.{name}", str(v)
