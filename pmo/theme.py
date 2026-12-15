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


def list_names() -> list:
    return sorted(p.parent.name for p in THEMES.glob("*/theme.json"))


def color(theme: dict, role_or_hex: str) -> str:
    """Accept a role name (primary, accent ...) or a raw hex like 'FF0000' / '#FF0000'."""
    value = theme["colors"].get(role_or_hex, role_or_hex)
    return value.lstrip("#").upper()
