"""Theme loading. A theme is one small JSON file; slides refer to colours by role name."""
import json
import os
import shutil
from pathlib import Path

PKG = Path(__file__).resolve().parent


def _workspace() -> Path:
    """The user's working folder, where decks/ and imported themes/ live.
    $PMO_HOME if set, else the current folder. Only when the current folder is inside a decks/ tree
    (e.g. decks/acme-q3/refs) do we step up to the folder that holds that decks/. We never search
    other parent folders, so with one folder per company (Clients/ABC, Clients/XYZ) nothing leaks across."""
    env = os.environ.get("PMO_HOME")
    if env:
        return Path(env).expanduser().resolve()
    cwd = Path.cwd().resolve()
    parts = cwd.parts
    if "decks" in parts:
        i = len(parts) - 1 - parts[::-1].index("decks")
        return Path(*parts[:i])
    return cwd


ROOT = _workspace()
THEMES = ROOT / "themes"            # user themes (imported or edited): <workspace>/themes/<name>/
BUILTIN = PKG / "themes"            # themes shipped with the package

DEFAULT = json.loads((BUILTIN / "default" / "theme.json").read_text(encoding="utf-8"))


def find(name: str) -> Path:
    """theme.json path: the user's copy wins over the built-in one."""
    user = THEMES / name / "theme.json"
    return user if user.exists() else BUILTIN / name / "theme.json"


def writable(name: str) -> Path:
    """theme.json path that may be edited. A built-in theme is first copied into <workspace>/themes/."""
    user = THEMES / name / "theme.json"
    if not user.exists():
        src = BUILTIN / name
        if not src.is_dir():
            raise SystemExit(f"theme not found: {name} (have: {', '.join(list_names())})")
        shutil.copytree(src, THEMES / name)
    return user


def load(name: str) -> dict:
    path = find(name)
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
    return sorted({p.parent.name for base in (THEMES, BUILTIN) for p in base.glob("*/theme.json")})


def color(theme: dict, role_or_hex: str) -> str:
    """Accept a role name (primary, accent ...) or a raw hex like 'FF0000' / '#FF0000'."""
    value = theme["colors"].get(role_or_hex, role_or_hex)
    return value.lstrip("#").upper()
