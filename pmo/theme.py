"""Theme loading. A theme is one small JSON file; slides refer to colours by role name."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "themes"

DEFAULT = json.loads((THEMES / "default" / "theme.json").read_text(encoding="utf-8"))


def load(name: str) -> dict:
    path = THEMES / name / "theme.json"
    if not path.exists():
        raise SystemExit(f"theme not found: {name} (have: {', '.join(list_names())})")
    data = json.loads(path.read_text(encoding="utf-8"))
    # fill anything missing from the default theme, so a partial theme still works
    merged = json.loads(json.dumps(DEFAULT))
    for key, val in data.items():
        if isinstance(val, dict) and isinstance(merged.get(key), dict):
            merged[key].update(val)
        else:
            merged[key] = val
    merged["_dir"] = str(path.parent)
    return merged


# Thai-capable fonts that Google Slides and Google Fonts both have
GOOGLE_THAI = {"Noto Sans Thai", "Noto Serif Thai", "Noto Sans Thai Looped", "Sarabun", "Prompt", "Kanit", "Mitr",
               "Bai Jamjuree", "IBM Plex Sans Thai", "IBM Plex Sans Thai Looped", "Chakra Petch", "Niramit", "K2D",
               "Krub", "Mali", "Pridi", "Taviraj", "Trirong", "Athiti", "Chonburi", "Itim", "Pattaya", "Sriracha",
               "Thasadith", "Charm", "Charmonman", "Srisakdi", "Fahkwang", "KoHo", "Kodchasan", "Anuphan"}


def web_font(theme: dict, kind: str) -> str:
    """The font to use where only Google Fonts exist (Google Slides, HTML): the theme's own font if
    Google has it, else fonts.web (default Noto Sans Thai)."""
    face = theme["fonts"].get(kind, "")
    return face if face in GOOGLE_THAI else (theme["fonts"].get("web") or "Noto Sans Thai")


def list_names() -> list:
    return sorted(p.parent.name for p in THEMES.glob("*/theme.json"))


def color(theme: dict, role_or_hex: str) -> str:
    """Accept a role name (primary, accent ...) or a raw hex like 'FF0000' / '#FF0000'."""
    value = theme["colors"].get(role_or_hex, role_or_hex)
    return value.lstrip("#").upper()
