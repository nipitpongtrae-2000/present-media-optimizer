"""Thai typed with the keyboard left in English mode ("s;hk 3" = "หน้า 3"): decode it back.

Kedmanee is the standard Thai layout on Windows/Mac. People often switch layout for digits, so
digits and spaces are kept as they are.
"""
import re

# Thai Kedmanee layout -> the key you hit. Typing Thai with the keyboard left in English mode gives these.
TO_KEY = {
    "ๅ": "1", "/": "2", "-": "3", "ภ": "4", "ถ": "5", "ุ": "6", "ึ": "7", "ค": "8", "ต": "9", "จ": "0", "ข": "-", "ช": "=",
    "ๆ": "q", "ไ": "w", "ำ": "e", "พ": "r", "ะ": "t", "ั": "y", "ี": "u", "ร": "i", "น": "o", "ย": "p", "บ": "[", "ล": "]",
    "ฃ": "\\", "ฟ": "a", "ห": "s", "ก": "d", "ด": "f", "เ": "g", "้": "h", "่": "j", "า": "k", "ส": "l", "ว": ";", "ง": "'",
    "ผ": "z", "ป": "x", "แ": "c", "อ": "v", "ิ": "b", "ื": "n", "ท": "m", "ม": ",", "ใ": ".", "ฝ": "/",
    "+": "!", "๑": "@", "๒": "#", "๓": "$", "๔": "%", "ู": "^", "฿": "&", "๕": "*", "๖": "(", "๗": ")", "๘": "_", "๙": "+",
    "๐": "Q", "\"": "W", "ฎ": "E", "ฑ": "R", "ธ": "T", "ํ": "Y", "๊": "U", "ณ": "I", "ฯ": "O", "ญ": "P", "ฐ": "{",
    ",": "}", "ฅ": "|", "ฤ": "A", "ฆ": "S", "ฏ": "D", "โ": "F", "ฌ": "G", "็": "H", "๋": "J", "ษ": "K", "ศ": "L",
    "ซ": ":", ".": "\"", "(": "Z", ")": "X", "ฉ": "C", "ฮ": "V", "ฺ": "B", "์": "N", "?": "M", "ฒ": "<", "ฬ": ">", "ฦ": "?",
}

TO_THAI = {v: k for k, v in TO_KEY.items()}


def encode(thai: str) -> str:
    """'หน้า 3' -> 's;hk 3' (what you get typing Thai in English mode)."""
    return "".join(ch if ch.isdigit() or ch == " " else TO_KEY.get(ch, ch) for ch in thai)


def decode(text: str) -> str:
    """'sohk 3' -> 'หน้า 3'. A word of digits only (3, 1.6, 25-40, 18%) stays a number; inside a word,
    digits are Thai letters from the number row (l6f = สุด, -v[86I = ขอบคุณ, 4kri = ภาพร)."""
    out = []
    for tok in re.split(r"(\s+)", text):
        if not tok or tok.isspace() or re.fullmatch(r"[\d.,%:+\-/]+", tok) and re.search(r"\d", tok):
            out.append(tok)
        else:
            out.append("".join(TO_THAI.get(ch, ch) for ch in tok))
    return "".join(out)


_WORDS = re.compile(r"[A-Za-z]{2,}")
COMMON = {"slide", "title", "the", "and", "to", "chart", "table", "page", "change", "make", "add", "delete", "color",
          "line", "bar", "pie", "logo", "theme", "font", "image", "picture", "pptx", "html", "google", "slides", "kpi"}


def looks_mistyped(text: str) -> bool:
    """True when a request is Latin letters that aren't English (e.g. "s;hk 3 s;yfg]vo") -- decode before acting."""
    if re.search(r"[\u0E00-\u0E7F]", text):
        return False
    words = _WORDS.findall(text)
    if not words:
        return False
    odd = sum(1 for w in words if w.lower() not in COMMON and not re.search(r"[aeiou]", w.lower()))
    inner = len(re.findall(r"[A-Za-z][;\[\]',/\\][A-Za-z]|[a-z][A-Z][a-z]", text))
    return odd >= max(1, len(words) // 2) or inner >= 1
