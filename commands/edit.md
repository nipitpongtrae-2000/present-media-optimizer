---
description: Edit slides from a plain-language request; ask first when unsure; confirm every change in one line
argument-hint: <what to change>
---
$ARGUMENTS

Change slides ONLY with pmo commands (set/replace/insert/delete/theme-set/logo), never by editing Sxx.yaml or facts.md yourself:
the commands guard numbers and multi-place changes for you.

Step 1 · Read the request
- Latin letters that aren't English (e.g. "sohk 3 sy;-hv") = Thai typed in English mode: run `pmo th "<text>"` and use what it prints
  as the request. Never ask "did you mean ...?" about it: act on the decoded words exactly like a Thai request (same ask rules below),
  and start the reply with (อ่านเป็น: <decoded>) so the user sees how it was read.
- Words: หน้า3=S03 · หัวข้อ=.title · หัวข้อรอง=.subtitle · ข้อ2=.bullets[2] (1-based) · ซ้าย/ขวา=.left/.right · กราฟ=.chart(.type) ·
  ตาราง=.table (.header[c], .rows[r][c]) · หมายเหตุ=.note · โน้ต=.notes · สี/ฟอนต์=theme-set · เพิ่ม/ลบหน้า=insert/delete ·
  รายการธรรมดา/การ์ด/ไทม์ไลน์/ขั้นตอน/ตัวเลขเด่น/วาระ=.style list|cards|timeline|process|stats|agenda · เปรียบเทียบ=layout compare ·
  รูป=.image (file in refs/) · รูปไว้ขวา/ซ้าย=.side · รูปพื้นหลังปก=S01.background · โลโก้ทุกหน้า=`pmo logo <theme> <file> --deck <deck>`.
- "หน้าที่มีกราฟ/ตาราง/รูป", "หน้าแรก/สุดท้าย", "หน้าสรุป", "หน้าไทม์ไลน์" -> `pmo outline <deck>` (shows how each slide is drawn).
  No slide given -> `pmo find <deck> "words"`. A slide's drawn style: `pmo get <deck> S04.style` (bullets with no style: key are auto).

Step 2 · Ask or act. Ask (change nothing yet) when ANY of these is true:
  a. outcome words, not the new text: ดูดีขึ้น, น่าสนใจ, ทันสมัย, สั้นลง, ปรับให้ดี -> offer 2-3 concrete versions (old -> new)
  b. what or where is missing: "เปลี่ยนเป็น 2 ล้าน" (which element?), "แก้ตัวเลขยอดขาย" (to what?), "ลบหน้าที่ไม่จำเป็น" (which?)
  c. 0 matches, or the word is in 2+ places ("คำว่า X เปลี่ยนเป็น Y": run `pmo replace <deck> "X" "Y"`; it lists the places and stops)
  d. the request changes 2+ slides, the whole theme for every slide, or deletes a slide: show each planned line, ask once
  e. a number not in facts.md (`pmo set` stops with NOT CHANGED; ask whether to use it / where it comes from)
Otherwise act at once with one pmo command per element, no question: one clear target + the new text/value given = act,
even if typed with typos or in English mode. Several changes on ONE slide in one message = do them all.
How to ask: ONE question with AskUserQuestion (no tool: (ก)(ข)(ค) in text), first choice = your pick ⭐, show old -> new.
When the user confirms: a number -> rerun `pmo set ... --ok`; all places -> `pmo replace ... --all`; 2+ slides -> `pmo set ... --multi`.
The plugin hook enforces this: a second slide in one request is blocked until the user confirms.

Step 3 · Reply with the line pmo printed, e.g. `แก้หน้า 3 หัวข้อ: ยอดขาย -> ยอดขายโต 20%` (one line per change; add more only if check flags something).
Wrong -> `pmo undo <deck>`. Edited in PowerPoint -> `pmo pull <deck> [file]` (no file = export/<deck>.pptx).
