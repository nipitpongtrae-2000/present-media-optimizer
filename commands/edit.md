---
description: Edit slides from a plain-language request; ask first when unsure; confirm every change in one line
argument-hint: <what to change>
---
$ARGUMENTS
Words: หน้า3=S03 · หัวข้อ=.title · หัวข้อรอง=.subtitle · ข้อ2=.bullets[2] · ซ้าย/ขวา=.left/.right · กราฟ=.chart(.type) · ตาราง=.table · โน้ต=.notes ·
สี/ฟอนต์=theme-set · เพิ่ม/ลบหน้า=insert/delete · รายการ/การ์ด/ไทม์ไลน์/ขั้นตอน/ตัวเลขเด่น/วาระ=.style list|cards|timeline|process|stats|agenda ·
เปรียบเทียบ=layout compare · รูป=.image (file in refs/) · รูปไว้ขวา/ซ้าย=.side · รูปพื้นหลังปก=S01.background · โลโก้ทุกหน้า=`pmo logo <theme> <file> --deck <deck>`.
"หน้าที่มีกราฟ/ตาราง/รูป", "หน้าแรก/สุดท้าย", "หน้าสรุป" -> `pmo outline <deck>` (one line per slide: id | layout | title) and pick.
No slide given -> `pmo find <deck> "words"`. Typed with the keyboard in English mode (e.g. "kd'w,j0v'" ) -> read it as Thai Kedmanee first.
Sure (exactly one match, the new text is given, numbers are in facts.md) -> one pmo command.
Unsure -> ask ONE question with AskUserQuestion (no tool: (ก)(ข)(ค) in text), first choice = your pick ⭐, show old -> new, change nothing yet:
0 or 2+ matches · outcome asked, not text ("ดูดีขึ้น", "ให้น่าสนใจ") -> 2-3 versions · number not in facts · delete a slide / whole theme / 2+ slides.
After every change reply with the line pmo printed, e.g. `แก้หน้า 3 หัวข้อ: ยอดขาย -> ยอดขายโต 20%` (one line; more lines only if check flags something).
Wrong -> `pmo undo <deck>`. Edited in PowerPoint -> `pmo pull <deck> [file]`.
