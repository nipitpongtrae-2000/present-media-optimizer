"""Geometry for the diagram-like layouts (timeline, process, stats, agenda, compare).

Each builder returns a list of primitives that render.py (PowerPoint) and html.py (preview) draw the
same way, and that check.py inspects (font sizes, overlaps) without rendering anything.
A primitive is a dict:
  {"kind": "rect" | "oval", "box": (x, y, w, h), "fill": role-or-hex, "alpha": %, "round": 0-0.5}
  {"kind": "text", "name": "S03.bullets[2]", "box": ..., "paras": [(text, size, color, bold, font_kind)],
   "align": "left|center|right", "anchor": "top|middle|bottom"}
Boxes are 16:9 inches (13.333 x 7.5) like layouts.py. Each item keeps the address Sxx.bullets[i]
(two paragraphs = "head: detail"), so pmo set / find / pull work exactly as on a bullet list.
"""
import re

from . import fit

X0, X1 = 0.6, 12.73          # content area, left/right
Y0, Y1 = 1.75, 6.85          # below the title rule, above the footer
W = X1 - X0


def split(item):
    head, sep, rest = str(item).strip().partition(": ")
    return (head, rest) if sep and rest else (str(item).strip(), None)


STEP_PREFIX = re.compile(r"^\s*(ขั้นที่\s*\d+|ขั้นตอนที่\s*\d+|step\s*\d+|\d+[.)])\s*[:.\-–]?\s*", re.I)
TIME_HEAD = re.compile(
    r"^(Q[1-4]|H[12]|(19|20|25)\d\d|ปี|เดือน|ไตรมาส|สัปดาห์|วันที่|week|phase|เฟส|ระยะ|"
    r"ม\.?ค|ก\.?พ|มี\.?ค|เม\.?ย|พ\.?ค|มิ\.?ย|ก\.?ค|ส\.?ค|ก\.?ย|ต\.?ค|พ\.?ย|ธ\.?ค|"
    r"jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", re.I)
AGENDA_TITLE = re.compile(r"(วาระ|agenda|หัวข้อวันนี้|หัวข้อที่จะคุย|สารบัญ|contents|outline)", re.I)
NUM_HEAD = re.compile(r"^[+\-]?[\d,.]+\s*(%|x|เท่า|ล้าน|พัน|หมื่น|แสน|บาท|คน|ราย|k|m|b)?", re.I)
FIT = {"ok": True}  # set False by _fit_items when the text doesn't fit even at the smallest size
STYLES = ("list", "cards", "timeline", "process", "stats", "agenda")


def style_of(data: dict) -> str:
    """Which drawing a bullets-like slide gets. Explicit `style:` (or layout timeline/process/stats/agenda)
    wins; otherwise the content decides: numbers with labels -> stats, dated points -> timeline,
    numbered steps -> process, agenda title -> agenda, 2-4 short points -> cards, else list."""
    layout = data.get("layout")
    if layout in ("timeline", "process", "stats", "agenda"):
        return layout
    if layout != "bullets":
        return ""
    style = data.get("style")
    if style in STYLES:
        return style
    items = [str(b) for b in data.get("bullets") or []]
    flat = items and not any(b.startswith("  ") for b in items)
    if not flat:
        return "list"
    heads = [split(b) for b in items]
    n = len(items)
    if 3 <= n <= 6 and all(STEP_PREFIX.match(b) for b in items):
        return "process"
    if 2 <= n <= 4 and all(d and NUM_HEAD.match(h) and fit.width(h) <= 18 for h, d in heads):
        return "stats"
    if 3 <= n <= 6 and all(d and TIME_HEAD.match(h) and fit.width(h) <= 22 for h, d in heads):
        return "timeline"
    if 3 <= n <= 8 and AGENDA_TITLE.search(str(data.get("title") or "")) and all(fit.width(b) <= 50 for b in items):
        return "agenda"
    if fit.as_cards(data):
        return "cards"
    return "list"


def _orphans(items, size, w, detail_drop=4):
    w = w - 0.1  # real text width (box minus insets): where the lines will actually break
    return any(fit.orphan(head, size, w, True) or (detail and fit.orphan(detail, size - detail_drop, w))
               for head, detail in items)


def _fit_items(items, w, h, lo, hi, detail_drop=4):
    """One font size for all items: head at size, detail at size - detail_drop, all fit in w x h.
    Prefers a size where no line ends with a lone tiny piece (a word that looks broken)."""
    first = None
    for size in range(int(hi), int(lo) - 1, -1):
        if _fits_at(items, w, h, size, detail_drop):
            first = first or size
            if not _orphans(items, size, w, detail_drop):
                return size
            if size <= first - 3:          # don't shrink more than 3pt just to move a word
                break
    if first:
        return first
    FIT["ok"] = False
    return int(lo)


def _fits_at(items, w, h, size, detail_drop=4):
    if True:
        ok = True
        for it in items:
            head, detail = it
            need = fit.height_pt([head], size, w * 0.85, fit.TEXT_SPACING)
            if detail:
                need += fit.height_pt([detail], size - detail_drop, w * 0.85, fit.TEXT_SPACING) + size * 0.3
            if need > h * 72 * 0.9:
                ok = False
                break
        return ok


def _need_in(pairs, size, w, detail_drop=4):
    """Height in inches of the tallest head+detail item at this size."""
    best = 0
    for head, detail in pairs:
        need = fit.height_pt([head], size, w * 0.85, fit.TEXT_SPACING)
        if detail:
            need += fit.height_pt([detail], size - detail_drop, w * 0.85, fit.TEXT_SPACING) + size * 0.3
        best = max(best, need)
    return best / 72


def _item_text(name, box, head, detail, size, head_color="text", align="left", anchor="top", detail_drop=4):
    paras = [(head, size, head_color, bool(detail), "heading" if detail else "body")]
    if detail:
        paras.append((detail, size - detail_drop, "muted", False, "body"))
    return {"kind": "text", "name": name, "box": box, "paras": paras, "align": align, "anchor": anchor}


def _num_text(name, box, s, size, color="on_primary"):
    return {"kind": "text", "name": name, "box": box, "paras": [(s, size, color, True, "heading")],
            "align": "center", "anchor": "middle"}


def timeline(sid, theme, items):
    """Horizontal line with a dot per point; under each dot the date/phase in bold and the detail."""
    body = theme["sizes"]["body"]
    n = len(items)
    pairs = [split(i) for i in items]
    cw = W / n
    tw = cw - 0.25
    size = _fit_items(pairs, tw, 3.0, body - 6, body + 8)
    need = _need_in(pairs, size, tw) + 0.3
    group = 1.45 + 0.45 + need                      # numbers above the line + gap + text
    ly = max(Y0 + 1.45, Y0 + ((Y1 - Y0) - group) / 2 + 1.45)
    th = Y1 - (ly + 0.45)
    out = [{"kind": "rect", "box": (X0, ly - 0.03, W, 0.06), "fill": "primary", "alpha": 35}]
    for i, (head, detail) in enumerate(pairs, start=1):
        cx = X0 + (i - 0.5) * cw
        last = i == n
        out.append({"kind": "oval", "box": (cx - 0.22, ly - 0.22, 0.44, 0.44), "fill": "accent" if last else "primary"})
        out.append({"kind": "oval", "box": (cx - 0.09, ly - 0.09, 0.18, 0.18), "fill": "bg"})
        out.append(_item_text(f"{sid}.bullets[{i}]", (cx - tw / 2, ly + 0.45, tw, th), head, detail, size,
                              head_color="primary", align="center"))
        out.append({"kind": "rect", "box": (cx - 0.01, ly - 0.95, 0.02, 0.6), "fill": "primary", "alpha": 35})
        out.append(_num_text(f"{sid}.tl{i}.no", (cx - 0.5, ly - 1.45, 1.0, 0.5), f"{i:02d}", body - 4, "muted"))
    return out, size


def process_rows(sid, theme, pairs):
    """5-6 steps (or long ones): one row per step down the slide, number circles joined by a line,
    head on the left, detail beside it. Wide text boxes: no squeezed columns, no broken words."""
    body = theme["sizes"]["body"]
    n = len(pairs)
    rh = min(1.15, (Y1 - Y0) / n)
    top = Y0 + ((Y1 - Y0) - rh * n) / 2
    d = min(0.62, rh * 0.62)
    tw = X1 - X0 - 1.25
    size = _fit_items(pairs, tw / 0.85, rh - 0.12, body - 6, body, detail_drop=4)
    out = [{"kind": "rect", "box": (X0 + d / 2 - 0.02, top + rh / 2, 0.04, rh * (n - 1)), "fill": "primary", "alpha": 30}]
    for i, (head, detail) in enumerate(pairs, start=1):
        y = top + (i - 1) * rh
        last = i == n
        out.append({"kind": "rect", "box": (X0 + d + 0.25, y + 0.07, W - d - 0.25, rh - 0.14), "fill": "surface", "round": 0.2})
        out.append({"kind": "oval", "box": (X0, y + (rh - d) / 2, d, d), "fill": "accent" if last else "primary"})
        out.append(_num_text(f"{sid}.step{i}.no", (X0, y + (rh - d) / 2, d, d), str(i), body - 2))
        out.append(_item_text(f"{sid}.bullets[{i}]", (X0 + d + 0.5, y + 0.04, tw - 0.2, rh - 0.08), head, detail, size,
                              head_color="accent" if last else "primary", anchor="middle"))
    return out, size


def process(sid, theme, items):
    """Numbered steps left to right: a card per step, a circle with the step number, arrows between.
    5+ steps, or steps too long for narrow cards, go down the slide in rows instead."""
    body = theme["sizes"]["body"]
    n = len(items)
    pairs = [split(STEP_PREFIX.sub("", str(i))) for i in items]
    if n >= 5 or not _fits_at(pairs, (W - 0.45 * (n - 1)) / n - 0.4, Y1 - 2.0 - 1.35, body - 2):
        return process_rows(sid, theme, pairs)
    gap = 0.45
    cw = (W - gap * (n - 1)) / n
    tw = cw - 0.4
    size = _fit_items(pairs, tw, Y1 - 2.0 - 1.35, body - 6, body + 6)
    h = min(Y1 - 2.0, max(2.8, 1.35 + _need_in(pairs, size, tw) + 0.45))
    y = 2.0 + ((Y1 - 2.0) - h) / 2
    th = h - 1.35
    out = []
    for i, (head, detail) in enumerate(pairs, start=1):
        x = X0 + (i - 1) * (cw + gap)
        out.append({"kind": "rect", "box": (x, y, cw, h), "fill": "surface", "round": 0.06})
        out.append({"kind": "rect", "box": (x, y, cw, 0.1), "fill": "accent" if i == n else "primary"})
        out.append({"kind": "oval", "box": (x + 0.2, y + 0.35, 0.7, 0.7), "fill": "accent" if i == n else "primary"})
        out.append(_num_text(f"{sid}.step{i}.no", (x + 0.2, y + 0.35, 0.7, 0.7), str(i), body - 2))
        out.append(_item_text(f"{sid}.bullets[{i}]", (x + 0.2, y + 1.2, tw, th), head, detail, size))
        if i < n:
            out.append({"kind": "text", "name": f"{sid}.step{i}.arrow", "box": (x + cw, y + h / 2 - 0.4, gap, 0.8),
                        "paras": [("›", body + 14, "accent", True, "heading")], "align": "center", "anchor": "middle"})
    return out, size


def stats(sid, theme, items):
    """2-4 big numbers in a row, each with its label under it, thin dividers between."""
    S = theme["sizes"]
    n = len(items)
    pairs = [split(i) for i in items]
    cw = W / n
    numbers = [h for h, _ in pairs]
    big = S["big_number"]
    for size in range(big, 35, -2):  # one size for all numbers, fits the narrowest column
        if all(fit.width(s) * size * 0.55 <= (cw - 0.4) * 72 for s in numbers):
            big = size
            break
    else:
        big = 36
        FIT["ok"] = False
    labels = [(d or "", None) for _, d in pairs]
    lsize = _fit_items(labels, cw - 0.5, 1.6, S["body"] - 6, S["body"] + 2)
    out = []
    for i, (num, label) in enumerate(pairs, start=1):
        x = X0 + (i - 1) * cw
        if i > 1:
            out.append({"kind": "rect", "box": (x - 0.01, 2.6, 0.02, 3.0), "fill": "muted", "alpha": 30})
        paras = [(num, big, "accent", True, "heading")]
        if label:
            paras.append((label, lsize, "text", False, "body"))
        out.append({"kind": "text", "name": f"{sid}.bullets[{i}]", "box": (x + 0.2, 2.2, cw - 0.4, 3.9),
                    "paras": paras, "align": "center", "anchor": "middle"})
    return out, min(lsize, big)


def agenda(sid, theme, items):
    """Numbered agenda rows; more than 4 items go in two columns."""
    body = theme["sizes"]["body"]
    n = len(items)
    cols = 1 if n <= 4 else 2
    rows = -(-n // cols)
    colw = (W - 0.6 * (cols - 1)) / cols
    rh = min(1.3 if rows <= 4 else 1.0, (Y1 - Y0) / rows)
    y0 = Y0 + ((Y1 - Y0) - rh * rows) / 2
    texts = [(STEP_PREFIX.sub("", str(i)), None) for i in items]
    size = _fit_items(texts, colw - 1.3, rh - 0.15, body - 4, body + 6)
    out = []
    for i, (t, _) in enumerate(texts, start=1):
        c, r = divmod(i - 1, rows)
        x, y = X0 + c * (colw + 0.6), y0 + r * rh
        out.append({"kind": "rect", "box": (x, y + 0.08, colw, rh - 0.16), "fill": "surface", "round": 0.12})
        out.append({"kind": "rect", "box": (x, y + 0.08, 0.95, rh - 0.16), "fill": "primary", "round": 0.12})
        out.append(_num_text(f"{sid}.ag{i}.no", (x, y + 0.08, 0.95, rh - 0.16), f"{i:02d}", body))
        out.append({"kind": "text", "name": f"{sid}.bullets[{i}]", "box": (x + 1.2, y + 0.08, colw - 1.35, rh - 0.16),
                    "paras": [(t, size, "text", False, "body")], "align": "left", "anchor": "middle"})
    return out, size


def compare(sid, theme, data):
    """Two panels side by side (left = primary, right = accent header) with a VS badge between."""
    body = theme["sizes"]["body"]
    out = []
    pw = (W - 0.9) / 2
    cols = {}
    for side in ("left", "right"):
        col = data.get(side) or {}
        cols[side] = {"bullets": col} if isinstance(col, list) else col
    texts = [[(str(b), None) for b in c.get("bullets") or []] for c in cols.values()]
    bh = Y1 - 2.95
    size = min(fit.best_size([t for t, _ in tt] or [""], pw - 0.6, bh, lo=body - 6, hi=body + 2) for tt in texts)
    for k, side in enumerate(("left", "right")):
        x = X0 + k * (pw + 0.9)
        role = "primary" if side == "left" else "accent"
        out.append({"kind": "rect", "box": (x, 1.8, pw, Y1 - 1.8), "fill": "surface", "round": 0.05})
        out.append({"kind": "rect", "box": (x, 1.8, pw, 0.95), "fill": role, "round": 0.05})
        out.append({"kind": "text", "name": f"{sid}.{side}.heading", "box": (x + 0.3, 1.8, pw - 0.6, 0.95),
                    "paras": [(str(cols[side].get("heading") or ""), body + 2, "on_primary", True, "heading")],
                    "align": "center", "anchor": "middle"})
        out.append({"kind": "bullets", "name": f"{sid}.{side}.bullets", "box": (x + 0.3, 3.0, pw - 0.6, bh),
                    "items": [str(b) for b in cols[side].get("bullets") or []], "size": size})
    cx = X0 + pw + 0.45
    out.append({"kind": "oval", "box": (cx - 0.45, 1.83, 0.9, 0.9), "fill": "bg"})
    out.append({"kind": "oval", "box": (cx - 0.38, 1.9, 0.76, 0.76), "fill": "text"})
    out.append(_num_text(f"{sid}.vs", (cx - 0.38, 1.9, 0.76, 0.76), "VS", body - 6, "bg"))
    return out, size


def two_col(sid, theme, data):
    """Two equal panels, each with a heading band and its bullets in big type, sized to the content
    and centred on the slide: no half-empty slide when each side has only 2-3 short points."""
    body = theme["sizes"]["body"]
    out = []
    pw = (W - 0.5) / 2
    cols = {}
    for side in ("left", "right"):
        col = data.get(side) or {}
        cols[side] = {"bullets": col} if isinstance(col, list) else col
    lists = [[str(b) for b in c.get("bullets") or []] or [""] for c in cols.values()]
    from . import icons as ic
    names = ic.for_items(data, [f"{c.get('heading') or ''}: {' '.join(map(str, c.get('bullets') or []))}" for c in cols.values()])
    avail = Y1 - Y0 - 1.0
    tw = pw - 0.8 - 0.5          # minus the bullet indent
    size = min(fit.best_size(tt, tw, avail, lo=body - 4, hi=body + 8, fill=0.8) for tt in lists)
    need = max(fit.height_pt(tt, size, tw) for tt in lists) / 72
    bh = min(avail, max(1.6, need + 0.5))
    ph = 1.0 + bh
    top = Y0 + ((Y1 - Y0) - ph) / 2
    for k, side in enumerate(("left", "right")):
        x = X0 + k * (pw + 0.5)
        out.append({"kind": "rect", "box": (x, top, pw, ph), "fill": "surface", "round": 0.05})
        out.append({"kind": "rect", "box": (x, top, pw, 0.9), "fill": "primary", "round": 0.05})
        out.append({"kind": "rect", "box": (x, top + 0.6, pw, 0.3), "fill": "primary"})
        hx = x + 0.4
        if names:
            out.append({"kind": "icon", "name": f"{sid}.{side}.icon", "box": (x + 0.35, top + 0.2, 0.5, 0.5),
                        "icon": names[k], "color": "on_primary"})
            hx = x + 1.05
        out.append({"kind": "text", "name": f"{sid}.{side}.heading", "box": (hx, top, pw - (hx - x) - 0.4, 0.9),
                    "paras": [(str(cols[side].get("heading") or ""), body + 4, "on_primary", True, "heading")],
                    "align": "left", "anchor": "middle"})
        out.append({"kind": "bullets", "name": f"{sid}.{side}.bullets", "box": (x + 0.4, top + 1.1, pw - 0.8, bh - 0.2),
                    "items": [str(b) for b in cols[side].get("bullets") or []], "size": size, "anchor": "middle"})
    return out, size


def build(sid, theme, data):
    """(primitives, smallest item font size, fits) for a slide drawn by this module, or (None, None, True)."""
    FIT["ok"] = True
    if data.get("layout") == "compare":
        prims, size = compare(sid, theme, data)
        return prims, size, size > theme["sizes"]["body"] - 6
    if data.get("layout") == "two-col" and data.get("style") != "plain":
        prims, size = two_col(sid, theme, data)
        return prims, size, size > theme["sizes"]["body"] - 4
    style = style_of(data)
    items = data.get("bullets") or []
    if style in ("timeline", "process", "stats", "agenda") and items:
        prims, size = {"timeline": timeline, "process": process, "stats": stats, "agenda": agenda}[style](sid, theme, items)
        return prims, size, FIT["ok"]
    return None, None, True


def overlaps(a, b, pad=0.02):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax + aw - pad > bx and bx + bw - pad > ax and ay + ah - pad > by and by + bh - pad > ay
