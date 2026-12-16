"""Text measuring shared by render (pick a font size) and check (flag overflow).

The estimate is rough on purpose: average glyph ~0.52 em wide, Thai marks above/below
a consonant take no width. Good enough to choose between 22pt and 30pt, no font files needed.
"""
import math
import unicodedata

LIST_SPACING = 1.7   # line height incl. space_after for bullet lists
TEXT_SPACING = 1.2


def width(s: str) -> int:
    return sum(1 for ch in s if unicodedata.category(ch) != "Mn")


def lines(paragraphs, size, box_w_in):
    cpl = max(1, int(box_w_in * 72 / (size * 0.52)))
    return sum(max(1, math.ceil(width(p) / cpl)) for p in paragraphs)


def height_pt(paragraphs, size, box_w_in, spacing=LIST_SPACING):
    return lines(paragraphs, size, box_w_in) * size * spacing


def best_size(paragraphs, box_w_in, box_h_in, lo, hi, spacing=LIST_SPACING, fill=0.9):
    """Largest whole size in [lo, hi] whose text fills at most `fill` of the box (lo if none fits)."""
    have = box_h_in * 72 * fill
    for size in range(int(hi), int(lo) - 1, -1):
        if height_pt(paragraphs, size, box_w_in, spacing) <= have:
            return size
    return int(lo)


# ---- when a bullet slide is drawn as cards instead of a list ----
CARD_MAX_ITEMS = 4
CARD_MAX_CHARS = 60


def as_cards(data: dict) -> bool:
    """bullets layout with 2-4 short, flat points -> cards (fills the slide, bigger text).
    `style: list` in the slide YAML keeps the plain list."""
    if data.get("layout") != "bullets" or data.get("style") == "list":
        return data.get("style") == "cards" and data.get("layout") == "bullets"
    items = [str(b) for b in data.get("bullets") or []]
    return (2 <= len(items) <= CARD_MAX_ITEMS
            and not any(b.startswith("  ") for b in items)
            and all(width(b) <= CARD_MAX_CHARS for b in items))
