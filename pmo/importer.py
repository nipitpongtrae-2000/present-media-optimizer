"""Import a theme from an existing .pptx: colours, fonts, slide size, and the file as a base template."""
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
    (out / "theme.json").write_text(json.dumps(theme, ensure_ascii=False, indent=2), encoding="utf-8")
    return out / "theme.json"
