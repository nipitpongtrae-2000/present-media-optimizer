"""Build 5 sample cases (simulated data) as normal deck folders under bench/cases/.

Each case gets: brief.md, refs/ (raw references), facts.md (what the Researcher would write),
outline.md and slides/*.yaml (what the Writer would write). Numbers on slides come from facts.
"""
import csv
import io
import random
import shutil
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"

SENT = [
    "ทีมงานได้ปรับกระบวนการทำงานให้กระชับขึ้นเพื่อลดเวลาที่ใช้ในแต่ละขั้นตอน",
    "ลูกค้ากลุ่มใหม่ส่วนใหญ่มาจากช่องทางออนไลน์และการแนะนำต่อจากลูกค้าเดิม",
    "ต้นทุนวัตถุดิบยังคงผันผวนตามราคาตลาดโลกซึ่งเป็นความเสี่ยงที่ต้องติดตามใกล้ชิด",
    "การฝึกอบรมพนักงานช่วยให้ความผิดพลาดในงานบริการลดลงอย่างเห็นได้ชัด",
    "ระบบรายงานแบบใหม่ช่วยให้ผู้บริหารเห็นตัวเลขสำคัญได้ทุกวันแทนที่จะเป็นรายเดือน",
    "คู่แข่งเริ่มลดราคาในบางกลุ่มสินค้าทำให้ต้องทบทวนกลยุทธ์ด้านราคา",
    "ความพึงพอใจของลูกค้าเพิ่มขึ้นหลังจากปรับปรุงเวลาจัดส่งสินค้า",
    "โครงการลดการใช้พลังงานในโรงงานเริ่มให้ผลตั้งแต่ไตรมาสที่สอง",
    "การลงทุนในระบบอัตโนมัติคาดว่าจะคืนทุนภายในสามปี",
    "พนักงานใหม่ใช้เวลาเรียนรู้งานสั้นลงเมื่อมีคู่มือที่ชัดเจน",
    "ข้อร้องเรียนส่วนใหญ่เกี่ยวกับความล่าช้าในการตอบกลับทางโทรศัพท์",
    "แผนงานปีหน้าเน้นการขยายฐานลูกค้าในต่างจังหวัด",
]
BUL = [
    "ลดขั้นตอนอนุมัติจาก 5 เหลือ 3 ขั้น", "เพิ่มช่องทางแชทตอบลูกค้า", "ทบทวนราคาสินค้ากลุ่มหลัก",
    "จัดอบรมทีมขายทุกไตรมาส", "ติดตามต้นทุนวัตถุดิบรายสัปดาห์", "ทดลองขายผ่านตัวแทนรายใหม่",
    "วัดผลด้วยตัวชี้วัดชุดเดียวกันทุกทีม", "ใช้ข้อมูลลูกค้าเดิมทำแคมเปญซ้ำ", "ลดสต็อกที่หมุนช้า",
    "ตั้งทีมดูแลลูกค้ารายใหญ่โดยเฉพาะ", "ย้ายรายงานไปเป็นแดชบอร์ดอัตโนมัติ", "เจรจาสัญญาขนส่งใหม่",
]
MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def report_text(rng, paragraphs, numbers):
    out = []
    for i in range(paragraphs):
        sents = rng.sample(SENT, 4)
        n = numbers[i % len(numbers)]
        out.append(" ".join(sents) + f" ตัวเลขที่เกี่ยวข้องในส่วนนี้คือ {n} ซึ่งใช้อ้างอิงในการวางแผน")
    return "\n\n".join(out)


def write_deck(name, brief, refs, facts, slides, theme="default"):
    d = CASES / name
    if d.exists():
        shutil.rmtree(d)
    (d / "slides").mkdir(parents=True)
    (d / "refs").mkdir()
    (d / "brief.md").write_text(f"# Brief\ntheme: {theme}\nlanguage: th\noutput: pptx\n\n{brief}\n", encoding="utf-8")
    for fname, content in refs.items():
        (d / "refs" / fname).write_text(content, encoding="utf-8")
    (d / "facts.md").write_text(facts, encoding="utf-8")
    lines = ["# Outline"]
    for i, s in enumerate(slides, start=1):
        sid = f"S{i:02d}"
        (d / "slides" / f"{sid}.yaml").write_text(yaml.safe_dump(s, allow_unicode=True, sort_keys=False), encoding="utf-8")
        msg = s.get("title") or s.get("quote") or s.get("number")
        lines.append(f"{sid} | {s['layout']} | {msg}")
    (d / "outline.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (d / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")
    return d


def facts_md(sources, facts, tables=""):
    s = "# Facts\n## Sources\n" + "\n".join(f"- {k}: {v}" for k, v in sources.items())
    s += "\n## Facts\n" + "\n".join(f"- F{i}: {f}" for i, f in enumerate(facts, start=1))
    return s + "\n## Tables\n" + tables


def case_sales():
    src = Path(__file__).resolve().parent.parent / "decks" / "example"
    d = CASES / "1-sales-review"
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(src, d, ignore=shutil.ignore_patterns("build"))
    return d


def case_quarterly(rng):
    rev = [rng.randint(80, 140) for _ in range(12)]
    cost = [round(r * rng.uniform(0.62, 0.78)) for r in rev]
    rows = "\n".join(f"{m},{r},{c}" for m, r, c in zip(MONTHS, rev, cost))
    csvt = "month,revenue,cost\n" + rows + "\n"
    total, tcost = sum(rev), sum(cost)
    margin = round((total - tcost) / total * 100, 1)
    best = MONTHS[rev.index(max(rev))]
    report = report_text(rng, 28, [total, tcost, margin, max(rev)])
    facts = [f"รายได้รวมทั้งปี = {total} ล้านบาท (R1)", f"ต้นทุนรวมทั้งปี = {tcost} ล้านบาท (R1)",
             f"อัตรากำไรขั้นต้น = {margin}% (R1)", f"เดือนที่รายได้สูงสุด = {best} ({max(rev)} ล้านบาท) (R1)",
             "ความพึงพอใจลูกค้าเพิ่มขึ้นหลังปรับเวลาจัดส่ง (R2)", "ต้นทุนวัตถุดิบผันผวนตามตลาดโลก (R2)",
             "ระบบอัตโนมัติคาดว่าคืนทุนใน 3 ปี (R2)", "แผนปีหน้าเน้นลูกค้าต่างจังหวัด (R2)"]
    table = "### T1: รายได้/ต้นทุนรายเดือน (R1)\n" + "\n".join(f"| {m} | {r} | {c} |" for m, r, c in zip(MONTHS, rev, cost))
    q = [sum(rev[i:i + 3]) for i in range(0, 12, 3)]
    qc = [sum(cost[i:i + 3]) for i in range(0, 12, 3)]
    slides = [
        {"layout": "cover", "title": "สรุปผลประกอบการประจำปี", "subtitle": "ฝ่ายการเงิน"},
        {"layout": "big-number", "title": "รายได้ทั้งปี", "number": f"{total} ล้าน", "label": "รายได้รวม 12 เดือน", "src": ["F1"]},
        {"layout": "chart", "title": f"รายได้สูงสุดในเดือน {best}", "chart": {"type": "line", "categories": MONTHS,
         "series": {"รายได้": rev, "ต้นทุน": cost}}, "note": "หน่วย ล้านบาท", "src": ["T1"]},
        {"layout": "chart", "title": "รายได้รายไตรมาส", "chart": {"type": "column", "categories": ["Q1", "Q2", "Q3", "Q4"],
         "series": {"รายได้": q, "ต้นทุน": qc}}, "src": ["T1"]},
        {"layout": "big-number", "title": "อัตรากำไรขั้นต้น", "number": f"{margin}%", "label": "ทั้งปี", "src": ["F3"]},
        {"layout": "section", "title": "สิ่งที่ทำได้ดี"},
        {"layout": "bullets", "title": "ลูกค้าพอใจขึ้นจากการส่งที่เร็วขึ้น", "bullets": rng.sample(BUL, 4), "src": ["F5"]},
        {"layout": "two-col", "title": "โอกาสและความเสี่ยง", "left": {"heading": "โอกาส", "bullets": rng.sample(BUL, 3)},
         "right": {"heading": "ความเสี่ยง", "bullets": ["ต้นทุนวัตถุดิบผันผวน", "คู่แข่งลดราคา", "ส่งของล่าช้าช่วงเทศกาล"]}, "src": ["F6"]},
        {"layout": "table", "title": "รายได้และต้นทุนไตรมาส", "table": {"header": ["ไตรมาส", "รายได้", "ต้นทุน"],
         "rows": [[f"Q{i + 1}", q[i], qc[i]] for i in range(4)]}, "note": "หน่วย ล้านบาท", "src": ["T1"]},
        {"layout": "section", "title": "แผนปีหน้า"},
        {"layout": "bullets", "title": "ขยายฐานลูกค้าต่างจังหวัด", "bullets": rng.sample(BUL, 5), "src": ["F8"]},
        {"layout": "closing", "title": "ขอบคุณ", "subtitle": "ถาม-ตอบ"},
    ]
    # quarterly sums must be facts too, so the number check can verify them
    facts += [f"รายได้ Q{i + 1} = {q[i]} ล้านบาท, ต้นทุน Q{i + 1} = {qc[i]} ล้านบาท (R1)" for i in range(4)]
    return write_deck("2-annual-report", "## เป้าหมาย\n- สรุปผลประกอบการทั้งปีให้บอร์ด\n## ผู้ฟัง\n- บอร์ดบริหาร 15 นาที",
                      {"monthly.csv": csvt, "annual-report.md": report},
                      facts_md({"R1": "refs/monthly.csv", "R2": "refs/annual-report.md"}, facts, table), slides)


def case_training(rng):
    handbook = report_text(rng, 45, [3, 5, 7, 10, 15, 30])
    topics = ["การต้อนรับลูกค้า", "การรับเรื่องร้องเรียน", "การใช้ระบบ POS", "ความปลอดภัยในร้าน", "การจัดสต็อก"]
    facts = [f"หัวข้ออบรม: {t} (R1)" for t in topics] + ["ตอบลูกค้าทางแชทภายใน 15 นาที (R1)", "ตรวจสต็อกทุก 7 วัน (R1)"]
    slides = [{"layout": "cover", "title": "คู่มืออบรมพนักงานใหม่", "subtitle": "หลักสูตร 1 วัน"},
              {"layout": "bullets", "title": "หัวข้อวันนี้", "bullets": topics}]
    for t in topics:
        slides.append({"layout": "section", "title": t})
        slides.append({"layout": "bullets", "title": f"หลักการ{t}", "bullets": rng.sample(BUL, 4)})
        six = rng.sample(BUL, 6)
        slides.append({"layout": "two-col", "title": f"ทำ / ไม่ทำ: {t}", "left": {"heading": "ควรทำ", "bullets": six[:3]},
                       "right": {"heading": "ไม่ควรทำ", "bullets": six[3:]}})
    slides += [{"layout": "quote", "quote": "ลูกค้าจำได้ว่าเรารู้สึกอย่างไร มากกว่าจำว่าเราพูดอะไร", "by": "หัวหน้าทีมบริการ"},
               {"layout": "bullets", "title": "ตัวชี้วัดที่ต้องรู้", "bullets": ["ตอบแชทภายใน 15 นาที", "ตรวจสต็อกทุก 7 วัน"], "src": ["F6", "F7"]},
               {"layout": "closing", "title": "พร้อมเริ่มงาน", "subtitle": "ติดต่อหัวหน้าทีมได้ทุกเวลา"}]
    return write_deck("3-training", "## เป้าหมาย\n- อบรมพนักงานใหม่ให้ทำงานได้ใน 1 วัน\n## ผู้ฟัง\n- พนักงานใหม่ 20 คน 60 นาที",
                      {"handbook.md": handbook}, facts_md({"R1": "refs/handbook.md"}, facts), slides)


def case_pitch(rng):
    users = [1200, 3400, 7800, 15200]
    rev = [0.4, 1.1, 2.6, 5.3]
    deck = report_text(rng, 12, users) + "\n\n" + report_text(rng, 10, rev)
    facts = [f"ผู้ใช้ปี {2023 + i} = {u:,} คน (R1)" for i, u in enumerate(users)] + \
            [f"รายได้ปี {2023 + i} = {r} ล้านบาท (R1)" for i, r in enumerate(rev)] + \
            ["ขอระดมทุน 20 ล้านบาท (R2)", "ตลาดรวม 4,500 ล้านบาท (R2)"]
    slides = [
        {"layout": "cover", "title": "แอปจองคิวคลินิก", "subtitle": "ระดมทุนรอบ Seed"},
        {"layout": "bullets", "title": "ปัญหา: รอคิวนานเกิน 2 ชั่วโมง", "bullets": rng.sample(BUL, 3)},
        {"layout": "bullets", "title": "ทางออก: จองคิวล่วงหน้าผ่านแอป", "bullets": rng.sample(BUL, 3)},
        {"layout": "big-number", "title": "ตลาด", "number": "4,500 ล้าน", "label": "มูลค่าตลาดรวม (บาท)", "src": ["F10"]},
        {"layout": "chart", "title": "ผู้ใช้โตปีละกว่า 2 เท่า", "chart": {"type": "column", "categories": ["2023", "2024", "2025", "2026"],
         "series": {"ผู้ใช้": users}}, "src": ["F1", "F2", "F3", "F4"]},
        {"layout": "chart", "title": "รายได้เติบโตตาม", "chart": {"type": "line", "categories": ["2023", "2024", "2025", "2026"],
         "series": {"รายได้ (ล้านบาท)": rev}}, "src": ["F5", "F6", "F7", "F8"]},
        {"layout": "two-col", "title": "ทำไมต้องเรา", "left": {"heading": "เรา", "bullets": rng.sample(BUL, 3)},
         "right": {"heading": "คู่แข่ง", "bullets": rng.sample(BUL, 3)}},
        {"layout": "table", "title": "แผนใช้เงิน", "table": {"header": ["รายการ", "สัดส่วน"],
         "rows": [["พัฒนาระบบ", "40%"], ["การตลาด", "35%"], ["ทีมงาน", "25%"]]}},
        {"layout": "big-number", "title": "สิ่งที่ขอ", "number": "20 ล้าน", "label": "ระดมทุนรอบ Seed (บาท)", "src": ["F9"]},
        {"layout": "closing", "title": "คุยกันต่อ", "subtitle": "founder@example.com"},
    ]
    facts += ["แผนใช้เงิน: พัฒนาระบบ 40%, การตลาด 35%, ทีมงาน 25% (R2)", "ปัญหา: รอคิวนาน 2 ชั่วโมง (R2)", "ผู้ใช้ปี 2023 = 1200, 2024 = 3400, 2025 = 7800, 2026 = 15200 (R1)"]
    return write_deck("4-startup-pitch", "## เป้าหมาย\n- ระดมทุน Seed 20 ล้านบาท\n## ผู้ฟัง\n- นักลงทุน 10 นาที",
                      {"company-profile.md": deck, "financials.md": report_text(rng, 8, rev)},
                      facts_md({"R1": "refs/company-profile.md", "R2": "refs/financials.md"}, facts), slides, theme="pitch-dark")


def case_survey(rng):
    regions = ["กรุงเทพ", "เหนือ", "อีสาน", "ใต้", "กลาง"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "region", "age", "score", "channel", "spend", "repeat", "comment"])
    scores = {r: [] for r in regions}
    for i in range(300):
        r = rng.choice(regions)
        s = rng.randint(5, 10) if r != "ใต้" else rng.randint(3, 9)
        scores[r].append(s)
        w.writerow([i + 1, r, rng.randint(18, 65), s, rng.choice(["ออนไลน์", "หน้าร้าน"]), rng.randint(200, 5000),
                    rng.choice(["ใช่", "ไม่"]), rng.choice(SENT)[:30]])
    avg = {r: round(sum(v) / len(v), 1) for r, v in scores.items()}
    overall = round(sum(sum(v) for v in scores.values()) / 300, 1)
    facts = ["ผู้ตอบแบบสอบถาม 300 คน (R1)", "คะแนนเต็ม 10 (R1)", f"คะแนนเฉลี่ยรวม = {overall} (R1)"] + [f"คะแนนเฉลี่ย{r} = {a} (R1)" for r, a in avg.items()]
    worst = min(avg, key=avg.get)
    slides = [
        {"layout": "cover", "title": "ผลสำรวจความพึงพอใจลูกค้า", "subtitle": "300 คน ทั่วประเทศ"},
        {"layout": "big-number", "title": "คะแนนรวม", "number": f"{overall}/10", "label": "คะแนนเฉลี่ยจากผู้ตอบ 300 คน", "src": ["F1", "F3"]},
        {"layout": "chart", "title": f"ภาค{worst}คะแนนต่ำสุด", "chart": {"type": "bar", "categories": regions,
         "series": {"คะแนนเฉลี่ย": [avg[r] for r in regions]}}, "src": ["F4", "F5", "F6", "F7", "F8"]},
        {"layout": "table", "title": "คะแนนตามภาค", "table": {"header": ["ภาค", "คะแนน"], "rows": [[r, avg[r]] for r in regions]}},
        {"layout": "bullets", "title": "สิ่งที่ลูกค้าบ่นบ่อย", "bullets": rng.sample(BUL, 4)},
        {"layout": "two-col", "title": "ออนไลน์ vs หน้าร้าน", "left": {"heading": "ออนไลน์", "bullets": rng.sample(BUL, 2)},
         "right": {"heading": "หน้าร้าน", "bullets": rng.sample(BUL, 2)}},
        {"layout": "bullets", "title": f"แผนแก้ภาค{worst}", "bullets": rng.sample(BUL, 3)},
        {"layout": "closing", "title": "ขอบคุณ"},
    ]
    return write_deck("5-survey-data", "## เป้าหมาย\n- เล่าผลสำรวจและเสนอแผนแก้\n## ผู้ฟัง\n- ทีมผู้จัดการภาค 10 นาที",
                      {"survey.csv": buf.getvalue()}, facts_md({"R1": "refs/survey.csv"}, facts), slides)


def pitch_theme():
    """A second theme, to show that theme switching is one small file."""
    root = HERE.parent / "pmo" / "themes" / "pitch-dark"
    root.mkdir(parents=True, exist_ok=True)
    (root / "theme.json").write_text("""{
  "name": "pitch-dark",
  "colors": {"bg": "0F172A", "surface": "1E293B", "text": "F1F5F9", "muted": "94A3B8",
             "primary": "38BDF8", "on_primary": "0F172A", "accent": "F472B6"},
  "chart": ["38BDF8", "F472B6", "A3E635", "FBBF24"]
}
""", encoding="utf-8")


def build_all():
    rng = random.Random(42)
    pitch_theme()
    return [case_sales(), case_quarterly(rng), case_training(rng), case_pitch(rng), case_survey(rng)]


if __name__ == "__main__":
    for d in build_all():
        print(d.name, len(list((d / "slides").glob("*.yaml"))), "slides")
