---
description: Edit slides from a plain-language request; ask first when unsure
argument-hint: <what to change>
---
$ARGUMENTS
Words: หน้า3=S03 · หัวข้อ=.title · ข้อ2=.bullets[2] · ซ้าย/ขวา=.left/.right · กราฟ=.chart(.type) · ตาราง=.table · โน้ต=.notes · สี/ฟอนต์=theme-set · เพิ่ม/ลบหน้า=insert/delete · ทำเป็นรายการ/การ์ด=.style list|cards · รูป=.image (file in refs/) · รูปไว้ขวา/ซ้าย=.side · รูปพื้นหลังปก=S01.background · โลโก้ทุกหน้า=`pmo logo <theme> <file> --deck <deck>`. No slide number: `pmo find <deck> "words"`.
Sure (one match, new text given, numbers in facts.md) -> one pmo command, reply "old -> new".
Unsure -> ask ONE question with AskUserQuestion (no tool: (ก)(ข)(ค) in text), first choice = your pick ⭐, show old -> new, change nothing yet:
0 or 2+ matches · outcome asked not text ("ดูดีขึ้น") -> 2-3 versions · number not in facts · delete slide / whole theme / 2+ slides.
Wrong -> `pmo undo`. Edited in PowerPoint -> `pmo pull <deck> [file]`.
