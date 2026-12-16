"""Text measuring shared by render (pick a font size) and check (flag overflow).

Widths come from a small table of real glyph advances (Noto Sans Thai, close to Leelawadee UI),
in em. Lines are counted by wrapping the text the way PowerPoint and browsers do: Latin breaks at
spaces, Thai breaks between syllables/words (never inside a cluster such as "ที่" or "เป็น"), and a
word-boundary waste is kept per wrapped line because real Thai breaks happen at dictionary words,
not at any syllable. Still an estimate: `pmo check --render` measures the real text in a browser.
"""
import re
import unicodedata

LIST_SPACING = 1.7   # line height incl. space_after for bullet lists
TEXT_SPACING = 1.2
WRAP_WASTE = 0.8     # em lost at the end of each wrapped line (breaks fall on whole words)

_W = {}
for _w, _chars in [
    (0.23, "'"), (0.26, " ijl"), (0.27, "!,.:;J"), (0.28, "`"), (0.29, "เใ"), (0.30, "()ไ"), (0.31, "โ"),
    (0.32, "-"), (0.33, "[]"), (0.34, "Ifะ"), (0.36, "t"), (0.37, "/\\"), (0.38, "{}"), (0.41, '"rาำๅ'),
    (0.43, "?"), (0.44, "_"), (0.47, "z"), (0.48, "cs"), (0.49, "รว"), (0.50, "๙"), (0.51, "vy"),
    (0.52, "FLฯ๖"), (0.53, "kxจ"), (0.54, "งธ๔๕"), (0.55, "*S|ขฃชฐ๑"), (0.56, "ETaeซฮ๓๘"),
    (0.57, "$+0123456789<=>YZ^~ลสอแ๐"), (0.58, "฿"), (0.59, "Xยหๆ๏"), (0.60, "PVoกฆฉฎฏถบปภฤฦ"),
    (0.61, "bdgpqคทนม๒"), (0.62, "KRhnuฅด"), (0.63, "Cฑศ"), (0.64, "Aตษ"), (0.65, "#Bผฝ"), (0.67, "ฬ"),
    (0.68, "ฟ"), (0.69, "พ"), (0.72, "๗"), (0.73, "&DGU"), (0.74, "H"), (0.76, "N"), (0.77, "๚"),
    (0.78, "OQ"), (0.79, "w"), (0.83, "%"), (0.87, "๛"), (0.90, "@ฒ"), (0.91, "Mฌญณ"), (0.93, "W"), (0.94, "m")]:
    for _c in _chars:
        _W[_c] = _w
FOLLOW = set("ะาำๅๆฯ")


def _is_thai(ch):
    return "\u0e00" <= ch <= "\u0e7f"


def char_em(ch):
    if unicodedata.category(ch) in ("Mn", "Me", "Cf"):
        return 0.0
    if ch in _W:
        return _W[ch]
    return 1.0 if unicodedata.east_asian_width(ch) in ("W", "F") else 0.6


def em(s: str, bold=False) -> float:
    """Width of s in em (multiply by the font size in pt to get pt)."""
    return sum(char_em(c) for c in s) * (1.05 if bold else 1.0)


def width(s: str) -> int:
    """Visible characters (Thai marks above/below take no width). Kept for simple length rules."""
    return sum(1 for ch in s if unicodedata.category(ch) != "Mn")


_WORDS = None


def _words():
    global _WORDS
    if _WORDS is None:
        import gzip
        from pathlib import Path
        p = Path(__file__).parent / "data" / "words_th.txt.gz"
        try:
            with gzip.open(p, "rt", encoding="utf-8") as f:
                _WORDS = set(f.read().split("\n"))
        except OSError:
            _WORDS = set()
    return _WORDS


def thai_words(run: str):
    """Split a Thai run into dictionary words (fewest words wins; unknown letters stick to a neighbour
    so a name or new word is never cut into single letters). Same idea as PowerPoint's Thai breaking."""
    words, n = _words(), len(run)
    INF = 10 ** 9
    best = [0] + [INF] * n
    back = [0] * (n + 1)
    for i in range(n):
        if best[i] == INF:
            continue
        for j in range(i + 1, min(n, i + 20) + 1):
            if j < n and unicodedata.category(run[j]) == "Mn" or j < n and run[j] in FOLLOW:
                continue                     # never end a word before a mark or a following vowel
            cost = 1 if run[i:j] in words else INF
            if cost == INF and j - i <= 3:
                cost = 3 * (j - i)
            if best[i] + cost < best[j]:
                best[j], back[j] = best[i] + cost, i
    if best[n] == INF:
        return [run]
    out, j = [], n
    while j > 0:
        out.append(run[back[j]:j])
        j = back[j]
    out.reverse()
    merged = []                              # glue unknown single letters to the word before
    for w in out:
        if merged and w not in words and len(w) <= 2:
            merged[-1] += w
        else:
            merged.append(w)
    return merged


def pieces(s: str):
    """Units a line may break between: Latin words (with their trailing space) and Thai words."""
    out = []
    for m in re.finditer(r"[\u0e00-\u0e7f]+|[^\u0e00-\u0e7f]+", str(s)):
        part = m.group()
        if _is_thai(part[0]):
            out += thai_words(part)
        else:
            out += [w for w in re.split(r"(?<= )", part) if w]
    return out


def wrap(text: str, size, box_w_in, bold=False):
    """The lines one paragraph breaks into in a box this wide at this size (estimate)."""
    text = str(text)
    full = box_w_in * 72
    if em(text, bold) * size <= full * 0.98:
        return [text]
    cap = max(full * 0.5, full - WRAP_WASTE * size)
    out, cur, used = [], "", 0.0
    for p in pieces(text):
        w = em(p, bold) * size
        if used and used + em(p.rstrip(), bold) * size > cap:
            out.append(cur)
            cur, used = "", 0.0
        while w > cap:            # one piece longer than the line: forced break
            out.append(cur + "…")
            cur, w = "", w - cap
        cur += p
        used += w
    out.append(cur)
    return out


def wrap_count(text: str, size, box_w_in, bold=False) -> int:
    return len(wrap(text, size, box_w_in, bold))


def orphan(text: str, size, box_w_in, bold=False) -> bool:
    """True when the last line would hold a tiny piece ("ได้", "ขึ้น"): reads as a broken word."""
    ls = wrap(text, size, box_w_in, bold)
    return len(ls) > 1 and width(ls[-1].strip()) <= 3


def longest_word_em(text: str, bold=False) -> float:
    """Widest space-separated word in em: a box narrower than this splits a word mid-way."""
    return max((em(w, bold) for w in str(text).split()), default=0.0)


def lines(paragraphs, size, box_w_in, bold=False):
    return sum(wrap_count(p, size, box_w_in, bold) for p in paragraphs)


def height_pt(paragraphs, size, box_w_in, spacing=LIST_SPACING, bold=False):
    return lines(paragraphs, size, box_w_in, bold) * size * spacing


def best_size(paragraphs, box_w_in, box_h_in, lo, hi, spacing=LIST_SPACING, fill=0.9):
    """Largest whole size in [lo, hi] whose text fills at most `fill` of the box (lo if none fits)."""
    have = box_h_in * 72 * fill
    for size in range(int(hi), int(lo) - 1, -1):
        if height_pt(paragraphs, size, box_w_in, spacing) <= have:
            return size
    return int(lo)


# ---- when a bullet slide is drawn as cards instead of a list ----
CARD_MAX_ITEMS = 4
CARD_MAX_CHARS = 60


def as_cards(data: dict) -> bool:
    """bullets layout with 2-4 short, flat points -> cards (fills the slide, bigger text).
    `style: list` in the slide YAML keeps the plain list."""
    if data.get("layout") != "bullets" or data.get("style") == "list":
        return data.get("style") == "cards" and data.get("layout") == "bullets"
    items = [str(b) for b in data.get("bullets") or []]
    return (2 <= len(items) <= CARD_MAX_ITEMS
            and not any(b.startswith("  ") for b in items)
            and all(width(b) <= CARD_MAX_CHARS for b in items))
