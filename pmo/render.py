"""Render a deck folder (slides/*.yaml + theme) into a .pptx. No AI needed here."""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from . import fit
from . import images
from . import shapes as shp
from . import theme as th
from .deck import Deck
from .layouts import LAYOUTS, SIZE_ROLE, card_boxes, image_text_boxes, scaled

CHART_TYPES = {
    "bar": XL_CHART_TYPE.BAR_CLUSTERED,
    "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "line": XL_CHART_TYPE.LINE_MARKERS,
    "pie": XL_CHART_TYPE.PIE,
}


# ---------- low level helpers ----------

def _rgb(theme, role):
    return RGBColor.from_string(th.color(theme, role))


def _font(run, theme, kind, size, color, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = _rgb(theme, color)
    name = theme["fonts"][kind]
    run.font.name = name
    # Thai is a "complex script": set the cs font too, or PowerPoint falls back to another font
    rpr = run._r.get_or_add_rPr()
    for old in rpr.findall(qn("a:cs")):
        rpr.remove(old)
    cs = etree.SubElement(rpr, qn("a:cs"))
    cs.set("typeface", name)
    latin = rpr.find(qn("a:latin"))
    if latin is not None:
        latin.addnext(cs)


def _bullet(paragraph, level, size):
    ppr = paragraph._p.get_or_add_pPr()
    indent = int(Pt(size) * 1.1)
    ppr.set("marL", str(indent * (level + 1)))
    ppr.set("indent", str(-indent))
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for el in ppr.findall(qn(tag)):
            ppr.remove(el)
    bu = etree.SubElement(ppr, qn("a:buChar"))
    bu.set("char", "•" if level == 0 else "–")


def _box(slide, name, box, theme):
    x, y, w, h = scaled(box, theme)
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = name
    tf = shape.text_frame
    tf.word_wrap = True
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, side, Inches(0.05))
    return shape


def text(slide, name, box, theme, value, *, size_role="body", color="text", kind="body",
         bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    if value in (None, ""):
        return None
    shape = _box(slide, name, box, theme)
    tf = shape.text_frame
    tf.vertical_anchor = anchor
    size = theme["sizes"][size_role]
    for i, line in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        _font(p.add_run(), theme, kind, size, color, bold)
        p.runs[0].text = line
    return shape


# PowerPoint only shrinks text with normAutofit after the owner edits it; LibreOffice shrinks it
# right away, so previews are built without it to show the real size.
AUTOFIT = {"on": True}


def _autofit(tf):
    if AUTOFIT["on"]:
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE


def _paras(items, heading=None):
    return ([str(heading)] if heading else []) + [str(i).strip() for i in items or []]


def list_size(theme, box, items, heading=None):
    """Font size that fills the box: few short points get bigger text (up to ~1.45x body)."""
    body = theme["sizes"]["body"]
    _, _, w, h = scaled(box, theme)
    return fit.best_size(_paras(items, heading), w, h, lo=body, hi=round(body * 1.45))


def bullets(slide, name, box, theme, items, heading=None, size=None):
    shape = _box(slide, name, box, theme)
    tf = shape.text_frame
    size = size or list_size(theme, box, items, heading)
    _autofit(tf)
    _, _, w, h = scaled(box, theme)
    if fit.height_pt(_paras(items, heading), size, w) < h * 72 * 0.55:
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE  # short list: centre it, no empty bottom half
    first = True
    if heading:
        p = tf.paragraphs[0]
        _font(p.add_run(), theme, "heading", size + 2, "primary", True)
        p.runs[0].text = str(heading)
        p.space_after = Pt(size * 0.6)
        first = False
    for item in items or []:
        item = str(item)
        level = 1 if item.startswith("  ") else 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        _bullet(p, level, size)
        p.space_after = Pt(size * 0.5)
        _font(p.add_run(), theme, "body", size - 4 * level, "text" if level == 0 else "muted")
        p.runs[0].text = item.strip()
    return shape


def _split(item):
    """'หัวข้อ: รายละเอียด' -> (heading, detail); no colon -> (text, None)."""
    head, sep, rest = str(item).strip().partition(": ")
    return (head, rest) if sep and rest else (str(item).strip(), None)


def card_size(theme, items):
    """One size for all cards. Narrow cards wrap Thai at spaces, so measure at 85% width."""
    body = theme["sizes"]["body"]
    boxes = card_boxes(len(items))
    def need(it, w, size):
        head, detail = _split(it)
        n = fit.height_pt([head], size, w * 0.85, fit.TEXT_SPACING, bold=bool(detail))
        if detail:
            n += fit.height_pt([detail], size - 4, w * 0.85, fit.TEXT_SPACING) + size * 0.4
        return n

    def orphans(it, w, size):
        head, detail = _split(it)
        w = w - 0.1
        return fit.orphan(head, size, w, bool(detail)) or bool(detail and fit.orphan(detail, size - 4, w))

    dims = [scaled(t, theme)[2:] for _, _, t in boxes]
    fitting = [s for s in range(body + 8, body - 7, -1)
               if all(need(it, w, s) <= h * 72 * 0.85 for it, (w, h) in zip(items, dims))]
    clean = [s for s in fitting[:4] if not any(orphans(it, w, s) for it, (w, _) in zip(items, dims))]
    size = (clean or fitting or [body - 6])[0]
    # card height from the real text width (w - insets), not the safety margin used to pick the size
    return size, max(need(it, (w - 0.1) / 0.85, size) for it, (w, _) in zip(items, dims)) / 72


def icon(slide, name, box, theme, icon_name, color="primary"):
    from . import icons as ic
    x, y, w, h = scaled(box, theme)
    pic = slide.shapes.add_picture(str(ic.colored(icon_name, th.color(theme, color))), Inches(x), Inches(y), Inches(w), Inches(h))
    pic.name = name
    return pic


def card_icon_prims(sid, i, cbox, nbox, icon_name):
    """Icon badge for card i: a primary circle with the icon in white, the number small at the right."""
    x, y = nbox[0], nbox[1] - 0.05
    return [{"kind": "oval", "box": (x, y, 0.85, 0.85), "fill": "primary"},
            {"kind": "icon", "name": f"{sid}.card{i}.icon", "box": (x + 0.2, y + 0.2, 0.45, 0.45), "icon": icon_name,
             "color": "on_primary"},
            {"kind": "text", "name": f"{sid}.card{i}.no", "box": (cbox[0] + cbox[2] - 1.0, y, 0.75, 0.5),
             "paras": [(f"{i:02d}", 16, "muted", True, "heading")], "align": "right", "anchor": "top"}]


def cards(slide, sid, theme, items, data=None):
    """2-4 short points as side-by-side cards. Each card's text box is named Sxx.bullets[i],
    so edits (pmo set Sxx.bullets[2]) and pmo pull work exactly as for a list.
    'หัวข้อ: รายละเอียด' puts the heading in bold and the detail below it."""
    from . import icons as ic
    size, need_in = card_size(theme, items)
    boxes = card_boxes(len(items), text_h=(need_in + 0.15) / (theme.get("size_in", [13.333, 7.5])[1] / 7.5))
    names = ic.for_items(data or {}, items)
    for i, (item, (cbox, nbox, tbox)) in enumerate(zip(items, boxes), start=1):
        x, y, w, h = scaled(cbox, theme)
        card = slide.shapes.add_shape(5, Inches(x), Inches(y), Inches(w), Inches(h))  # rounded rectangle
        card.name = f"{sid}.card{i}"
        card.adjustments[0] = 0.06
        card.fill.solid()
        card.fill.fore_color.rgb = _rgb(theme, "surface")
        card.line.fill.background()
        card.shadow.inherit = False
        if names:
            draw_prims(slide, sid, theme, card_icon_prims(sid, i, cbox, nbox, names[i - 1]))
        else:
            rect(slide, f"{sid}.card{i}.bar", (cbox[0] + 0.3, cbox[1] + 0.2, 0.9, 0.08), theme, "accent")
            text(slide, f"{sid}.card{i}.no", nbox, theme, f"{i:02d}", size_role="title", color="primary",
                 kind="heading", bold=True)
        head, detail = _split(item)
        t = text(slide, f"{sid}.bullets[{i}]", tbox, theme, head, color="text", bold=bool(detail),
                 kind="heading" if detail else "body")
        tf = t.text_frame
        tf.paragraphs[0].runs[0].font.size = Pt(size)
        tf.paragraphs[0].line_spacing = 1.1
        if detail:
            tf.paragraphs[0].space_after = Pt(size * 0.4)
            p = tf.add_paragraph()
            p.line_spacing = 1.1
            _font(p.add_run(), theme, "body", size - 4, "muted")
            p.runs[0].text = detail
        _autofit(tf)


def rect(slide, name, box, theme, fill):
    x, y, w, h = scaled(box, theme)
    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = name
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(theme, fill)
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def background(slide, theme, role):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(theme, role)


def _alpha(shape, pct):
    """Make a solid fill partly transparent (python-pptx has no API for it)."""
    clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
    a = etree.SubElement(clr, qn("a:alpha"))
    a.set("val", str(int(pct * 1000)))


def _oval(slide, name, box, theme, fill, alpha=None):
    x, y, w, h = scaled(box, theme)
    shape = slide.shapes.add_shape(9, Inches(x), Inches(y), Inches(w), Inches(h))  # oval
    shape.name = name
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(theme, fill)
    shape.line.fill.background()
    shape.shadow.inherit = False
    if alpha is not None:
        _alpha(shape, alpha)
    return shape


HERO = [  # (kind, box, fill, alpha) for cover/closing decoration; shared with html.py
    ("rect", (8.9, 0, 4.433, 7.5), "primary", None),
    ("oval", (7.9, 4.6, 3.6, 3.6), "accent", None),
    ("oval", (10.2, -1.2, 4.2, 4.2), "on_primary", 14),
    ("oval", (11.4, 4.2, 1.6, 1.6), "on_primary", 22),
    ("rect", (0.6, 6.7, 2.2, 0.08), "primary", None),
]
# with an imported template the bottom edge often holds the company's footer/logo: stay above it
HERO_TEMPLATE = [
    ("rect", (8.9, 0, 4.433, 6.9), "primary", None),
    ("oval", (8.2, 3.9, 2.6, 2.6), "accent", None),
    ("oval", (10.2, -1.2, 4.2, 4.2), "on_primary", 14),
    ("oval", (11.4, 4.6, 1.4, 1.4), "on_primary", 22),
]


def cover_background(theme, data):
    """Picture behind a cover/closing/section slide: the slide's own `background:`, else the cover
    picture imported with the company template (cover/closing only). `background: none` turns it off."""
    layout = data.get("layout")
    if layout not in ("cover", "closing", "section"):
        return None
    own = data.get("background")
    if own in ("none", False):
        return None
    if own:
        return own
    if layout != "section" and theme.get("cover_background"):
        return str(Path(theme["_dir"]) / theme["cover_background"])
    return None


def hero_shapes(theme):
    if theme.get("hero") is False:
        return []
    return HERO_TEMPLATE if theme.get("template") else HERO


def hero_art(slide, sid, theme):
    """Decoration for cover/closing: colour panel on the right with soft circles.
    Shapes are named Sxx.art* so pmo pull ignores them. Theme "hero": false turns it off."""
    for i, (kind, box, fill, alpha) in enumerate(hero_shapes(theme)):
        if kind == "rect":
            rect(slide, f"{sid}.art{i}", box, theme, fill)
        else:
            _oval(slide, f"{sid}.art{i}", box, theme, fill, alpha=alpha)


# ---------- primitives from shapes.py ----------

ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
ANCHOR = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}


def draw_prims(slide, sid, theme, prims):
    for k, p in enumerate(prims):
        kind = p["kind"]
        if kind in ("rect", "oval"):
            if kind == "oval":
                _oval(slide, f"{sid}.art.d{k}", p["box"], theme, p["fill"], alpha=p.get("alpha"))
                continue
            x, y, w, h = scaled(p["box"], theme)
            shape = slide.shapes.add_shape(5 if p.get("round") else 1, Inches(x), Inches(y), Inches(w), Inches(h))
            shape.name = f"{sid}.art.d{k}"
            if p.get("round"):
                shape.adjustments[0] = p["round"]
            shape.fill.solid()
            shape.fill.fore_color.rgb = _rgb(theme, p["fill"])
            shape.line.fill.background()
            shape.shadow.inherit = False
            if p.get("alpha"):
                _alpha(shape, p["alpha"])
        elif kind == "bullets":
            bullets(slide, p["name"], p["box"], theme, p["items"], size=p["size"])
        elif kind == "icon":
            icon(slide, p["name"], p["box"], theme, p["icon"], p.get("color", "primary"))
        elif kind == "text":
            shape = _box(slide, p["name"], p["box"], theme)
            tf = shape.text_frame
            tf.vertical_anchor = ANCHOR[p.get("anchor", "top")]
            for i, (t, size, color, bold, fkind) in enumerate(p["paras"]):
                para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                para.alignment = ALIGN[p.get("align", "left")]
                para.line_spacing = 1.1
                if i and len(p["paras"]) > 1:
                    para.space_before = Pt(p["paras"][0][1] * 0.3)
                _font(para.add_run(), theme, fkind, size, color, bold)
                para.runs[0].text = str(t)
            _autofit(tf)


# ---------- layouts ----------

def draw(slide, sid, data, theme, deck_dir):
    layout = data["layout"]
    boxes = LAYOUTS[layout]["boxes"]
    n = lambda el: f"{sid}.{el}"  # noqa: E731  shape names match edit addresses

    bgref = cover_background(theme, data)
    photo = bool(bgref)
    if photo:
        backdrop(slide, sid, theme, deck_dir, bgref)
    if layout in ("cover", "closing"):
        if not photo:
            hero_art(slide, sid, theme)
        rect(slide, n("bar"), (0.6, 2.3 if layout == "cover" else 2.7, 0.12, 1.5), theme, "accent")
        text(slide, n("title"), boxes["title"], theme, data.get("title"), size_role="cover",
             color=ON_PHOTO if photo else "primary", kind="heading", bold=True, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, n("subtitle"), boxes["subtitle"], theme, data.get("subtitle"), color=ON_PHOTO if photo else "muted")
        return
    if layout == "section":
        if not photo:
            background(slide, theme, "primary")
        text(slide, n("title"), boxes["title"], theme, data.get("title"), size_role="cover",
             color="on_primary", kind="heading", bold=True, anchor=MSO_ANCHOR.BOTTOM)
        text(slide, n("subtitle"), boxes["subtitle"], theme, data.get("subtitle"), color="on_primary")
        return
    if layout == "quote":
        text(slide, n("quote"), boxes["quote"], theme, f"“{data.get('quote', '')}”", size_role="title",
             color="primary", kind="heading", anchor=MSO_ANCHOR.MIDDLE)
        if data.get("by"):
            text(slide, n("by"), boxes["by"], theme, f"— {data['by']}", color="muted")
        return

    # every other layout has a title bar
    text(slide, n("title"), boxes["title"], theme, data.get("title"), size_role="title",
         color="primary", kind="heading", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, n("rule"), (0.6, 1.42, 1.2, 0.06), theme, "accent")

    prims, _, _ = shp.build(sid, theme, data)
    if prims is not None:
        draw_prims(slide, sid, theme, prims)
        return

    if layout == "bullets" and shp.style_of(data) == "cards":
        cards(slide, sid, theme, data["bullets"], data)
    elif layout in ("bullets", "timeline", "process", "stats", "agenda"):
        bullets(slide, n("bullets"), boxes["bullets"], theme, data.get("bullets"))
    elif layout == "two-col":
        cols = {}
        for side in ("left", "right"):
            col = data.get(side) or {}
            cols[side] = {"bullets": col} if isinstance(col, list) else col
        # same size on both sides
        size = min(list_size(theme, boxes[s], c.get("bullets"), c.get("heading")) for s, c in cols.items())
        for side, col in cols.items():
            bullets(slide, n(side), boxes[side], theme, col.get("bullets"), heading=col.get("heading"), size=size)
    elif layout == "image":
        _picture(slide, n("image"), boxes["image"], theme, deck_dir, data["image"], data.get("fit", "contain"))
        text(slide, n("caption"), boxes["caption"], theme, data.get("caption"), size_role="small",
             color="muted", align=PP_ALIGN.CENTER)
    elif layout == "image-text":
        b = image_text_boxes(data)
        _picture(slide, n("image"), b["image"], theme, deck_dir, data["image"], data.get("fit", "cover"))
        text(slide, n("caption"), b["caption"], theme, data.get("caption"), size_role="small",
             color="muted", align=PP_ALIGN.CENTER)
        if data.get("bullets"):
            bullets(slide, n("bullets"), b["bullets"], theme, data["bullets"])
        elif data.get("text"):
            t = text(slide, n("text"), b["bullets"], theme, data["text"], anchor=MSO_ANCHOR.MIDDLE)
            size = list_size(theme, b["bullets"], [data["text"]])
            for para in t.text_frame.paragraphs:
                para.line_spacing = 1.2
                for r in para.runs:
                    r.font.size = Pt(size)
            _autofit(t.text_frame)
    elif layout == "chart":
        _chart(slide, n("chart"), boxes["chart"], theme, data["chart"])
        text(slide, n("note"), boxes["note"], theme, data.get("note"), size_role="small", color="muted")
    elif layout == "table":
        _table(slide, n("table"), boxes["table"], theme, data["table"])
        text(slide, n("note"), boxes["note"], theme, data.get("note"), size_role="small", color="muted")
    elif layout == "big-number":
        text(slide, n("number"), boxes["number"], theme, data.get("number"), size_role="big_number",
             color="accent", kind="heading", bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM)
        text(slide, n("label"), boxes["label"], theme, data.get("label"), color="text", align=PP_ALIGN.CENTER)


def _picture(slide, name, box, theme, deck_dir, ref, mode="contain"):
    """A picture in box. mode contain = whole picture centred; cover = fill the box, trim the edges.
    A missing or unusable file draws a grey placeholder with the reason (pmo check reports it too)."""
    x, y, w, h = scaled(box, theme)
    try:
        path = images.prepare(Path(deck_dir), ref)
    except images.ImageError as e:
        ph = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
        ph.name = name
        ph.fill.solid()
        ph.fill.fore_color.rgb = _rgb(theme, "surface")
        ph.line.fill.background()
        ph.text_frame.text = f"[รูป] {e}"
        ph.text_frame.paragraphs[0].runs[0].font.size = Pt(theme["sizes"]["small"])
        ph.text_frame.paragraphs[0].runs[0].font.color.rgb = _rgb(theme, "muted")
        return None
    px, py, pw, ph_, crop = images.place((x, y, w, h), images.size(path), mode)
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph_))
    pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = crop
    pic.name = name
    return pic


ON_PHOTO = "FFFFFF"
VEIL = ("0B1220", 55)  # colour, opacity % of the dark layer over a background picture


def backdrop(slide, sid, theme, deck_dir, ref):
    """Full-slide picture (cover/closing/section background) with a dark veil so white text reads."""
    w, h = theme.get("size_in", [13.333, 7.5])
    _picture(slide, f"{sid}.background", (0, 0, 13.333, 7.5), theme, deck_dir, ref, "cover")
    veil = rect(slide, f"{sid}.veil", (0, 0, 13.333, 7.5), theme, VEIL[0])
    _alpha(veil, VEIL[1])


LOGO_POS = {  # where theme.logo goes: (x, y) of the box corner in 16:9 inches, box h
    "bottom-left": (0.6, 6.92, 0.42), "bottom-right": (11.4, 6.92, 0.42), "top-right": (None, 0.25, 0.5),
}


def logo_box(theme, layout, img_wh):
    """Box for the theme logo on a slide, or None. Cover/closing: top-left, bigger. Section: none.
    Others: theme logo_pos (default bottom-left; page number sits bottom-right)."""
    if layout == "section":
        return None
    if theme.get("logo_box") and theme.get("logo_in_master"):
        return tuple(theme["logo_box"])
    iw, ih = img_wh
    if layout in ("cover", "closing"):
        lh = 0.75
        return (0.9, 0.6, min(lh * iw / ih, 3.5), lh)
    x, y, lh = LOGO_POS.get(theme.get("logo_pos", "bottom-left"), LOGO_POS["bottom-left"])
    lw = min(lh * iw / ih, 2.2)
    if x is None:
        x = 12.73 - lw
    if theme.get("logo_pos") == "bottom-right":
        x = 11.9 - lw
    return (x, y, lw, lh)


def logo_path(theme):
    if not theme.get("logo"):
        return None
    p = Path(theme["_dir"]) / theme["logo"]
    return p if p.exists() else None


def logo(slide, sid, theme, layout):
    p = logo_path(theme)
    if not p:
        return
    if theme.get("logo_in_master"):
        return  # the template's master already shows it on every slide
    box = logo_box(theme, layout, images.size(p))
    if box:
        x, y, w, h = scaled(box, theme)
        pic = slide.shapes.add_picture(str(p), Inches(x), Inches(y), Inches(w), Inches(h))
        pic.name = f"{sid}.logo"


def _chart(slide, name, box, theme, spec):
    x, y, w, h = scaled(box, theme)
    kind = spec.get("type", "column")
    data = CategoryChartData()
    data.categories = [str(c) for c in spec["categories"]]
    series = spec["series"]
    for sname, values in series.items():
        data.add_series(str(sname), values)
    gframe = slide.shapes.add_chart(CHART_TYPES[kind], Inches(x), Inches(y), Inches(w), Inches(h), data)
    gframe.name = name
    chart = gframe.chart
    chart.has_title = False
    small = theme["sizes"]["small"]
    chart.font.size = Pt(small)
    chart.font.name = theme["fonts"]["body"]
    chart.font.color.rgb = _rgb(theme, "text")
    palette = theme["chart"]
    plot = chart.plots[0]
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.font.size = Pt(small)
    ints = all(float(v).is_integer() for vals in series.values() for v in vals)
    labels.number_format = ("#,##0" if ints else "#,##0.0#") + (f'"{spec["unit"]}"' if spec.get("unit") else "")
    labels.number_format_is_linked = False
    if kind == "pie":
        for i, point in enumerate(plot.series[0].points):
            point.format.fill.solid()
            point.format.fill.fore_color.rgb = RGBColor.from_string(palette[i % len(palette)])
    else:
        for i, s in enumerate(plot.series):
            col = RGBColor.from_string(palette[i % len(palette)])
            if kind == "line":
                s.format.line.color.rgb = col
                s.format.line.width = Pt(3)
                s.smooth = False
            else:
                s.format.fill.solid()
                s.format.fill.fore_color.rgb = col
        if kind in ("bar", "column"):
            plot.gap_width = 60
        chart.value_axis.has_major_gridlines = False
        chart.value_axis.visible = False if kind != "line" else True
        chart.category_axis.tick_labels.font.size = Pt(small)
    chart.has_legend = kind == "pie" or len(series) > 1
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(small)


def table_layout(theme, box, spec):
    """Cells, column widths, row height and font size for a table (shared by pptx and html)."""
    x, y, w, h = scaled(box, theme)
    header, rows = spec.get("header") or [], spec.get("rows") or []
    ncols = max([len(header)] + [len(r) for r in rows])
    all_rows = ([header] if header else []) + rows
    cells = [[str(r[c]) if c < len(r) else "" for c in range(ncols)] for r in all_rows]
    # column widths follow the longest text in each column (at least 15% each)
    longest = [max(fit.width(row[c]) for row in cells) or 1 for c in range(ncols)]
    share = [max(0.15, n / sum(longest)) for n in longest]
    col_w = [w * s / sum(share) for s in share]
    # rows fill the box (up to 1.1in each); font = largest size where every cell fits its row
    row_h = min(h / max(len(cells), 1), 1.1)
    small, body = theme["sizes"]["small"], theme["sizes"]["body"]
    size = small
    for cand in range(body + 2, small - 1, -1):
        if all(fit.height_pt([cell], cand, col_w[c] - 0.2, fit.TEXT_SPACING) <= row_h * 72 * 0.8
               for row in cells for c, cell in enumerate(row)):
            size = cand
            break
    return cells, col_w, row_h, size, bool(header)


def _table(slide, name, box, theme, spec):
    x, y, w, h = scaled(box, theme)
    cells, col_w, row_h, size, has_head = table_layout(theme, box, spec)
    header = has_head
    all_rows = cells
    nrows, ncols = len(cells), len(col_w)
    gframe = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(row_h * nrows))
    gframe.name = name
    table = gframe.table
    for c, cw in enumerate(col_w):
        table.columns[c].width = Inches(cw)
    for r, row in enumerate(cells):
        table.rows[r].height = Inches(row_h)
        is_head = bool(header) and r == 0
        for c in range(ncols):
            cell = table.cell(r, c)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(theme, "primary" if is_head else ("surface" if r % 2 == 0 else "bg"))
            tf = cell.text_frame
            p = tf.paragraphs[0]
            value = all_rows[r][c] if c < len(all_rows[r]) else ""
            p.alignment = PP_ALIGN.RIGHT if (not is_head and _is_number(value)) else PP_ALIGN.LEFT
            _font(p.add_run(), theme, "body", size, "on_primary" if is_head else "text", is_head)
            p.runs[0].text = str(value)


def _is_number(v):
    try:
        float(str(v).replace(",", "").replace("%", ""))
        return True
    except ValueError:
        return False


# ---------- deck ----------

def _base(theme):
    if theme.get("template"):
        prs = Presentation(str(Path(theme["_dir"]) / theme["template"]))
        # drop the template's own slides, keep masters/layouts/theme
        sldIdLst = prs.slides._sldIdLst
        for sldId in list(sldIdLst):
            prs.part.drop_rel(sldId.rId)
            sldIdLst.remove(sldId)
    else:
        prs = Presentation()
        w, h = theme.get("size_in", [13.333, 7.5])
        prs.slide_width, prs.slide_height = Inches(w), Inches(h)
    return prs


def page_box(theme):
    """Page number bottom-right, lifted above a template footer bar when one sits there."""
    box = (12.1, 6.95, 0.7, 0.4)
    for rb in theme.get("reserved") or []:
        if shp.overlaps(tuple(rb), box):
            return (12.1, max(0.2, rb[1] - 0.45), 0.7, 0.4)
    return box


def _blank_layout(prs, theme=None):
    idx = ((theme or {}).get("template_layouts") or {}).get("content")
    if idx is not None and idx < len(prs.slide_layouts):
        return prs.slide_layouts[idx]
    for layout in prs.slide_layouts:
        if layout.name.lower() in ("blank", "ว่างเปล่า"):
            return layout
    return min(prs.slide_layouts, key=lambda l: len(l.placeholders))


def build(deck: Deck, out=None, autofit=True, web_fonts=False) -> Path:
    """web_fonts=True swaps in theme fonts.web (a Google Font that can draw Thai) for Google Slides,
    which has no Leelawadee UI / Tahoma-style system fonts."""
    AUTOFIT["on"] = autofit
    theme = th.load(deck.theme_name)
    if web_fonts:
        theme["fonts"]["heading"], theme["fonts"]["body"] = th.web_font(theme, "heading"), th.web_font(theme, "body")
    prs = _base(theme)
    blank = _blank_layout(prs, theme)
    slides = deck.slides()
    for i, (sid, data) in enumerate(slides, start=1):
        slide = prs.slides.add_slide(blank)
        for ph in list(slide.placeholders):
            ph._element.getparent().remove(ph._element)
        if not theme.get("template"):
            background(slide, theme, "bg")
        draw(slide, sid, data, theme, deck.path)
        logo(slide, sid, theme, data["layout"])
        if data["layout"] not in ("cover", "section", "closing"):
            text(slide, f"{sid}.page", page_box(theme), theme, str(i), size_role="small",
                 color="muted", align=PP_ALIGN.RIGHT)
        if data.get("notes"):
            slide.notes_slide.notes_text_frame.text = str(data["notes"])
    out = Path(out) if out else deck.path / "build" / f"{deck.name}.pptx"
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out)
    return out
