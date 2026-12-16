"""Layout catalogue: fields each layout accepts and where its boxes sit.

Geometry is in inches on a 13.333 x 7.5 (16:9) canvas and is scaled to the theme's size.
render.py draws these boxes; check.py uses the same boxes to estimate text overflow.
"""

TITLE = (0.6, 0.4, 12.13, 1.0)
BODY = (0.6, 1.6, 12.13, 5.3)

LAYOUTS = {
    "cover": {
        "fields": {"title": "main title", "subtitle": "optional: presenter / date / tagline"},
        "boxes": {"title": (0.9, 2.2, 11.5, 1.7), "subtitle": (0.9, 4.0, 11.5, 1.0)},
    },
    "section": {
        "fields": {"title": "section name", "subtitle": "optional one line"},
        "boxes": {"title": (0.9, 2.7, 11.5, 1.4), "subtitle": (0.9, 4.2, 11.5, 0.8)},
    },
    "bullets": {
        "fields": {"title": "the slide's message as a claim",
                   "bullets": "list, max 5; indent a line with 2 spaces for a sub-point. 2-4 short flat points are drawn as cards automatically",
                   "style": "optional: list (never cards) | cards"},
        "boxes": {"title": TITLE, "bullets": BODY},
    },
    "two-col": {
        "fields": {"title": "message", "left": "{heading, bullets}", "right": "{heading, bullets}"},
        "boxes": {"title": TITLE, "left": (0.6, 1.6, 5.9, 5.3), "right": (6.83, 1.6, 5.9, 5.3)},
    },
    "image": {
        "fields": {"title": "message", "image": "path relative to the deck folder", "caption": "optional"},
        "boxes": {"title": TITLE, "image": (0.6, 1.6, 12.13, 4.8), "caption": (0.6, 6.5, 12.13, 0.5)},
    },
    "chart": {
        "fields": {
            "title": "message",
            "chart": "{type: bar|column|line|pie, categories: [...], series: {name: [values]}, unit: optional}",
            "note": "optional source / footnote",
        },
        "boxes": {"title": TITLE, "chart": (0.6, 1.6, 12.13, 4.9), "note": (0.6, 6.55, 12.13, 0.45)},
    },
    "table": {
        "fields": {"title": "message", "table": "{header: [...], rows: [[...], ...]}", "note": "optional"},
        "boxes": {"title": TITLE, "table": (0.6, 1.6, 12.13, 4.9), "note": (0.6, 6.55, 12.13, 0.45)},
    },
    "big-number": {
        "fields": {"title": "optional message", "number": "e.g. 12.4 ล้าน", "label": "what the number means"},
        "boxes": {"title": TITLE, "number": (0.6, 2.0, 12.13, 2.4), "label": (0.6, 4.5, 12.13, 1.2)},
    },
    "quote": {
        "fields": {"quote": "the quote", "by": "optional speaker"},
        "boxes": {"quote": (1.2, 1.8, 10.9, 3.2), "by": (1.2, 5.1, 10.9, 0.6)},
    },
    "closing": {
        "fields": {"title": "e.g. ขอบคุณ / next step", "subtitle": "optional contact or call to action"},
        "boxes": {"title": (0.9, 2.6, 11.5, 1.5), "subtitle": (0.9, 4.2, 11.5, 1.0)},
    },
}

COMMON_FIELDS = {"layout": "one of the layouts", "notes": "speaker notes (optional)", "src": "fact ids used, e.g. [F1, F3]"}

# font size role for each text element (see theme.sizes)
SIZE_ROLE = {
    "title": "title", "subtitle": "body", "bullets": "body", "left": "body", "right": "body",
    "caption": "small", "note": "small", "label": "body", "number": "big_number", "quote": "title", "by": "body",
}


def card_boxes(n, text_h=None):
    """Geometry for n cards in the body area: (card, number, text) boxes, 16:9 inches.
    With text_h (inches of text actually needed) the cards shrink to fit and sit centred
    in the body area, instead of tall cards with an empty bottom."""
    x0, y0, w, h = 0.6, 1.95, 12.13, 4.75
    if text_h is not None:
        new_h = max(3.0, min(h, 1.3 + text_h + 0.5))
        y0, h = y0 + (h - new_h) / 2, new_h
    gap = 0.3
    cw = (w - gap * (n - 1)) / n
    out = []
    for i in range(n):
        x = x0 + i * (cw + gap)
        out.append(((x, y0, cw, h), (x + 0.3, y0 + 0.35, cw - 0.6, 0.8), (x + 0.3, y0 + 1.3, cw - 0.6, h - 1.6)))
    return out


def scaled(box, theme):
    w, h = theme.get("size_in", [13.333, 7.5])
    sx, sy = w / 13.333, h / 7.5
    x, y, bw, bh = box
    return (x * sx, y * sy, bw * sx, bh * sy)


def describe(name=None) -> str:
    names = [name] if name else list(LAYOUTS)
    out = []
    for n in names:
        if n not in LAYOUTS:
            return f"unknown layout: {n}. Have: {', '.join(LAYOUTS)}"
        fields = ", ".join(f"{k}: {v}" for k, v in LAYOUTS[n]["fields"].items())
        out.append(f"{n} -> {fields}")
    out.append("all -> " + ", ".join(f"{k}: {v}" for k, v in COMMON_FIELDS.items()))
    return "\n".join(out)
