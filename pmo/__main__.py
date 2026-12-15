"""CLI: python -m pmo <command> ...  Every command prints short output on purpose (token budget)."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import theme as th
from .deck import DECKS, Deck
from .layouts import describe
from .theme import ROOT


def cmd_new(a):
    dest = DECKS / a.deck
    if dest.exists():
        sys.exit(f"already exists: {dest}")
    if a.theme not in th.list_names():
        sys.exit(f"theme not found: {a.theme} (have: {', '.join(th.list_names())})")
    shutil.copytree(ROOT / "templates" / "deck", dest)
    brief = dest / "brief.md"
    brief.write_text(brief.read_text(encoding="utf-8").replace("theme: default", f"theme: {a.theme}"),
                     encoding="utf-8")
    print(f"created {dest.relative_to(ROOT)} (theme: {a.theme})")


def cmd_outline(a):
    deck = Deck(a.deck)
    print(f"{deck.name} · theme {deck.theme_name}")
    for sid, d in deck.slides():
        title = str(d.get("title") or d.get("quote") or d.get("number") or "").replace("\n", " ")
        extra = ""
        if d.get("bullets"):
            extra = f" ({len(d['bullets'])} bullets)"
        src = f" src={','.join(d['src'])}" if d.get("src") else ""
        print(f"{sid} | {d.get('layout')} | {title}{extra}{src}")


def cmd_build(a):
    from .render import build

    deck = Deck(a.deck)
    out = build(deck, a.out)
    print(f"built {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} · {len(deck.slide_files())} slides")


def cmd_check(a):
    from .check import run

    report = run(Deck(a.deck), set(a.slides) or None)
    print("\n".join(report) if report else "OK")
    if any("–" in r and not r.startswith("info") for r in report):
        sys.exit(1)


def cmd_layouts(a):
    print(describe(a.name))


def cmd_themes(a):
    print("\n".join(th.list_names()))


def cmd_import(a):
    from .importer import import_theme

    path = import_theme(a.file, a.name)
    print(f"theme saved: {path.relative_to(ROOT)}")
    print(path.read_text(encoding="utf-8"))


def cmd_preview(a):
    """Render PNGs with LibreOffice so QA can look at one slide instead of reading the whole file."""
    from .render import build

    deck = Deck(a.deck)
    out_dir = deck.path / "build" / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        pptx = build(deck, Path(tmp) / f"{deck.name}.pptx")
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(pptx)],
                       check=True, capture_output=True)
        pdf = Path(tmp) / f"{deck.name}.pdf"
        ids = [f.stem for f in deck.slide_files()]
        wanted = a.slides or ids
        for sid in wanted:
            page = ids.index(sid) + 1
            target = out_dir / sid
            subprocess.run(["pdftoppm", "-png", "-r", "60", "-f", str(page), "-l", str(page), "-singlefile",
                            str(pdf), str(target)], check=True)
            print(target.with_suffix(".png").relative_to(ROOT))


def main(argv=None):
    p = argparse.ArgumentParser(prog="pmo", description="Present Media Optimizer")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new", help="scaffold a deck folder"); s.add_argument("deck"); s.add_argument("--theme", default="default"); s.set_defaults(f=cmd_new)
    s = sub.add_parser("outline", help="one line per slide"); s.add_argument("deck"); s.set_defaults(f=cmd_outline)
    s = sub.add_parser("build", help="render .pptx"); s.add_argument("deck"); s.add_argument("--out"); s.set_defaults(f=cmd_build)
    s = sub.add_parser("check", help="rule-based QA"); s.add_argument("deck"); s.add_argument("slides", nargs="*"); s.set_defaults(f=cmd_check)
    s = sub.add_parser("layouts", help="list layouts and fields"); s.add_argument("name", nargs="?"); s.set_defaults(f=cmd_layouts)
    s = sub.add_parser("themes", help="list themes"); s.set_defaults(f=cmd_themes)
    s = sub.add_parser("import-theme", help="theme from a .pptx"); s.add_argument("file"); s.add_argument("name"); s.set_defaults(f=cmd_import)
    s = sub.add_parser("preview", help="PNG per slide (needs LibreOffice)"); s.add_argument("deck"); s.add_argument("slides", nargs="*"); s.set_defaults(f=cmd_preview)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
