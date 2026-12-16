"""Small line icons (Lucide, ISC licence, see icons/LICENSE-lucide.txt) so slides without photos
still have a picture per point.

Icons are stored as alpha masks and coloured with the theme at build time. The icon for a point is
picked from its words (Thai or English); a slide can choose its own with `icons: [camera, globe]`
(one per point, `-` keeps the automatic pick) or turn them off with `icons: none`.
"""
import base64
import hashlib
import re
import tempfile
from pathlib import Path

DIR = Path(__file__).parent / "icons"

# first match wins: more specific words first
KEYWORDS = [
    ("smartphone", r"มือถือ|โทรศัพท์มือถือ|แอป|app|mobile"),
    ("phone", r"โทร|เบอร์|call|phone"),
    ("mail", r"อีเมล|email|e-mail|mail"),
    ("message-circle", r"แชท|ไลน์|line|ทัก|ข้อความ|chat|inbox|คอมเมนต์"),
    ("camera", r"ถ่ายรูป|ถ่ายภาพ|กล้อง|photo|camera|ช่างภาพ"),
    ("image", r"รูป|ภาพ|image|picture|กราฟิก"),
    ("video", r"วิดีโอ|คลิป|video|ไลฟ์|live"),
    ("globe", r"เว็บไซต์|เว็บ|website|web|online|ออนไลน์|โดเมน|seo"),
    ("megaphone", r"การตลาด|โฆษณา|marketing|ads?\b|โปรโมท|ประชาสัมพันธ์|แคมเปญ|campaign|โพสต์"),
    ("target", r"เป้าหมาย|กลุ่มเป้าหมาย|target|goal|ตรงกลุ่ม|ที่ใช่"),
    ("gauge", r"kpi|ตัวชี้วัด|วัดผล|ประสิทธิภาพ|performance"),
    ("trending-up", r"เติบโต|เพิ่มขึ้น|โต|growth|grow|ยอดขาย|sales|revenue|รายได้"),
    ("chart-column", r"รายงาน|สถิติ|ข้อมูล|ตัวเลข|report|data|analytics|วิเคราะห์|dashboard"),
    ("chart-pie", r"ส่วนแบ่ง|สัดส่วน|share|pie"),
    ("coins", r"ต้นทุน|ค่าใช้จ่าย|cost|budget|งบ|ราคา|price|คุ้ม"),
    ("wallet", r"เงิน|จ่าย|payment|pay|ชำระ"),
    ("piggy-bank", r"ประหยัด|ออม|saving|save"),
    ("percent", r"ส่วนลด|discount|%|โปร"),
    ("shopping-cart", r"สั่งซื้อ|ซื้อ|ตะกร้า|order|checkout|cart|buy"),
    ("store", r"ร้าน|หน้าร้าน|สาขา|shop|store|retail"),
    ("package", r"สินค้า|product|แพ็ค|package"),
    ("truck", r"ขนส่ง|จัดส่ง|ส่งของ|delivery|shipping|logistic"),
    ("users", r"ลูกค้า|ผู้ใช้|ทีม|คน|customer|users?|team|people|สมาชิก|ชุมชน"),
    ("handshake", r"พาร์ทเนอร์|พันธมิตร|ร่วมงาน|ร่วมมือ|partner|deal|ตกลง|คุย"),
    ("search", r"ค้นหา|สำรวจ|research|search|ค้นคว้า|ตรวจสอบ"),
    ("lightbulb", r"ไอเดีย|แนวคิด|idea|ความคิด|สร้างสรรค์|creative"),
    ("palette", r"ออกแบบ|ดีไซน์|design|แบรนด์|brand|โทน|สี"),
    ("rocket", r"เริ่ม|เปิดตัว|launch|start|เร็ว|speed"),
    ("calendar", r"ปฏิทิน|นัด|กำหนดการ|ตาราง|schedule|calendar|ไตรมาส|เดือน"),
    ("clock", r"เวลา|ชั่วโมง|ทันที|time|hour|24"),
    ("shield-check", r"ปลอดภัย|ความปลอดภัย|security|safe|รับประกัน|เชื่อถือ|มั่นใจ|trust"),
    ("lock", r"รหัส|privacy|ความเป็นส่วนตัว|lock"),
    ("settings", r"ระบบ|ตั้งค่า|system|setting|ปรับแผน|ปรับ"),
    ("wrench", r"ซ่อม|บำรุง|ดูแล|support|maintenance|แก้ไข"),
    ("refresh-cw", r"ต่อเนื่อง|ทุกเดือน|สม่ำเสมอ|ซ้ำ|repeat|continuous|อัปเดต|update"),
    ("list-checks", r"ขั้นตอน|แผน|plan|checklist|step"),
    ("clipboard-check", r"เสนอ|proposal|quotation|ใบเสนอ|สรุป"),
    ("award", r"รางวัล|award|ผลงาน|คุณภาพ|quality|มืออาชีพ|pro"),
    ("star", r"รีวิว|review|ดาว|rating|เด่น"),
    ("heart", r"ใส่ใจ|รัก|care|love|สุขภาพ|health"),
    ("graduation-cap", r"อบรม|เรียน|สอน|training|course|education"),
    ("book-open", r"คู่มือ|เนื้อหา|content|บทความ|guide|blog"),
    ("building-2", r"บริษัท|องค์กร|company|corporate|office|สำนักงาน"),
    ("factory", r"โรงงาน|ผลิต|factory|manufactur"),
    ("leaf", r"สิ่งแวดล้อม|ยั่งยืน|green|eco|sustain|esg"),
    ("cloud", r"คลาวด์|cloud"),
    ("database", r"ฐานข้อมูล|database"),
    ("cpu", r"ai|เทคโนโลยี|tech|อัตโนมัติ|automat"),
    ("zap", r"ง่าย|ไว|ด่วน|fast|quick|easy|power"),
    ("eye", r"เห็น|มองเห็น|view|visib|awareness|การรับรู้"),
    ("mouse-pointer-click", r"คลิก|click|conversion|เข้าเว็บ|traffic"),
    ("layers", r"ครบ|ครบวงจร|รวม|ในที่เดียว|all-in-one|platform"),
    ("puzzle", r"ต่อกัน|เชื่อม|integrat|ปัญหา|problem"),
    ("map-pin", r"ที่ตั้ง|สถานที่|location|address|ที่อยู่|จังหวัด"),
    ("flag", r"ภารกิจ|mission|เป้า|milestone"),
    ("file-text", r"เอกสาร|สัญญา|document|contract|file"),
    ("sparkles", r"ใหม่|new|พิเศษ|special"),
    ("smile", r"พอใจ|ประทับใจ|happy|satisf"),
]
FALLBACK = ["circle-check", "sparkles", "star", "zap", "lightbulb", "award"]


def available():
    return sorted(p.stem for p in DIR.glob("*.png"))


def pick(text: str, exclude=()):
    """Icon for a point: its heading (before ':') decides first; within it the word that comes
    first wins ("ยอดขายจากออนไลน์" -> sales, not web)."""
    head, _, rest = str(text).partition(":")
    for part in (head, rest):
        t = part.lower()
        hits = []
        for k, (name, pat) in enumerate(KEYWORDS):
            m = re.search(pat, t)
            if m and name not in exclude:
                hits.append((m.start(), k, name))
        if hits:
            return min(hits)[2]
    return None


def for_items(data: dict, items, key="icons"):
    """One icon name (or None) per item: slide `icons:` first, then words, then a distinct fallback.
    Returns None when the slide turns icons off."""
    spec = data.get(key)
    if spec in ("none", False, "off", []):
        return None
    spec = spec if isinstance(spec, list) else []
    out, used = [], set()
    names = set(available())
    for i, it in enumerate(items):
        want = spec[i] if i < len(spec) and spec[i] not in (None, "-", "") else None
        name = want if want in names else pick(it, exclude=used)  # each card gets a different picture
        if name is None:
            name = next(f for f in FALLBACK + available() if f not in used)
        used.add(name)
        out.append(name)
    return out


def colored(name: str, hex6: str) -> Path:
    """PNG of the icon in this colour (cached in the temp folder)."""
    from PIL import Image
    src = DIR / f"{name}.png"
    key = hashlib.md5(f"{name}{hex6}".encode()).hexdigest()[:10]
    out = Path(tempfile.gettempdir()) / "pmo-icons" / f"{name}-{key}.png"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        mask = Image.open(src).convert("L")
        rgb = tuple(int(hex6[i:i + 2], 16) for i in (0, 2, 4))
        im = Image.new("RGBA", mask.size, rgb + (0,))
        im.putalpha(mask)
        im.save(out)
    return out


def data_uri(name: str, hex6: str) -> str:
    return "data:image/png;base64," + base64.b64encode(colored(name, hex6).read_bytes()).decode()
