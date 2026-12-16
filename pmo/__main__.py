"""CLI: pmo (or python -m pmo) <command> ...  Every command prints short output on purpose (token budget)."""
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


def rel(p):
    p = Path(p).resolve()
    return p.relative_to(ROOT) if p.is_relative_to(ROOT) else p


def cmd_new(a):
    dest = DECKS / a.deck
    if dest.exists():
        sys.exit(f"already exists: {dest}")
    if a.theme not in th.list_names():
        sys.exit(f"theme not found: {a.theme} (have: {', '.join(th.list_names())})")
    shutil.copytree(th.PKG / "templates" / "deck", dest)
    brief = dest / "brief.md"
    brief.write_text(brief.read_text(encoding="utf-8").replace("theme: default", f"theme: {a.theme}"),
                     encoding="utf-8")
    print(f"created {rel(dest)} (theme: {a.theme})")


def cmd_outline(a):
    deck = Deck(a.deck)
    print(f"{deck.name} · theme {deck.theme_name}")
    for sid, d in deck.slides():
        title = str(d.get("title") or d.get("quote") or d.get("number") or "").replace("\n", " ")
        extra = ""
        if d.get("bullets"):
            extra = f" ({len(d['bullets'])} bullets)"
        src = f" src={','.join(d['src'])}" if d.get("src") else ""
        from .shapes import style_of
        st = style_of(d)
        lay = f"{d.get('layout')} ({st})" if st and st not in ("list", d.get("layout")) else d.get("layout")
        print(f"{sid} | {lay} | {title}{extra}{src}")


def cmd_build(a):
    from .render import build

    deck = Deck(a.deck)
    out = build(deck, a.out)
    print(f"built {rel(out)} · {len(deck.slide_files())} slides")


def cmd_check(a):
    from .check import run

    report = run(Deck(a.deck), set(a.slides) or None, render=False if a.fast else None)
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
    print(f"theme saved: {rel(path)}")
    print(path.read_text(encoding="utf-8"))


def render_pngs(deck, sids=None):
    """PNG per slide via LibreOffice (build/preview/Sxx.png). Returns paths, or None without LibreOffice."""
    from .render import build

    if not (shutil.which("soffice") or shutil.which("libreoffice")) or not shutil.which("pdftoppm"):
        return None
    office = shutil.which("soffice") or shutil.which("libreoffice")
    out_dir = deck.path / "build" / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    with tempfile.TemporaryDirectory() as tmp:
        pptx = build(deck, Path(tmp) / f"{deck.name}.pptx", autofit=False)
        subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(pptx)],
                       check=True, capture_output=True)
        pdf = Path(tmp) / f"{deck.name}.pdf"
        ids = [f.stem for f in deck.slide_files()]
        for sid in sids or ids:
            page = ids.index(sid) + 1
            target = out_dir / sid
            subprocess.run(["pdftoppm", "-png", "-r", "60", "-f", str(page), "-l", str(page), "-singlefile",
                            str(pdf), str(target)], check=True)
            paths.append(target.with_suffix(".png"))
    return paths


def cmd_preview(a):
    """Render PNGs with LibreOffice so QA can look at one slide instead of reading the whole file."""
    paths = render_pngs(Deck(a.deck), a.slides)
    if paths is None:
        sys.exit("needs LibreOffice (soffice) and poppler (pdftoppm); or open build/<deck>.html in a browser")
    for p in paths:
        print(rel(p))


def cmd_qa(a):
    """Visual QA on flagged slides only: run the checks, picture just the slides they flag."""
    import re as _re

    from .check import run

    deck = Deck(a.deck)
    report = [r for r in run(deck) if not r.startswith("info")]
    by_slide = {}
    for r in report:
        m = _re.match(r"^(S\d{2,3})\.", r)
        by_slide.setdefault(m.group(1) if m else "deck", []).append(r)
    if not report:
        print("OK – nothing flagged, no pictures needed")
        return
    sids = [k for k in by_slide if k != "deck"]
    paths = render_pngs(deck, sids) if sids and not a.no_images else None
    pics = {p.stem: rel(p) for p in paths or []}
    for k, issues in by_slide.items():
        for r in issues:
            print(r + (f" | look: {pics[k]}" if k in pics else ""))
    if sids and paths is None and not a.no_images:
        print(f"(no LibreOffice: look at these slides in {rel(deck.path / 'build' / (deck.name + '.html'))})")
    print(f"{len(sids)} slide(s) to fix. Fix, then run `pmo qa {deck.name}` again: at most 2 rounds, then report what is left.")


def _after_edit(deck, sids):
    """Rebuild and check only what changed; print two short lines."""
    from .check import run
    from .render import build

    build(deck)
    from .html import build_html
    build_html(deck)  # keep the preview in step with every edit
    report = run(deck, set(sids) if sids else None)
    print("check: " + ("OK" if not report else " | ".join(report)))


def cmd_html(a):
    from .html import build_html

    print(f"built {rel(build_html(Deck(a.deck), a.out)) if not a.out else a.out}")


KEEP = 3  # older exports kept in export/archive/


def _publish(src, dest):
    """Copy a build to export/<name> (one fixed name). The file it replaces goes to export/archive/
    with a timestamp; only the KEEP newest archived copies of each kind stay."""
    import datetime as dt
    import shutil

    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        arch = dest.parent / "archive"
        arch.mkdir(exist_ok=True)
        stamp = dt.datetime.fromtimestamp(dest.stat().st_mtime).strftime("%Y%m%d-%H%M%S")
        shutil.move(str(dest), arch / f"{dest.stem}-{stamp}{dest.suffix}")
        old = sorted(arch.glob(f"{dest.stem}-*{dest.suffix}"))
        for f in old[:-KEEP]:
            f.unlink()
    shutil.copy(src, dest)
    return dest


def cmd_export(a):
    """Exports go to decks/<deck>/export/ under ONE name per format (<deck>.pptx, <deck>.html);
    the previous export moves to export/archive/ (newest 3 kept). Google Slides = upload the exported
    .pptx to Google Drive converted to Slides (Claude: Drive connector; by hand: drive.google.com > New > upload)."""
    from .html import build_html
    from .render import build

    deck = Deck(a.deck)
    out_dir = deck.path / "export"
    out = []
    if a.format in ("pptx", "all"):
        out.append(_publish(build(deck), out_dir / f"{deck.name}.pptx"))
    if a.format == "gslides":
        # same deck with a Google Font for Thai; this is the file to upload (kept in build/, not an export)
        out.append(build(deck, deck.path / "build" / f"{deck.name}-gslides.pptx", web_fonts=True))
    if a.format in ("html", "all"):
        out.append(_publish(build_html(deck), out_dir / f"{deck.name}.html"))
    for p in out:
        print(f"exported {rel(p)}")
    if a.format == "gslides":
        print("next: upload build/<deck>-gslides.pptx to Google Drive as Google Slides, then trash Slides exports older than "
              f"the newest {KEEP} (see gslides: lines in brief.md)")


def cmd_set(a):
    from .edit import describe, get, set_, short

    deck = Deck(a.deck)
    sid, old = set_(deck, a.address, a.value, ok=a.ok)
    print(f"แก้{describe(a.address)}: {short(old)} -> {short(get(deck, a.address))}  ({a.address})")
    _after_edit(deck, [sid])


def cmd_get(a):
    from .edit import _dump, get, parse
    from .shapes import style_of

    deck = Deck(a.deck)
    sid, path = parse(a.address)
    data = deck.slide(sid)
    if path == ["style"] and "style" not in data and data.get("layout") == "bullets":
        print(f"{style_of(data)}  (auto, from the content; `pmo set {a.deck} {sid}.style list` changes it)")
        return
    print(_dump(get(deck, a.address)))
    if not path and data.get("layout") == "bullets":
        print(f"# drawn as: {data.get('style') or style_of(data)}")


def cmd_insert(a):
    from .edit import insert

    deck = Deck(a.deck)
    sid = insert(deck, a.after, a.value)
    print(f"เพิ่มหน้า {int(sid[1:])} ({sid}) ต่อจากหน้า {int(a.after[1:])}")
    _after_edit(deck, [sid])


def cmd_delete(a):
    from .edit import delete

    deck = Deck(a.deck)
    delete(deck, a.sid)
    print(f"ลบหน้า {int(a.sid[1:])} ({a.sid}) หน้าหลังจากนั้นเลื่อนขึ้น 1")
    _after_edit(deck, [])


def cmd_theme_set(a):
    from .edit import theme_set

    old = theme_set(a.theme, a.key, a.value, Deck(a.deck) if a.deck else None)
    print(f"{a.theme}.{a.key}: {old} -> {a.value}")
    if a.deck:
        _after_edit(Deck(a.deck), [])


def cmd_logo(a):
    """Put a logo on every slide of a theme: copied into the theme as logo.png (shrunk, any format PIL reads)."""
    import json

    from PIL import Image

    path = th.writable(a.theme)
    data = json.loads(path.read_text(encoding="utf-8"))
    if a.file in ("none", "off"):
        data.pop("logo", None)
        print(f"{a.theme}: logo removed")
    else:
        if Path(a.file).suffix.lower() == ".svg":
            sys.exit("SVG isn't supported: export the logo as PNG first")
        with Image.open(a.file) as im:
            im = im.convert("RGBA")
            im.thumbnail((800, 800))
            im.save(path.parent / "logo.png", optimize=True)
        data["logo"] = "logo.png"
        if a.pos:
            data["logo_pos"] = a.pos
        print(f"{a.theme}: logo set ({data.get('logo_pos', 'bottom-left')}; cover/closing top-left)")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.deck:
        _after_edit(Deck(a.deck), [])


def cmd_digest(a):
    from .digest import run

    print(run(Deck(a.deck)))


def _hits(deck, text):
    from .deck import texts

    q = text.lower()
    return [(sid, addr, t) for sid, d in deck.slides() for addr, t in texts(d) if q in t.lower()]


def cmd_find(a):
    from .kedmanee import decode, looks_mistyped

    deck = Deck(a.deck)
    hits = _hits(deck, a.text)
    if not hits and looks_mistyped(a.text):
        print(f"(typed in English mode? read as: {decode(a.text)})")
        hits = _hits(deck, decode(a.text))
    print("\n".join(f"{sid}.{addr}: {t}" for sid, addr, t in hits[:20]) if hits else "not found")
    if len(hits) > 1:
        print(f"{len(hits)} matches: ask the user which one (or all) before changing")


def cmd_replace(a):
    """Swap a word wherever it appears. One match: done. 2+ matches: lists them and changes nothing unless --all."""
    from .edit import describe, get, set_, short

    deck = Deck(a.deck)
    hits = _hits(deck, a.old)
    if not hits:
        sys.exit(f"'{a.old}' not found")
    if len(hits) > 1 and not a.all:
        lines = "\n".join(f"  {describe(f'{sid}.{addr}')}: {t}" for sid, addr, t in hits)
        raise SystemExit(f"NOT CHANGED: '{a.old}' is in {len(hits)} places. Ask the user: all of them, or which one?\n{lines}\n"
                         f"After they answer: rerun with --all, or `pmo set` the one they chose.")
    sids = []
    for sid, addr, t in hits:
        full = f"{sid}.{addr}"
        old = get(deck, full)
        set_(deck, full, str(old).replace(a.old, a.new), ok=a.ok)
        print(f"แก้{describe(full)}: {short(old)} -> {short(get(deck, full))}  ({full})")
        sids.append(sid)
    _after_edit(deck, sorted(set(sids)))


def cmd_th(a):
    from .kedmanee import decode

    print(decode(a.text))
    print("-> this is the user's request. Do it now with pmo as if typed in Thai; do NOT ask them to confirm the decoding. "
          "Start your reply with: (อ่านเป็น: <decoded>)")


def cmd_undo(a):
    from .edit import undo

    deck = Deck(a.deck)
    print(undo(deck))
    _after_edit(deck, [])


def cmd_pull(a):
    from .pull import default_pptx, pull

    deck = Deck(a.deck)
    src = a.file or default_pptx(deck)
    print(f"read {src}")
    changes, skipped = pull(deck, src)
    for addr, old, new in changes:
        if isinstance(old, list) and isinstance(new, list):
            for i in range(max(len(old), len(new))):
                o = old[i] if i < len(old) else None
                n = new[i] if i < len(new) else None
                if o != n:
                    print(f"{addr}[{i + 1}]: {o} -> {n}")
        else:
            print(f"{addr}: {old} -> {new}")
    for s in skipped:
        print("skip: " + s)
    if not changes:
        print("no text changes found")
        return
    _after_edit(deck, sorted({c[0].split(".")[0] for c in changes}))


def main(argv=None):
    p = argparse.ArgumentParser(prog="pmo", description="Present Media Optimizer")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new", help="scaffold a deck folder"); s.add_argument("deck"); s.add_argument("--theme", default="default"); s.set_defaults(f=cmd_new)
    s = sub.add_parser("outline", help="one line per slide"); s.add_argument("deck"); s.set_defaults(f=cmd_outline)
    s = sub.add_parser("build", help="render .pptx"); s.add_argument("deck"); s.add_argument("--out"); s.set_defaults(f=cmd_build)
    s = sub.add_parser("html", help="render one self-contained .html (preview/Artifact/export)"); s.add_argument("deck"); s.add_argument("--out"); s.set_defaults(f=cmd_html)
    s = sub.add_parser("export", help="export <deck> pptx|html|gslides|all"); s.add_argument("deck"); s.add_argument("format", choices=["pptx", "html", "gslides", "all"]); s.set_defaults(f=cmd_export)
    s = sub.add_parser("check", help="rule-based QA + real-render text check (needs Chrome/Edge)"); s.add_argument("deck"); s.add_argument("slides", nargs="*"); s.add_argument("--fast", action="store_true", help="estimates only, no browser"); s.set_defaults(f=cmd_check)
    s = sub.add_parser("layouts", help="list layouts and fields"); s.add_argument("name", nargs="?"); s.set_defaults(f=cmd_layouts)
    s = sub.add_parser("themes", help="list themes"); s.set_defaults(f=cmd_themes)
    s = sub.add_parser("import-theme", help="theme from a .pptx"); s.add_argument("file"); s.add_argument("name"); s.set_defaults(f=cmd_import)
    s = sub.add_parser("preview", help="PNG per slide (needs LibreOffice)"); s.add_argument("deck"); s.add_argument("slides", nargs="*"); s.set_defaults(f=cmd_preview)
    s = sub.add_parser("set", help="edit one element: set <deck> S03.bullets[2] 'text'"); s.add_argument("deck"); s.add_argument("address"); s.add_argument("value"); s.add_argument("--ok", action="store_true", help="the user confirmed a number not in facts.md"); s.add_argument("--multi", action="store_true", help="the user confirmed changing several slides (read by the plugin hook)"); s.set_defaults(f=cmd_set)
    s = sub.add_parser("get", help="print one element"); s.add_argument("deck"); s.add_argument("address"); s.set_defaults(f=cmd_get)
    s = sub.add_parser("insert", help="insert slide: insert <deck> S07 '{layout: bullets, ...}'"); s.add_argument("deck"); s.add_argument("after"); s.add_argument("value"); s.set_defaults(f=cmd_insert)
    s = sub.add_parser("delete", help="delete a slide and renumber"); s.add_argument("deck"); s.add_argument("sid"); s.set_defaults(f=cmd_delete)
    s = sub.add_parser("theme-set", help="theme-set <theme> colors.primary 047857 [--deck d]"); s.add_argument("theme"); s.add_argument("key"); s.add_argument("value"); s.add_argument("--deck"); s.set_defaults(f=cmd_theme_set)
    s = sub.add_parser("qa", help="checks + pictures of flagged slides only (visual QA)"); s.add_argument("deck"); s.add_argument("--no-images", action="store_true"); s.set_defaults(f=cmd_qa)
    s = sub.add_parser("logo", help="logo <theme> <file.png|none> [--pos bottom-left|bottom-right|top-right] [--deck d]"); s.add_argument("theme"); s.add_argument("file"); s.add_argument("--pos", choices=["bottom-left", "bottom-right", "top-right"]); s.add_argument("--deck"); s.set_defaults(f=cmd_logo)
    s = sub.add_parser("digest", help="summarise refs/ data with code -> refs/_digest.md"); s.add_argument("deck"); s.set_defaults(f=cmd_digest)
    s = sub.add_parser("find", help="find element addresses by text"); s.add_argument("deck"); s.add_argument("text"); s.set_defaults(f=cmd_find)
    s = sub.add_parser("replace", help="replace <deck> 'old' 'new' [--all]: swap a word; 2+ places asks first"); s.add_argument("deck"); s.add_argument("old"); s.add_argument("new"); s.add_argument("--all", action="store_true"); s.add_argument("--ok", action="store_true"); s.set_defaults(f=cmd_replace)
    s = sub.add_parser("th", help="decode Thai typed in English mode: th 'sohk 3' -> หน้า 3"); s.add_argument("text"); s.set_defaults(f=cmd_th)
    s = sub.add_parser("undo", help="undo the last set/insert/delete/theme-set"); s.add_argument("deck"); s.set_defaults(f=cmd_undo)
    s = sub.add_parser("pull", help="bring text edited in PowerPoint back into the slides (default file: export/<deck>.pptx, else build/)"); s.add_argument("deck"); s.add_argument("file", nargs="?"); s.set_defaults(f=cmd_pull)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
