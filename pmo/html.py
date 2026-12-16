"""Render a deck to ONE self-contained HTML file from the same slides/*.yaml + theme as the .pptx.

Used two ways:
  - preview while editing (publish it as an Artifact; people comment on a slide, Claude edits the YAML)
  - export as HTML (the file opens in any browser, arrow keys / Present button for full screen)
Geometry, font sizes, cards and table sizing come from the same code as render.py, so the HTML
and the .pptx show the same thing. Every element carries data-addr="S03.title" etc. = its edit address.
"""
import base64
import html as _h
import math
from pathlib import Path

from . import fit
from . import theme as th
from .deck import Deck
from .layouts import LAYOUTS, card_boxes, scaled
from . import images
from . import shapes as shp
from .layouts import image_text_boxes
from .render import (cover_background, page_box, _split, card_size, hero_shapes, list_size, table_layout, _is_number,
                     ON_PHOTO, VEIL, logo_box, logo_path)

E = _h.escape


class Canvas:
    def __init__(self, theme):
        self.t = theme
        self.W, self.H = theme.get("size_in", [13.333, 7.5])
        self.parts = []

    def c(self, role):
        return "#" + th.color(self.t, role)

    def pos(self, box, raw=False):
        x, y, w, h = box if raw else scaled(box, self.t)
        return (f"left:{x / self.W * 100:.3f}%;top:{y / self.H * 100:.3f}%;"
                f"width:{w / self.W * 100:.3f}%;height:{h / self.H * 100:.3f}%")

    def fs(self, pt):
        # slide height = H inches = H*72 pt; cqh = 1% of the slide's height
        return f"font-size:{pt / (self.H * 72) * 100:.3f}cqh"

    def add(self, s):
        self.parts.append(s)

    def rect(self, box, role, extra=""):
        self.add(f'<i class="r" style="{self.pos(box)};background:{self.c(role)};{extra}"></i>')

    def picture(self, addr, box, deck_dir, ref, mode="contain"):
        try:
            p = images.prepare(deck_dir, ref)
        except images.ImageError as e:
            self.rect(box, "surface")
            self.text(addr, box, f"[รูป] {e}", self.t["sizes"]["small"], "muted", align="center", anchor="middle")
            return
        self.add(self.img(box, images.data_uri(p), mode, addr))

    def img(self, box, uri, mode="contain", addr=None, alt=""):
        # the box is a div: percentage heights on an <img> itself follow its own aspect ratio in some browsers
        da = f' data-addr="{addr}"' if addr else ""
        return (f'<div class="r"{da} style="{self.pos(box)}"><img src="{uri}" alt="{alt}" '
                f'style="width:100%;height:100%;object-fit:{mode};display:block"></div>')

    def text(self, addr, box, value, size, role="text", bold=False, kind="body", align="left", anchor="top"):
        if value in (None, ""):
            return
        lines = "<br>".join(E(l) for l in str(value).split("\n"))
        jc = {"top": "flex-start", "middle": "center", "bottom": "flex-end"}[anchor]
        fam = "var(--fh)" if kind == "heading" else "var(--fb)"
        self.add(f'<div class="t" data-addr="{addr}" style="{self.pos(box)};{self.fs(size)};color:{self.c(role)};'
                 f'font-weight:{700 if bold else 400};font-family:{fam};text-align:{align};justify-content:{jc}">'
                 f'<span>{lines}</span></div>')


def _prims(cv, prims):
    for p in prims:
        kind = p["kind"]
        if kind in ("rect", "oval"):
            extra = "border-radius:50%;" if kind == "oval" else (
                f"border-radius:{p['round'] * 2 * min(p['box'][2], p['box'][3]) / cv.H * 100 / 2:.2f}cqh;" if p.get("round") else "")
            if p.get("alpha"):
                extra += f"opacity:{p['alpha'] / 100}"
            cv.rect(p["box"], p["fill"], extra)
        elif kind == "bullets":
            _bullets(cv, p["name"], p["box"], p["items"], size=p["size"], item_addr=p["name"])
        elif kind == "icon":
            from . import icons as ic
            cv.add(cv.img(p["box"], ic.data_uri(p["icon"], th.color(cv.t, p.get("color", "primary"))), alt=""))
        elif kind == "text":
            jc = {"top": "flex-start", "middle": "center", "bottom": "flex-end"}[p.get("anchor", "top")]
            ps = []
            for i, (t, size, color, bold, fkind) in enumerate(p["paras"]):
                fam = "var(--fh)" if fkind == "heading" else "var(--fb)"
                mt = f"margin-top:{p['paras'][0][1] * 0.3 / (cv.H * 72) * 100:.3f}cqh;" if i else ""
                ps.append(f'<p style="{cv.fs(size)};color:{cv.c(color)};font-weight:{700 if bold else 400};'
                          f'font-family:{fam};line-height:1.15;{mt}">{E(str(t))}</p>')
            cv.add(f'<div class="t" data-addr="{p["name"]}" style="{cv.pos(p["box"])};text-align:{p.get("align", "left")};'
                   f'justify-content:{jc}">{"".join(ps)}</div>')


def _bullets(cv, addr, box, items, heading=None, size=None, item_addr=None):
    t = cv.t
    size = size or list_size(t, box, items, heading)
    _, _, w, h = scaled(box, t)
    middle = fit.height_pt(([str(heading)] if heading else []) + [str(i) for i in items or []], size, w) < h * 72 * 0.55
    out = []
    if heading:
        out.append(f'<p class="h" style="{cv.fs(size + 2)};color:{cv.c("primary")};margin-bottom:{size * 0.6 / (cv.H * 72) * 100:.3f}cqh">{E(str(heading))}</p>')
    out.append("<ul>")
    for i, it in enumerate(items or [], start=1):
        it = str(it)
        lvl = 1 if it.startswith("  ") else 0
        sub = f' data-addr="{item_addr}[{i}]"' if item_addr else ""
        out.append(f'<li class="l{lvl}"{sub} style="{cv.fs(size - 4 * lvl)};color:{cv.c("text" if lvl == 0 else "muted")};'
                   f'margin-bottom:{size * 0.5 / (cv.H * 72) * 100:.3f}cqh">{E(it.strip())}</li>')
    out.append("</ul>")
    cv.add(f'<div class="t" data-addr="{addr}" style="{cv.pos(box)};justify-content:{"center" if middle else "flex-start"}">'
           f'<div>{"".join(out)}</div></div>')


def _cards(cv, sid, items, data=None):
    from . import icons as ic
    from .render import card_icon_prims
    t = cv.t
    names = ic.for_items(data or {}, items)
    size, need_in = card_size(t, items)
    boxes = card_boxes(len(items), text_h=(need_in + 0.15) / (cv.H / 7.5))
    for i, (it, (cbox, nbox, tbox)) in enumerate(zip(items, boxes), start=1):
        cv.rect(cbox, "surface", "border-radius:1.2cqh;box-shadow:0 .4cqh 1.2cqh rgba(0,0,0,.12)")
        if names:
            _prims(cv, card_icon_prims(sid, i, cbox, nbox, names[i - 1]))
        else:
            cv.rect((cbox[0] + 0.3, cbox[1] + 0.2, 0.9, 0.08), "accent")
            cv.text(f"{sid}.card{i}.no", nbox, f"{i:02d}", t["sizes"]["title"], "primary", True, "heading")
        head, detail = _split(it)
        body = f'<p style="{cv.fs(size)};font-weight:{700 if detail else 400};color:{cv.c("text")};line-height:1.1">{E(head)}</p>'
        if detail:
            body += (f'<p style="{cv.fs(size - 4)};color:{cv.c("muted")};line-height:1.1;'
                     f'margin-top:{size * 0.4 / (cv.H * 72) * 100:.3f}cqh">{E(detail)}</p>')
        cv.add(f'<div class="t" data-addr="{sid}.bullets[{i}]" style="{cv.pos(tbox)}"><div>{body}</div></div>')


def _chart_svg(cv, addr, box, spec):
    t = cv.t
    x, y, w, h = scaled(box, t)
    VW, VH = w * 100, h * 100  # viewBox in 1/100 inch
    kind = spec.get("type", "column")
    cats = [str(c) for c in spec.get("categories") or []]
    series = {str(k): v for k, v in (spec.get("series") or {}).items()}
    pal = ["#" + c for c in t["chart"]]
    unit = spec.get("unit") or ""
    small = t["sizes"]["small"] / 72 * 100  # font size in viewBox units
    ink, muted = cv.c("text"), cv.c("muted")
    g = []

    def lab(v):
        v = float(v)
        return (f"{v:,.0f}" if v.is_integer() else f"{v:,.1f}") + unit

    legend_h = small * 2 if (len(series) > 1 or kind == "pie") else 0
    if kind == "pie":
        vals = list(series.values())[0]
        tot = sum(float(v) for v in vals) or 1
        r = min(VW, VH - legend_h) / 2 * 0.85
        cx, cy, a = VW / 2, (VH - legend_h) / 2, -math.pi / 2
        for i, v in enumerate(vals):
            da = float(v) / tot * 2 * math.pi
            x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
            x2, y2 = cx + r * math.cos(a + da), cy + r * math.sin(a + da)
            g.append(f'<path d="M{cx},{cy} L{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 {1 if da > math.pi else 0} 1 {x2:.1f},{y2:.1f} Z" fill="{pal[i % len(pal)]}"/>')
            m = a + da / 2
            g.append(f'<text x="{cx + r * 0.62 * math.cos(m):.1f}" y="{cy + r * 0.62 * math.sin(m):.1f}" fill="#fff" '
                     f'font-size="{small:.1f}" text-anchor="middle" dominant-baseline="middle">{E(lab(v))}</text>')
            a += da
        names = cats
    else:
        allv = [float(v) for vs in series.values() for v in vs] or [0]
        top = max(allv) * 1.15 or 1
        left, bottom = small * 0.5, small * 2.2 + legend_h
        pw, ph = VW - left * 2, VH - bottom - small * 1.5
        n, k = len(cats), len(series)
        if kind == "bar":  # horizontal
            band = ph / max(n, 1)
            labw = max((fit.width(c) for c in cats), default=1) * small * 0.55 + small
            pw2 = VW - labw - small * 4
            for ci, c in enumerate(cats):
                g.append(f'<text x="{labw - small * 0.4:.1f}" y="{small * 1.5 + band * (ci + .5):.1f}" fill="{ink}" font-size="{small:.1f}" text-anchor="end" dominant-baseline="middle">{E(c)}</text>')
                for si, (sn, vs) in enumerate(series.items()):
                    bh = band * 0.7 / k
                    by = small * 1.5 + band * ci + band * 0.15 + si * bh
                    bw = float(vs[ci]) / top * pw2
                    g.append(f'<rect x="{labw:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{pal[si % len(pal)]}"/>')
                    g.append(f'<text x="{labw + bw + small * .3:.1f}" y="{by + bh / 2:.1f}" fill="{ink}" font-size="{small:.1f}" dominant-baseline="middle">{E(lab(vs[ci]))}</text>')
        else:
            band = pw / max(n, 1)
            base = small * 1.5 + ph
            g.append(f'<line x1="{left}" x2="{left + pw}" y1="{base:.1f}" y2="{base:.1f}" stroke="{muted}" stroke-width="1"/>')
            for ci, c in enumerate(cats):
                g.append(f'<text x="{left + band * (ci + .5):.1f}" y="{base + small * 1.3:.1f}" fill="{ink}" font-size="{small:.1f}" text-anchor="middle">{E(c)}</text>')
            for si, (sn, vs) in enumerate(series.items()):
                col = pal[si % len(pal)]
                if kind == "line":
                    pts = [(left + band * (ci + .5), base - float(v) / top * ph) for ci, v in enumerate(vs)]
                    g.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{col}" stroke-width="{small * .25:.1f}"/>')
                    for (a, b), v in zip(pts, vs):
                        g.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{small * .3:.1f}" fill="{col}"/>')
                        g.append(f'<text x="{a:.1f}" y="{b - small * .7:.1f}" fill="{ink}" font-size="{small:.1f}" text-anchor="middle">{E(lab(v))}</text>')
                else:
                    bw = band * 0.7 / k
                    for ci, v in enumerate(vs):
                        bx = left + band * ci + band * 0.15 + si * bw
                        bh = float(v) / top * ph
                        g.append(f'<rect x="{bx:.1f}" y="{base - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
                        g.append(f'<text x="{bx + bw / 2:.1f}" y="{base - bh - small * .4:.1f}" fill="{ink}" font-size="{small:.1f}" text-anchor="middle">{E(lab(v))}</text>')
        names = list(series)
    if legend_h:
        lx = VW / 2 - sum(fit.width(nm) * small * 0.55 + small * 2 for nm in names) / 2
        for i, nm in enumerate(names):
            g.append(f'<rect x="{lx:.1f}" y="{VH - small * 1.3:.1f}" width="{small * .8:.1f}" height="{small * .8:.1f}" fill="{pal[i % len(pal)]}"/>')
            g.append(f'<text x="{lx + small:.1f}" y="{VH - small * .55:.1f}" fill="{ink}" font-size="{small:.1f}">{E(nm)}</text>')
            lx += fit.width(nm) * small * 0.55 + small * 2
    cv.add(f'<svg class="t" data-addr="{addr}" style="{cv.pos(box)}" viewBox="0 0 {VW:.0f} {VH:.0f}" '
           f'font-family="var(--fb)">{"".join(g)}</svg>')


def _table(cv, addr, box, spec):
    cells, col_w, row_h, size, head = table_layout(cv.t, box, spec)
    x, y, w, h = scaled(box, cv.t)
    rows = []
    for r, row in enumerate(cells):
        is_head = head and r == 0
        bg = cv.c("primary" if is_head else ("surface" if r % 2 == 0 else "bg"))
        tds = "".join(f'<td style="width:{cw / w * 100:.2f}%;text-align:{"right" if (not is_head and _is_number(v)) else "left"}">{E(v)}</td>'
                      for v, cw in zip(row, col_w))
        rows.append(f'<tr style="height:{row_h / cv.H * 100:.3f}cqh;background:{bg};color:{cv.c("on_primary" if is_head else "text")};'
                    f'font-weight:{700 if is_head else 400}">{tds}</tr>')
    box2 = (x, y, w, row_h * len(cells))
    cv.add(f'<table class="tb" data-addr="{addr}" style="{cv.pos(box2, raw=True)};{cv.fs(size)}">{"".join(rows)}</table>')


def slide_html(sid, data, theme, deck_dir, number):
    cv = Canvas(theme)
    t, S = theme, theme["sizes"]
    layout = data["layout"]
    boxes = LAYOUTS[layout]["boxes"]
    bg = "bg"
    n = lambda el: f"{sid}.{el}"  # noqa: E731
    bgref = cover_background(t, data)
    photo = bool(bgref)
    if photo:
        full = (0, 0, 13.333, 7.5)
        cv.picture(n("background"), full, deck_dir, bgref, "cover")
        cv.rect(full, VEIL[0], f"opacity:{VEIL[1] / 100}")
    if layout in ("cover", "closing"):
        if not photo:
            for kind, box, fill, alpha in hero_shapes(t):
                extra = ("border-radius:50%;" if kind == "oval" else "") + (f"opacity:{alpha / 100}" if alpha else "")
                cv.rect(box, fill, extra)
        cv.rect((0.6, 2.3 if layout == "cover" else 2.7, 0.12, 1.5), "accent")
        cv.text(n("title"), boxes["title"], data.get("title"), S["cover"], ON_PHOTO if photo else "primary", True, "heading", anchor="middle")
        cv.text(n("subtitle"), boxes["subtitle"], data.get("subtitle"), S["body"], ON_PHOTO if photo else "muted")
    elif layout == "section":
        bg = "primary"
        cv.text(n("title"), boxes["title"], data.get("title"), S["cover"], "on_primary", True, "heading", anchor="bottom")
        cv.text(n("subtitle"), boxes["subtitle"], data.get("subtitle"), S["body"], "on_primary")
    elif layout == "quote":
        cv.text(n("quote"), boxes["quote"], f"“{data.get('quote', '')}”", S["title"], "primary", kind="heading", anchor="middle")
        if data.get("by"):
            cv.text(n("by"), boxes["by"], f"— {data['by']}", S["body"], "muted")
    else:
        cv.text(n("title"), boxes["title"], data.get("title"), S["title"], "primary", True, "heading", anchor="middle")
        cv.rect((0.6, 1.42, 1.2, 0.06), "accent")
        prims, _, _ = shp.build(sid, t, data)
        if prims is not None:
            _prims(cv, prims)
        elif layout == "bullets" and shp.style_of(data) == "cards":
            _cards(cv, sid, data["bullets"], data)
        elif layout in ("bullets", "timeline", "process", "stats", "agenda"):
            _bullets(cv, n("bullets"), boxes["bullets"], data.get("bullets"), item_addr=n("bullets"))
        elif layout == "two-col":
            cols = {}
            for side in ("left", "right"):
                col = data.get(side) or {}
                cols[side] = {"bullets": col} if isinstance(col, list) else col
            size = min(list_size(t, boxes[s], c.get("bullets"), c.get("heading")) for s, c in cols.items())
            for side, col in cols.items():
                _bullets(cv, n(side), boxes[side], col.get("bullets"), col.get("heading"), size, item_addr=n(f"{side}.bullets"))
        elif layout == "image":
            cv.picture(n("image"), boxes["image"], deck_dir, data["image"], data.get("fit", "contain"))
            cv.text(n("caption"), boxes["caption"], data.get("caption"), S["small"], "muted", align="center")
        elif layout == "image-text":
            b = image_text_boxes(data)
            cv.picture(n("image"), b["image"], deck_dir, data["image"], data.get("fit", "cover"))
            cv.text(n("caption"), b["caption"], data.get("caption"), S["small"], "muted", align="center")
            if data.get("bullets"):
                _bullets(cv, n("bullets"), b["bullets"], data["bullets"], item_addr=n("bullets"))
            elif data.get("text"):
                cv.text(n("text"), b["bullets"], data["text"], list_size(t, b["bullets"], [data["text"]]), anchor="middle")
        elif layout == "chart":
            _chart_svg(cv, n("chart"), boxes["chart"], data["chart"])
            cv.text(n("note"), boxes["note"], data.get("note"), S["small"], "muted")
        elif layout == "table":
            _table(cv, n("table"), boxes["table"], data["table"])
            cv.text(n("note"), boxes["note"], data.get("note"), S["small"], "muted")
        elif layout == "big-number":
            cv.text(n("number"), boxes["number"], data.get("number"), S["big_number"], "accent", True, "heading", "center", "bottom")
            cv.text(n("label"), boxes["label"], data.get("label"), S["body"], "text", align="center")
    lp = logo_path(t)
    if lp:
        lb = logo_box(t, layout, images.size(lp))
        if lb:
            cv.add(cv.img(lb, images.data_uri(lp), alt="logo"))
    if layout not in ("cover", "section", "closing"):
        cv.text(f"{sid}.page", page_box(t), str(number), S["small"], "muted", align="right")
    notes = f'<p class="notes">โน้ตผู้พูด: {E(str(data["notes"]))}</p>' if data.get("notes") else ""
    w, h = theme.get("size_in", [13.333, 7.5])
    return (f'<section id="{sid}" class="wrap"><div class="lbl">{sid} · {E(layout)}</div>'
            f'<div class="slide" style="aspect-ratio:{w}/{h};background:{cv.c(bg)}">{"".join(cv.parts)}</div>{notes}</section>')


CSS = """
:root{color-scheme:light dark;--page:light-dark(#e2e8f0,#0f172a);--ink:light-dark(#334155,#cbd5e1)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 var(--fb);overflow-x:clip}
header{position:sticky;top:0;z-index:5;display:flex;gap:12px;align-items:center;justify-content:space-between;
 padding:10px 16px;background:var(--page);border-bottom:1px solid light-dark(#cbd5e1,#1e293b)}
header b{font-size:16px}header button{font:inherit;min-height:40px;padding:0 16px;border-radius:8px;border:0;
 background:var(--pri);color:#fff;cursor:pointer}
main{max-width:1100px;margin:0 auto;padding:16px 16px 48px;display:grid;gap:28px}
.lbl{font-size:13px;margin:0 0 6px;opacity:.75}
.slide{position:relative;width:100%;container-type:size;overflow:hidden;border-radius:6px;box-shadow:0 2px 14px rgba(0,0,0,.18)}
.r{position:absolute;display:block}
.t{position:absolute;display:flex;flex-direction:column;margin:0;padding:.667cqh;line-height:1.2;overflow:visible}
.t ul{margin:0;padding:0;list-style:none}.t li{position:relative;padding-left:1.15em;line-height:1.2}
.t li::before{content:"•";position:absolute;left:0}.t li.l1{margin-left:1.15em}.t li.l1::before{content:"–"}
.t p{margin:0}.t .h{font-weight:700;font-family:var(--fh)}
.tb{position:absolute;border-collapse:collapse;font-family:var(--fb);table-layout:fixed}
.tb td{padding:0 .6em;vertical-align:middle;line-height:1.15}
.notes{font-size:14px;margin:8px 2px 0;opacity:.85}
body.present{background:#000}body.present header,body.present .lbl,body.present .notes{display:none}
body.present main{max-width:none;padding:0;gap:0}
body.present .wrap{height:100vh;display:none;align-items:center;justify-content:center}
body.present .wrap.on{display:flex}body.present .slide{width:min(100vw,calc(100vh*var(--ar)));border-radius:0}
"""

JS = """{
const b=document.body,ws=[...document.querySelectorAll('.wrap')];let i=0;
const show=k=>{i=Math.max(0,Math.min(ws.length-1,k));ws.forEach((w,j)=>w.classList.toggle('on',j===i))};
document.getElementById('pres').addEventListener('click',()=>{b.classList.add('present');show(0);
 try{document.documentElement.requestFullscreen()}catch(e){}});
document.addEventListener('keydown',e=>{if(!b.classList.contains('present'))return;
 if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();show(i+1)}
 else if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(i-1)}
 else if(e.key==='Escape'){b.classList.remove('present')}});
b.addEventListener('click',e=>{if(b.classList.contains('present')&&!e.target.closest('header'))show(i+1)});
document.addEventListener('fullscreenchange',()=>{if(!document.fullscreenElement)b.classList.remove('present')});
}"""


def build_html(deck: Deck, out=None) -> Path:
    theme = th.load(deck.theme_name)
    slides = deck.slides()
    title = next((d.get("title") for _, d in slides if d.get("layout") == "cover"), deck.name)
    fh, fb = theme["fonts"]["heading"], theme["fonts"]["body"]
    wh, wb = th.web_font(theme, "heading"), th.web_font(theme, "body")
    fams = "&".join(f"family={f.replace(' ', '+')}:wght@400;700" for f in dict.fromkeys([wh, wb]))
    w, h = theme.get("size_in", [13.333, 7.5])
    body = "".join(slide_html(sid, d, theme, deck.path, i) for i, (sid, d) in enumerate(slides, start=1))
    doc = f"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(str(title))}</title>
<meta name="claude:search" content="Slide deck preview with {len(slides)} slides in Thai, shown as 16:9 slides stacked down the page with a Present button for full-screen slideshow. Generated from the deck's YAML source for review before export to PowerPoint, Google Slides or HTML.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{fams}&display=swap" rel="stylesheet">
<style>:root{{--fh:"{fh}","{wh}",sans-serif;--fb:"{fb}","{wb}",sans-serif;--pri:#{th.color(theme, 'primary')};--ar:{w / h:.4f}}}{CSS}</style>
</head><body>
<header><b>{E(str(title))}</b><span>{len(slides)} สไลด์ · <button id="pres" type="button">นำเสนอ</button></span></header>
<main>{body}</main>
<script>{JS}</script>
</body></html>"""
    out = Path(out) if out else deck.path / "build" / f"{deck.name}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
