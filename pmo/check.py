"""Cheap, rule-based QA so the AI only has to look at slides that were flagged."""
import math
import re
import unicodedata
from pathlib import Path

from . import fit
from . import images
from . import theme as th
from .deck import Deck, texts
from .layouts import LAYOUTS, SIZE_ROLE, card_boxes, scaled

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
# clock times are not facts: 7:00, 18:30, 9:00:15, 19.30 น.
TIME = re.compile(r"(?<![\d.,:])(?:[01]?\d|2[0-4])(?::[0-5]\d(?::[0-5]\d)?(?![\d.,:]\d)|\.[0-5]\d\s*น\.)")
MAX_BULLETS = 6


_width = fit.width
_lines = fit.lines


def _is_year(n: str) -> bool:
    """2026, 2569 (Thai year) etc. are dates, not facts to verify."""
    return n.isdigit() and len(n) == 4 and (1990 <= int(n) <= 2100 or 2530 <= int(n) <= 2650)


def _rounded_from(n: str, facts) -> bool:
    """81.8 on a slide is fine when facts say 81.81; 25 is fine for 25.3. Needs 2+ significant digits."""
    digits = n.replace(".", "").lstrip("0")
    if len(digits) < 2:
        return False
    d = len(n.split(".")[1]) if "." in n else 0
    v = float(n)
    for f in facts:
        try:
            fv = float(f)
        except ValueError:
            continue
        if fv != v and round(fv, d) == v:
            return True
    return False


def _numbers(s: str):
    out = set()
    for m in NUM.findall(TIME.sub(" ", s)):
        n = m.replace(",", "").rstrip(".")
        if "." not in n and len(n) == 1:
            continue  # single digits ("3 ข้อ") are not facts
        out.add(n)
    return out


def _overflow(sid, data, theme):
    layout = data["layout"]
    boxes = LAYOUTS[layout]["boxes"]
    sizes = theme["sizes"]
    issues = []

    def fits(el, paragraphs, size, spacing=1.2):
        if el not in boxes or not paragraphs:
            return
        _, _, w, h = scaled(boxes[el], theme)
        need = _lines(paragraphs, size, w) * size * spacing
        have = h * 72
        if need > have * 1.02:
            issues.append(f"{sid}.{el} – text too long (~{need / have:.0%} of box) – shorten or split")

    if layout in ("cover", "closing", "section") and data.get("title"):
        fits("title", str(data["title"]).split("\n"), sizes["cover"])
    elif data.get("title") and layout != "quote":
        fits("title", str(data["title"]).split("\n"), sizes["title"])
    from . import shapes as shp
    prims, size, ok = shp.build(sid, theme, data)
    if prims is not None:
        if not ok or size <= sizes["body"] - 6:
            el = "bullets" if layout != "compare" else "left/right"
            issues.append(f"{sid}.{el} – text too long for this layout (font would be {size}pt, small) – shorten, or split the slide")
    elif data.get("bullets") and shp.style_of(data) == "cards":
        from .render import card_size
        items = [str(b) for b in data["bullets"]]
        size, _ = card_size(theme, items)
        if size <= sizes["body"] - 6:
            issues.append(f"{sid}.bullets – card text too long – shorten the points, or set style: list")
    elif data.get("bullets"):
        fits("bullets", [str(b) for b in data["bullets"]], sizes["body"], 1.7)
    if data.get("text") and "bullets" in boxes:
        fits("bullets", str(data["text"]).split("\n"), sizes["body"], 1.2)
    for side in (("left", "right") if prims is None else ()):
        col = data.get(side)
        if isinstance(col, list):
            col = {"bullets": col}
        if isinstance(col, dict):
            paras = ([str(col["heading"])] if col.get("heading") else []) + [str(b) for b in col.get("bullets") or []]
            fits(side, paras, sizes["body"], 1.7)
    for el in ("subtitle", "caption", "note", "label", "quote", "by"):
        if data.get(el):
            fits(el, str(data[el]).split("\n"), sizes[SIZE_ROLE[el]])
    return issues


def check_slide(deck: Deck, sid: str, data: dict, theme: dict, fact_numbers):
    issues = []
    layout = data.get("layout")
    if layout not in LAYOUTS:
        return [f"{sid}.layout – unknown layout '{layout}' – use one of: {', '.join(LAYOUTS)}"]
    required = {"bullets": ["title", "bullets"], "chart": ["title", "chart"], "table": ["title", "table"],
                "image": ["title", "image"], "image-text": ["title", "image"], "big-number": ["number", "label"], "quote": ["quote"],
                "two-col": ["title", "left", "right"], "compare": ["title", "left", "right"],
                "timeline": ["title", "bullets"], "process": ["title", "bullets"], "stats": ["title", "bullets"],
                "agenda": ["title", "bullets"]}.get(layout, ["title"])
    for field in required:
        if not data.get(field):
            issues.append(f"{sid}.{field} – missing")
    if issues:
        return issues
    for key in ("bullets",):
        if len(data.get(key) or []) > MAX_BULLETS:
            issues.append(f"{sid}.bullets – {len(data[key])} bullets (max {MAX_BULLETS}) – split the slide")
    for key in ("image", "background"):
        if data.get(key):
            try:
                images.resolve(deck.path, data[key])
            except images.ImageError as e:
                issues.append(f"{sid}.{key} – {e}")
    if layout == "image-text" and not (data.get("bullets") or data.get("text")):
        issues.append(f"{sid}.bullets – missing (or give text:)")
    if layout == "chart":
        cats = data["chart"].get("categories") or []
        for name, values in (data["chart"].get("series") or {}).items():
            if len(values) != len(cats):
                issues.append(f"{sid}.chart – series '{name}' has {len(values)} values for {len(cats)} categories")
        if data["chart"].get("type", "column") not in ("bar", "column", "line", "pie"):
            issues.append(f"{sid}.chart – unknown type {data['chart'].get('type')}")
    issues += _overflow(sid, data, theme)
    if fact_numbers is not None:
        for addr, value in texts(data):
            for n in sorted(_numbers(value) - fact_numbers):
                if _is_year(n) or _rounded_from(n, fact_numbers):
                    continue
                issues.append(f"{sid}.{addr} – number {n} not found in facts.md – verify or add a fact")
    return issues


# ---------- look checks (no rendering): the slides they flag are the only ones worth a picture ----------

def _lum(hexs):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexs[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (text role, background role, minimum ratio): body text 4.5:1, big titles/numbers 3:1 (WCAG)
PAIRS = [("text", "bg", 4.5), ("muted", "bg", 3.0), ("primary", "bg", 3.0), ("on_primary", "primary", 3.0),
         ("accent", "bg", 2.2), ("text", "surface", 4.5)]


def theme_contrast(theme):
    out = []
    for fg, bg, need in PAIRS:
        r = contrast(th.color(theme, fg), th.color(theme, bg))
        if r < need:
            out.append(f"theme.colors – low contrast {fg} on {bg} ({r:.1f}:1, need {need}:1) – "
                       f"pmo theme-set {theme['name']} colors.{fg} <darker or lighter hex>")
    return out


def look(deck, sid, data, theme, number):
    """Empty space and overlaps, estimated from the same boxes the renderer uses."""
    from . import render, shapes as shp
    out = []
    layout = data.get("layout")
    boxes = LAYOUTS.get(layout, {}).get("boxes", {})
    sizes = theme["sizes"]
    if shp.style_of(data) == "list" and data.get("bullets") and layout == "bullets":
        _, _, w, h = scaled(boxes["bullets"], theme)
        items = [str(b) for b in data["bullets"]]
        filled = fit.height_pt(items, render.list_size(theme, boxes["bullets"], items), w) / (h * 72)
        if filled < 0.25:
            out.append(f"{sid}.bullets – lots of empty space (~{filled:.0%} of the area) – add points, "
                       f"use another layout, or merge with the next slide")
    texts = []
    if data.get("title") and layout not in ("cover", "closing", "section", "quote"):
        tw = fit.em(str(data["title"]).split("\n")[0], True) * sizes["title"] / 72
        texts.append(("title", (0.6, 0.4, min(tw, 12.13), 1.0)))
    elif data.get("title"):
        texts.append(("title", boxes["title"]))
    prims, _, _ = shp.build(sid, theme, data)
    for p in prims or []:
        if p["kind"] in ("text", "bullets"):
            texts.append((p["name"].split(".", 1)[1], p["box"]))
    if prims is None:
        for el in ("bullets", "subtitle", "caption", "note", "label", "left", "right", "image", "chart", "table"):
            if data.get(el) and el in boxes:
                texts.append((el, boxes[el]))
    lp = render.logo_path(theme)
    if lp and not theme.get("logo_in_master"):
        from . import images
        lb = render.logo_box(theme, layout, images.size(lp))
        if lb:
            for el, box in texts:
                if shp.overlaps(lb, box):
                    out.append(f"{sid}.{el} – overlaps the logo – pmo logo {theme['name']} <file> --pos bottom-right|top-right, or shorten")
                    break
    if layout not in ("cover", "closing", "section"):
        for rb in theme.get("reserved") or []:
            hit = next((el for el, box in texts if shp.overlaps(tuple(rb), box, pad=0.05)), None)
            if hit:
                out.append(f"{sid}.{hit} – covers the template's own logo/footer area – shorten, or use a layout with less text")
                break
    return out


def run(deck: Deck, only=None, render=None):
    """Estimate-based checks, then (when Chrome/Edge/Chromium is installed) real-render checks.
    render=None -> on unless PMO_RENDER_CHECK=0."""
    theme = th.load(deck.theme_name)
    facts = deck.facts_text()
    fact_numbers = None
    if re.search(r"^- F\d+", facts, re.M):
        fact_numbers = _numbers(facts)
    report = []
    slides = deck.slides()
    if not slides:
        return ["no slides yet"]
    for sid, data in slides:
        if only and sid not in only:
            continue
        report += check_slide(deck, sid, data, theme, fact_numbers)
        if data.get("layout") in LAYOUTS:
            report += look(deck, sid, data, theme, None)
    if not only:
        report = theme_contrast(theme) + report
    if render is None:
        import os
        render = os.environ.get("PMO_RENDER_CHECK", "1") != "0"
    if render:
        from . import rendercheck
        real = rendercheck.measure(deck, only)
        if real is None:
            report.append("info – no Chrome/Edge found: overflow is estimated only (set PMO_BROWSER to a browser path)")
        else:
            report += [r for r in real if r not in report]
    if fact_numbers is None:
        report.append("info – facts.md has no facts yet, number check skipped")
    return report
