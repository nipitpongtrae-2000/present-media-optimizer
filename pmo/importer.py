"""Import a theme from an existing .pptx (company template or any deck in the company look).

Takes: colours and fonts (theme XML), slide size, the real master background (a dark template gives
a dark theme), the logo (a small picture on the master), the cover picture (a large picture on the
"Title Slide" layout), and the boxes the master's own art uses (footer bars, logo) so `pmo check`
can warn when slide content would cover them. The file itself becomes the base template, so the
master's art appears on every slide of the .pptx exactly as the company made it.
"""
import json
import re
import shutil
from pathlib import Path

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Emu

from .theme import DEFAULT, THEMES

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def _clr(scheme, tag):
    el = scheme.find(f"a:{tag}", NS)
    if el is None:
        return None
    srgb = el.find("a:srgbClr", NS)
    if srgb is not None:
        return srgb.get("val").upper()
    sysc = el.find("a:sysClr", NS)
    return sysc.get("lastClr", "000000").upper() if sysc is not None else None


def _lum(hexv):
    r, g, b = (int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def import_theme(src: str, name: str) -> Path:
    from lxml import etree

    prs = Presentation(src)
    master = prs.slide_masters[0]
    theme_part = master.part.part_related_by(RT.THEME)
    root = etree.fromstring(theme_part.blob)
    scheme = root.find(".//a:clrScheme", NS)
    fonts = root.find(".//a:fontScheme", NS)

    c = {t: _clr(scheme, t) for t in ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3",
                                       "accent4", "accent5", "accent6")}

    def face(kind):
        el = fonts.find(f"a:{kind}/a:cs", NS)
        cs = el.get("typeface") if el is not None else ""
        latin = fonts.find(f"a:{kind}/a:latin", NS).get("typeface")
        thai = fonts.find(f"a:{kind}/a:font[@script='Thai']", NS)
        # prefer a font that can draw Thai
        for cand in (thai.get("typeface") if thai is not None else "", cs, latin):
            if cand and not cand.startswith("+"):
                return cand
        return DEFAULT["fonts"]["body"]

    primary = c["accent1"] or DEFAULT["colors"]["primary"]
    bg = c["lt1"] or "FFFFFF"
    text = c["dk1"] or "000000"
    theme = {
        "name": name,
        "imported_from": Path(src).name,
        "template": "template.pptx",
        "size_in": [round(Emu(prs.slide_width).inches, 3), round(Emu(prs.slide_height).inches, 3)],
        "colors": {
            "bg": bg,
            "surface": c["lt2"] or DEFAULT["colors"]["surface"],
            "text": text,
            "muted": c["dk2"] or DEFAULT["colors"]["muted"],
            "primary": primary,
            "on_primary": "FFFFFF" if _lum(primary) < 0.6 else "000000",
            "accent": c["accent2"] or DEFAULT["colors"]["accent"],
        },
        "chart": [v for k, v in c.items() if k.startswith("accent") and v] or DEFAULT["chart"],
        "fonts": {"heading": face("majorFont"), "body": face("minorFont"), "web": DEFAULT["fonts"].get("web", "Noto Sans Thai")},
        "sizes": DEFAULT["sizes"],
    }
    out = THEMES / re.sub(r"[^a-z0-9_-]+", "-", name.lower())
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, out / "template.pptx")
    found = _look(prs, master, out)
    _apply_background(theme, found)
    if found.get("logo"):
        theme["logo"] = found["logo"]
        theme["logo_box"] = found["logo_box"]
        theme["logo_in_master"] = True       # the .pptx shows it from the master; HTML draws it
    if found.get("cover_background"):
        theme["cover_background"] = found["cover_background"]
    if found.get("reserved"):
        theme["reserved"] = found["reserved"]
    theme["template_layouts"] = found["layouts"]
    (out / "theme.json").write_text(json.dumps(theme, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = [f"colours: primary #{theme['colors']['primary']} accent #{theme['colors']['accent']} "
               f"background #{theme['colors']['bg']}",
               f"fonts: {theme['fonts']['heading']} / {theme['fonts']['body']}",
               "logo: " + (f"found on the master -> {found['logo']}" if found.get("logo") else "none found (add with pmo logo)"),
               "cover picture: " + (found["cover_background"] if found.get("cover_background") else "none"),
               f"master art kept clear: {len(found.get('reserved') or [])} area(s)"]
    (out / "IMPORT.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return out / "theme.json"


def _box16(shape, W, H):
    """Shape box in the 13.333 x 7.5 frame the layouts use."""
    return [round(Emu(shape.left).inches * 13.333 / W, 3), round(Emu(shape.top).inches * 7.5 / H, 3),
            round(Emu(shape.width).inches * 13.333 / W, 3), round(Emu(shape.height).inches * 7.5 / H, 3)]


def _shows_master(layout):
    return layout._element.get("showMasterSp", "1") not in ("0", "false")


def _find_layout(prs, *names):
    for want in names:
        for i, l in enumerate(prs.slide_layouts):
            if l.name.lower() == want:
                return i, l
    return None, None


def _save_pic(pic, out, stem):
    img = pic.image
    path = out / f"{stem}.{img.ext}"
    path.write_bytes(img.blob)
    return path.name


def _look(prs, master, out):
    from pptx.enum.shapes import MSO_SHAPE_TYPE as T

    W, H = Emu(prs.slide_width).inches, Emu(prs.slide_height).inches
    area = W * H
    found = {"layouts": {}}
    bi, blank = _find_layout(prs, "blank", "ว่างเปล่า", "title only", "ชื่อเรื่องเท่านั้น")
    ci, cover = _find_layout(prs, "title slide", "สไลด์ชื่อเรื่อง")
    si, _ = _find_layout(prs, "section header", "ส่วนหัวของส่วน")
    found["layouts"] = {k: v for k, v in (("content", bi), ("cover", ci), ("section", si)) if v is not None}
    # master art: logo = small picture near an edge; reserved = any non-placeholder art that isn't full-bleed
    reserved, logos = [], []
    for sh in master.shapes:
        if sh.is_placeholder or sh.width is None:
            continue
        a = Emu(sh.width).inches * Emu(sh.height).inches
        if a > area * 0.6:
            continue
        reserved.append(_box16(sh, W, H))
        if sh.shape_type == T.PICTURE and a < area * 0.08:
            logos.append((a, sh))
    if logos and (blank is None or _shows_master(blank)):
        pic = max(logos, key=lambda t: t[0])[1]
        found["logo"] = _save_pic(pic, out, "logo")
        found["logo_box"] = _box16(pic, W, H)
    found["reserved"] = reserved
    if cover is not None:
        pics = [sh for sh in cover.shapes if sh.shape_type == T.PICTURE and not sh.is_placeholder]
        big = [p for p in pics if Emu(p.width).inches * Emu(p.height).inches > area * 0.35]
        if big:
            found["cover_background"] = _save_pic(max(big, key=lambda p: p.width * p.height), out, "cover")
    # real background of the master
    try:
        fill = master.background.fill
        if fill.type == 1:  # solid
            found["bg"] = str(fill.fore_color.rgb)
    except Exception:
        pass
    return found


def _apply_background(theme, found):
    """A dark master background flips text colours, so slides stay readable on the template."""
    bg = found.get("bg")
    if not bg:
        return
    c = theme["colors"]
    c["bg"] = bg
    if _lum(bg) < 0.35:
        c["text"], c["muted"] = "FFFFFF", "CBD5E1"
        r, g, b = (int(bg[i:i + 2], 16) for i in (0, 2, 4))
        c["surface"] = "".join(f"{min(255, v + 28):02X}" for v in (r, g, b))
