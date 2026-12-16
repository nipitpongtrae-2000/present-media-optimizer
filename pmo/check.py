"""Cheap, rule-based QA so the AI only has to look at slides that were flagged."""
import math
import re
import unicodedata
from pathlib import Path

from . import fit
from . import theme as th
from .deck import Deck, texts
from .layouts import LAYOUTS, SIZE_ROLE, card_boxes, scaled

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
MAX_BULLETS = 6


_width = fit.width
_lines = fit.lines


def _numbers(s: str):
    out = set()
    for m in NUM.findall(s):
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
    if data.get("bullets") and fit.as_cards(data):
        items = [str(b) for b in data["bullets"]]
        for i, (_, _, tbox) in enumerate(card_boxes(len(items)), start=1):
            _, _, w, h = scaled(tbox, theme)
            need, have = fit.height_pt([items[i - 1]], sizes["body"] - 2, w, fit.TEXT_SPACING), h * 72
            if need > have * 1.02:
                issues.append(f"{sid}.bullets[{i}] – too long for a card (~{need / have:.0%}) – shorten, or set style: list")
    elif data.get("bullets"):
        fits("bullets", [str(b) for b in data["bullets"]], sizes["body"], 1.7)
    for side in ("left", "right"):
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
                "image": ["title", "image"], "big-number": ["number", "label"], "quote": ["quote"],
                "two-col": ["title", "left", "right"]}.get(layout, ["title"])
    for field in required:
        if not data.get(field):
            issues.append(f"{sid}.{field} – missing")
    if issues:
        return issues
    for key in ("bullets",):
        if len(data.get(key) or []) > MAX_BULLETS:
            issues.append(f"{sid}.bullets – {len(data[key])} bullets (max {MAX_BULLETS}) – split the slide")
    if layout == "image" and not (deck.path / data["image"]).exists():
        issues.append(f"{sid}.image – file not found: {data['image']}")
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
            for n in _numbers(value) - fact_numbers:
                issues.append(f"{sid}.{addr} – number {n} not found in facts.md – verify or add a fact")
    return issues


def run(deck: Deck, only=None):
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
    if fact_numbers is None:
        report.append("info – facts.md has no facts yet, number check skipped")
    return report
