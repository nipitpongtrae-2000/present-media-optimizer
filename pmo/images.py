"""Pictures for slides: find the file, shrink big ones, convert formats PowerPoint/HTML can't take.

A slide names a picture by a path relative to the deck folder (refs/photo.jpg), a bare file name
(looked up in refs/), or an https:// link (downloaded once into refs/_web/).
Big pictures are resized to MAX_PX on the long side and re-encoded into build/img/, so the .pptx
and the HTML preview stay small. The original file is never changed.
"""
import base64
import hashlib
import urllib.request
from pathlib import Path

MAX_PX = 1920              # long side; enough for a full-screen 1080p slide
MAX_BYTES = 800_000        # re-encode anything bigger even when it isn't too wide
KEEP = {".jpg", ".jpeg", ".png"}
OPEN = KEEP | {".webp", ".gif", ".bmp", ".tif", ".tiff"}


class ImageError(Exception):
    pass


def resolve(deck_dir: Path, ref: str) -> Path:
    """Path of the original picture for a slide's image/background field."""
    ref = str(ref).strip()
    if ref.startswith(("http://", "https://")):
        return _download(deck_dir, ref)
    p = deck_dir / ref
    if not p.exists() and "/" not in ref and "\\" not in ref:
        p = deck_dir / "refs" / ref
    if not p.exists():
        raise ImageError(f"file not found: {ref} (put it in {deck_dir.name}/refs/)")
    if p.suffix.lower() == ".svg":
        raise ImageError(f"{ref}: SVG isn't supported, export it as PNG first")
    if p.suffix.lower() not in OPEN:
        raise ImageError(f"{ref}: use .jpg, .png, .webp or .gif")
    return p


def _download(deck_dir: Path, url: str) -> Path:
    name = hashlib.sha1(url.encode()).hexdigest()[:12]
    folder = deck_dir / "refs" / "_web"
    for old in folder.glob(name + ".*"):
        return old
    folder.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "pmo-slides"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data, ctype = r.read(), r.headers.get("Content-Type", "")
    except Exception as e:  # noqa: BLE001
        raise ImageError(f"can't download {url}: {e}") from e
    ext = {"image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}.get(ctype.split(";")[0], ".jpg")
    out = folder / (name + ext)
    out.write_bytes(data)
    return out


def prepare(deck_dir: Path, ref: str) -> Path:
    """A file ready to embed: the original when it is a small jpg/png, else a shrunk/converted copy."""
    from PIL import Image

    src = resolve(deck_dir, ref)
    st = src.stat()
    with Image.open(src) as im:
        w, h = im.size
        small = max(w, h) <= MAX_PX and st.st_size <= MAX_BYTES
        if small and src.suffix.lower() in KEEP:
            return src
        alpha = im.mode in ("RGBA", "LA", "P") and ("transparency" in im.info or im.mode != "P")
        key = hashlib.sha1(f"{src.resolve()}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:12]
        out = deck_dir / "build" / "img" / f"{src.stem}-{key}{'.png' if alpha else '.jpg'}"
        if out.exists():
            return out
        out.parent.mkdir(parents=True, exist_ok=True)
        im.seek(0)
        im = im.convert("RGBA" if alpha else "RGB")
        im.thumbnail((MAX_PX, MAX_PX))
        if alpha:
            im.save(out, optimize=True)
        else:
            im.save(out, quality=85, optimize=True, progressive=True)
    return out


def size(path: Path):
    from PIL import Image

    with Image.open(path) as im:
        return im.size


def data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def place(box, img_wh, mode="contain"):
    """(x, y, w, h, crop) for a picture in box. contain = whole picture, centred; cover = fill the box,
    crop (left, top, right, bottom fractions) trims the overflow equally on both sides."""
    x, y, w, h = box
    iw, ih = img_wh
    if mode == "cover":
        r_box, r_img = w / h, iw / ih
        if r_img > r_box:          # picture wider: trim left/right
            c = (1 - r_box / r_img) / 2
            return x, y, w, h, (c, 0, c, 0)
        c = (1 - r_img / r_box) / 2
        return x, y, w, h, (0, c, 0, c)
    r = min(w / iw, h / ih)
    pw, ph = iw * r, ih * r
    return x + (w - pw) / 2, y + (h - ph) / 2, pw, ph, (0, 0, 0, 0)
