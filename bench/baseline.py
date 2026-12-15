"""What a model writes WITHOUT the framework: one standalone python-pptx script for the whole deck.

The script is generated from the same slides so both approaches produce the same deck. It uses
helper functions and a COLORS dict (a fair, fairly efficient script, not a worst case).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pmo import theme as th  # noqa: E402
from pmo.deck import Deck  # noqa: E402
from pmo.layouts import LAYOUTS, scaled  # noqa: E402

HEADER = '''from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.oxml.ns import qn
from lxml import etree

COLORS = __COLORS__
CHART_COLORS = __CHART__
FONT = __FONT__

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def rgb(h):
    return RGBColor.from_string(h)


def style(run, size, color, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    cs = etree.SubElement(rpr, qn("a:cs"))
    cs.set("typeface", FONT)


def new_slide(bg):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(bg)
    return s


def tb(s, x, y, w, h, text, size, color, bold=False, align="l", anchor="t"):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    for i, line in enumerate(text.split("\\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        r = p.add_run()
        r.text = line
        style(r, size, color, bold)
    return box


def bullets(s, x, y, w, h, items, heading=None, size=22):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    first = True
    if heading:
        r = tf.paragraphs[0].add_run()
        r.text = heading
        style(r, size + 2, COLORS["primary"], True)
        first = False
    for item in items:
        level = 1 if item.startswith("  ") else 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        ppr = p._p.get_or_add_pPr()
        ppr.set("marL", str(int(Pt(size) * 1.1) * (level + 1)))
        ppr.set("indent", str(-int(Pt(size) * 1.1)))
        etree.SubElement(ppr, qn("a:buChar")).set("char", "•" if level == 0 else "–")
        p.space_after = Pt(size * 0.5)
        r = p.add_run()
        r.text = item.strip()
        style(r, size - 4 * level, COLORS["text"] if level == 0 else COLORS["muted"])


def rect(s, x, y, w, h, color):
    shp = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(color)
    shp.line.fill.background()


def title(s, text):
    tb(s, 0.6, 0.4, 12.13, 1.0, text, 34, COLORS["primary"], True, anchor="m")
    rect(s, 0.6, 1.42, 1.2, 0.06, COLORS["accent"])


def chart(s, kind, categories, series, x=0.6, y=1.6, w=12.13, h=4.9):
    data = CategoryChartData()
    data.categories = categories
    for name, values in series.items():
        data.add_series(name, values)
    types = {"bar": XL_CHART_TYPE.BAR_CLUSTERED, "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
             "line": XL_CHART_TYPE.LINE_MARKERS, "pie": XL_CHART_TYPE.PIE}
    c = s.shapes.add_chart(types[kind], Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    c.has_title = False
    c.font.size = Pt(14)
    c.font.name = FONT
    plot = c.plots[0]
    plot.has_data_labels = True
    for i, ser in enumerate(plot.series):
        col = rgb(CHART_COLORS[i % len(CHART_COLORS)])
        if kind == "line":
            ser.format.line.color.rgb = col
            ser.format.line.width = Pt(3)
        else:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
    if kind != "pie":
        c.value_axis.has_major_gridlines = False
    c.has_legend = len(series) > 1 or kind == "pie"
    if c.has_legend:
        c.legend.position = XL_LEGEND_POSITION.BOTTOM
        c.legend.include_in_layout = False


def table(s, header, rows, x=0.6, y=1.6, w=12.13):
    n = len(rows) + 1
    t = s.shapes.add_table(n, len(header), Inches(x), Inches(y), Inches(w), Inches(0.6 * n)).table
    for r, row in enumerate([header] + rows):
        for c, v in enumerate(row):
            cell = t.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(COLORS["primary"] if r == 0 else (COLORS["surface"] if r % 2 == 0 else COLORS["bg"]))
            run = cell.text_frame.paragraphs[0].add_run()
            run.text = str(v)
            style(run, 18, COLORS["on_primary"] if r == 0 else COLORS["text"], r == 0)


def page(s, n):
    tb(s, 12.1, 6.95, 0.7, 0.4, str(n), 14, COLORS["muted"], align="r")

'''


def q(v):
    return json.dumps(v, ensure_ascii=False)


def slide_code(i, d, theme):
    L = d["layout"]
    b = {k: tuple(round(v, 2) for v in scaled(box, theme)) for k, box in LAYOUTS[L]["boxes"].items()}
    xywh = lambda k: ", ".join(str(v) for v in b[k])  # noqa: E731
    out = [f"\n# --- Slide {i}: {L}"]
    bg = '"primary"' if L == "section" else '"bg"'
    out.append(f"s = new_slide(COLORS[{bg}])")
    if L in ("cover", "closing"):
        out.append(f"rect(s, 0.6, {2.3 if L == 'cover' else 2.7}, 0.12, 1.5, COLORS[\"accent\"])")
        out.append(f"tb(s, {xywh('title')}, {q(d.get('title', ''))}, 48, COLORS[\"primary\"], True, anchor=\"m\")")
        if d.get("subtitle"):
            out.append(f"tb(s, {xywh('subtitle')}, {q(d['subtitle'])}, 22, COLORS[\"muted\"])")
    elif L == "section":
        out.append(f"tb(s, {xywh('title')}, {q(d.get('title', ''))}, 48, COLORS[\"on_primary\"], True, anchor=\"b\")")
        if d.get("subtitle"):
            out.append(f"tb(s, {xywh('subtitle')}, {q(d['subtitle'])}, 22, COLORS[\"on_primary\"])")
    elif L == "quote":
        out.append(f"tb(s, {xywh('quote')}, {q('“' + d['quote'] + '”')}, 34, COLORS[\"primary\"], anchor=\"m\")")
        if d.get("by"):
            out.append(f"tb(s, {xywh('by')}, {q('— ' + d['by'])}, 22, COLORS[\"muted\"])")
    else:
        if d.get("title"):
            out.append(f"title(s, {q(d['title'])})")
        if L == "bullets":
            out.append(f"bullets(s, {xywh('bullets')}, {q([str(x) for x in d['bullets']])})")
        elif L == "two-col":
            for side in ("left", "right"):
                col = d[side]
                out.append(f"bullets(s, {xywh(side)}, {q([str(x) for x in col.get('bullets', [])])}, heading={q(col.get('heading'))})")
        elif L == "chart":
            c = d["chart"]
            out.append(f"chart(s, {q(c.get('type', 'column'))}, {q([str(x) for x in c['categories']])}, {q(c['series'])})")
            if d.get("note"):
                out.append(f"tb(s, {xywh('note')}, {q(d['note'])}, 14, COLORS[\"muted\"])")
        elif L == "table":
            t = d["table"]
            out.append(f"table(s, {q(t['header'])}, {q(t['rows'])})")
            if d.get("note"):
                out.append(f"tb(s, {xywh('note')}, {q(d['note'])}, 14, COLORS[\"muted\"])")
        elif L == "big-number":
            out.append(f"tb(s, {xywh('number')}, {q(str(d['number']))}, 96, COLORS[\"accent\"], True, align=\"c\", anchor=\"b\")")
            out.append(f"tb(s, {xywh('label')}, {q(d['label'])}, 22, COLORS[\"text\"], align=\"c\")")
        elif L == "image":
            out.append(f"s.shapes.add_picture({q(d['image'])}, Inches(0.6), Inches(1.6), height=Inches(4.8))")
        out.append(f"page(s, {i})")
    if d.get("notes"):
        out.append(f"s.notes_slide.notes_text_frame.text = {q(d['notes'])}")
    return "\n".join(out)


def emit(deck: Deck) -> str:
    theme = th.load(deck.theme_name)
    head = (HEADER.replace("__COLORS__", q(theme["colors"]))
            .replace("__CHART__", q(theme["chart"]))
            .replace("__FONT__", q(theme["fonts"]["body"])))
    body = [slide_code(i, d, theme) for i, (_, d) in enumerate(deck.slides(), start=1)]
    return head + "\n".join(body) + f'\n\nprs.save({q(deck.name + "-baseline.pptx")})\n'


def slide_block(script: str, i: int) -> str:
    """The code of slide i inside a script (what an agent would replace on a one-slide edit)."""
    start = script.index(f"# --- Slide {i}:")
    nxt = script.find("\n# --- Slide ", start + 1)
    end = nxt if nxt != -1 else script.index("\n\nprs.save(")
    return script[start:end]


if __name__ == "__main__":
    print(emit(Deck(sys.argv[1])))
