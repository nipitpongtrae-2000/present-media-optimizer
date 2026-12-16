"""Bring text the owner edited in PowerPoint back into the slide YAML files.

Every shape the renderer draws is named after its address (S03.title, S03.bullets, S04.left,
S05.table ...), so a changed text box maps straight back to its element. Only text comes back:
layout, colours and moved boxes are redrawn from the YAML and theme on the next build.
"""
import re
from pathlib import Path

import yaml
from pptx import Presentation
from pptx.oxml.ns import qn

from .deck import Deck
from .edit import _log, snapshot

SCALAR = ("title", "subtitle", "caption", "note", "label", "number", "quote", "by", "text")


def _level(p):
    ppr = p._p.find(qn("a:pPr"))
    if ppr is None or ppr.get("marL") is None or ppr.get("indent") is None:
        return 0
    marl, ind = int(ppr.get("marL")), abs(int(ppr.get("indent"))) or 1
    return max(0, round(marl / ind) - 1)


def _bullets(tf, has_heading):
    paras = [p for p in tf.paragraphs if p.text.strip()]
    heading = None
    if has_heading and paras:
        heading, paras = paras[0].text.strip(), paras[1:]
    items = [("  " if _level(p) else "") + p.text.strip() for p in paras]
    return heading, items


def _strip_quote(s, el):
    if el == "quote":
        return s.strip().strip("“”\"")
    if el == "by":
        return re.sub(r"^[—–-]\s*", "", s.strip())
    return s


def default_pptx(deck: Deck) -> Path:
    """The file people open and edit is the exported one; fall back to the build copy."""
    exported = deck.path / "export" / f"{deck.name}.pptx"
    return exported if exported.exists() else deck.path / "build" / f"{deck.name}.pptx"


def pull(deck: Deck, pptx_path: Path = None):
    pptx_path = Path(pptx_path) if pptx_path else default_pptx(deck)
    prs = Presentation(str(pptx_path))
    changes, skipped = [], []
    snapped = False
    for idx, slide in enumerate(prs.slides, start=1):
        names = [s.name for s in slide.shapes if re.match(r"^S\d{2,3}\.", s.name)]
        if not names:
            skipped.append(f"slide {idx}: new slide made in PowerPoint, not synced (add it with pmo insert)")
            continue
        sid = names[0].split(".")[0]
        f = deck.path / "slides" / f"{sid}.yaml"
        if not f.exists():
            skipped.append(f"slide {idx}: {sid} no longer exists")
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        before = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
        card_items = {}
        for shape in slide.shapes:
            if not shape.name.startswith(sid + "."):
                continue
            el = shape.name.split(".", 1)[1]
            m = re.fullmatch(r"bullets\[(\d+)\]", el)
            if m and shape.has_text_frame:  # a bullet drawn as a card
                paras = [p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip()]
                card_items[int(m.group(1))] = paras[0] + (": " + " ".join(paras[1:]) if len(paras) > 1 else "") if paras else ""
                continue
            if el in SCALAR and shape.has_text_frame:
                new = _strip_quote("\n".join(p.text for p in shape.text_frame.paragraphs).strip(), el)
                old = str(data.get(el, ""))
                if new != old:
                    changes.append((f"{sid}.{el}", old, new))
                    data[el] = new
            elif el == "bullets" and shape.has_text_frame:
                _, items = _bullets(shape.text_frame, False)
                old = [str(b) for b in data.get("bullets") or []]
                if items != old:
                    changes.append((f"{sid}.bullets", old, items))
                    data["bullets"] = items
            elif el in ("left.heading", "right.heading") and shape.has_text_frame:
                side = el.split(".")[0]
                col = data.get(side) or {}
                col = {"bullets": col} if isinstance(col, list) else col
                new = shape.text_frame.text.strip()
                if new != str(col.get("heading") or ""):
                    changes.append((f"{sid}.{el}", col.get("heading"), new))
                    col["heading"] = new
                data[side] = col
            elif el in ("left.bullets", "right.bullets") and shape.has_text_frame:
                side = el.split(".")[0]
                col = data.get(side) or {}
                col = {"bullets": col} if isinstance(col, list) else col
                _, items = _bullets(shape.text_frame, False)
                if items != [str(b) for b in col.get("bullets") or []]:
                    changes.append((f"{sid}.{el}", col.get("bullets"), items))
                    col["bullets"] = items
                data[side] = col
            elif el in ("left", "right") and shape.has_text_frame:
                col = data.get(el) or {}
                if isinstance(col, list):
                    col = {"bullets": col}
                heading, items = _bullets(shape.text_frame, bool(col.get("heading")))
                if heading is not None and heading != col.get("heading"):
                    changes.append((f"{sid}.{el}.heading", col.get("heading"), heading))
                    col["heading"] = heading
                if items != [str(b) for b in col.get("bullets") or []]:
                    changes.append((f"{sid}.{el}.bullets", col.get("bullets"), items))
                    col["bullets"] = items
                data[el] = col
            elif el == "table" and shape.has_table:
                t = data.get("table") or {}
                grid = [[c.text for c in row.cells] for row in shape.table.rows]
                head = bool(t.get("header"))
                new_header, new_rows = (grid[0], grid[1:]) if head else (None, grid)
                old_rows = [[str(c) for c in r] for r in t.get("rows") or []]
                if head and new_header != [str(c) for c in t["header"]]:
                    changes.append((f"{sid}.table.header", t["header"], new_header))
                    t["header"] = new_header
                if new_rows != old_rows:
                    # keep numbers as numbers
                    conv = [[_num(c) for c in r] for r in new_rows]
                    changes.append((f"{sid}.table.rows", "…", f"{len(conv)} rows"))
                    t["rows"] = conv
                data["table"] = t
            elif el == "chart":
                pass  # chart data is edited with pmo set, not in PowerPoint
        if card_items:
            old = [str(b) for b in data.get("bullets") or []]
            from .shapes import STEP_PREFIX
            for k, v in card_items.items():  # steps/agenda show "1. " as a drawn number: keep the original
                if k <= len(old) and STEP_PREFIX.sub("", old[k - 1]) == v:
                    card_items[k] = old[k - 1]
            items = [card_items[k] for k in sorted(card_items) if card_items[k]]
            if items != old:
                changes.append((f"{sid}.bullets", old, items))
                data["bullets"] = items
        notes = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        if notes != str(data.get("notes") or "").strip() and (notes or data.get("notes")):
            changes.append((f"{sid}.notes", data.get("notes"), notes))
            data["notes"] = notes or None
            if not notes:
                data.pop("notes")
        after = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
        if after != before:
            if not snapped:
                snapshot(deck)
                snapped = True
            f.write_text(after, encoding="utf-8")
    for addr, old, new in changes:
        _log(deck, addr + " (PowerPoint)", old, new)
    return changes, skipped


def _num(v):
    s = str(v).strip()
    try:
        return int(s.replace(",", "")) if re.fullmatch(r"-?[\d,]+", s) else float(s) if re.fullmatch(r"-?\d+\.\d+", s) else s
    except ValueError:
        return s
