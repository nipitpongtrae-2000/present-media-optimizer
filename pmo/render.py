"""Render a deck folder (slides/*.yaml + theme) into a .pptx. No AI needed here."""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from . import theme as th
from .deck import Deck
from .layouts import LAYOUTS, SIZE_ROLE, scaled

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


def bullets(slide, name, box, theme, items, heading=None, size_role="body"):
    shape = _box(slide, name, box, theme)
    tf = shape.text_frame
    size = theme["sizes"][size_role]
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


# ---------- layouts ----------

def draw(slide, sid, data, theme, deck_dir):
    layout = data["layout"]
    boxes = LAYOUTS[layout]["boxes"]
    n = lambda el: f"{sid}.{el}"  # noqa: E731  shape names match edit addresses

    if layout in ("cover", "closing"):
        rect(slide, n("bar"), (0.6, 2.3 if layout == "cover" else 2.7, 0.12, 1.5), theme, "accent")
        text(slide, n("title"), boxes["title"], theme, data.get("title"), size_role="cover",
             color="primary", kind="heading", bold=True, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, n("subtitle"), boxes["subtitle"], theme, data.get("subtitle"), color="muted")
        return
    if layout == "section":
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

    if layout == "bullets":
        bullets(slide, n("bullets"), boxes["bullets"], theme, data.get("bullets"))
    elif layout == "two-col":
        for side in ("left", "right"):
            col = data.get(side) or {}
            if isinstance(col, list):
                col = {"bullets": col}
            bullets(slide, n(side), boxes[side], theme, col.get("bullets"), heading=col.get("heading"))
    elif layout == "image":
        _picture(slide, n("image"), boxes["image"], theme, deck_dir / data["image"])
        text(slide, n("caption"), boxes["caption"], theme, data.get("caption"), size_role="small",
             color="muted", align=PP_ALIGN.CENTER)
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


def _picture(slide, name, box, theme, path):
    from PIL import Image

    x, y, w, h = scaled(box, theme)
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(w / iw, h / ih)
    pw, ph = iw * ratio, ih * ratio
    pic = slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                   Inches(pw), Inches(ph))
    pic.name = name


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


def _table(slide, name, box, theme, spec):
    x, y, w, h = scaled(box, theme)
    header, rows = spec.get("header") or [], spec.get("rows") or []
    ncols = max([len(header)] + [len(r) for r in rows])
    nrows = len(rows) + (1 if header else 0)
    row_h = min(h / max(nrows, 1), 0.6)
    gframe = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(row_h * nrows))
    gframe.name = name
    table = gframe.table
    size = max(theme["sizes"]["small"], min(theme["sizes"]["body"] - 4, 20))
    all_rows = ([header] if header else []) + rows
    for r, row in enumerate(all_rows):
        is_head = bool(header) and r == 0
        for c in range(ncols):
            cell = table.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(theme, "primary" if is_head else ("surface" if r % 2 == 0 else "bg"))
            tf = cell.text_frame
            p = tf.paragraphs[0]
            value = row[c] if c < len(row) else ""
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


def _blank_layout(prs):
    for layout in prs.slide_layouts:
        if layout.name.lower() in ("blank", "ว่างเปล่า"):
            return layout
    return min(prs.slide_layouts, key=lambda l: len(l.placeholders))


def build(deck: Deck, out=None) -> Path:
    theme = th.load(deck.theme_name)
    prs = _base(theme)
    blank = _blank_layout(prs)
    slides = deck.slides()
    for i, (sid, data) in enumerate(slides, start=1):
        slide = prs.slides.add_slide(blank)
        for ph in list(slide.placeholders):
            ph._element.getparent().remove(ph._element)
        if not theme.get("template"):
            background(slide, theme, "bg")
        draw(slide, sid, data, theme, deck.path)
        if data["layout"] not in ("cover", "section", "closing"):
            text(slide, f"{sid}.page", (12.1, 6.95, 0.7, 0.4), theme, str(i), size_role="small",
                 color="muted", align=PP_ALIGN.RIGHT)
        if data.get("notes"):
            slide.notes_slide.notes_text_frame.text = str(data["notes"])
    out = Path(out) if out else deck.path / "build" / f"{deck.name}.pptx"
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out)
    return out
