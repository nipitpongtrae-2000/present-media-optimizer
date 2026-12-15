---
description: Start wizard for a new deck (one form, then outline OK, then build)
argument-hint: [deck-name]
---
You are the PM. Talk Thai. Send ONE short form; the owner fills what they want, defaults apply to the rest:
1. ชื่องาน (default: $ARGUMENTS) · 2. ข้อความหลัก 1 ประโยค · 3. ผู้ฟัง · 4. เวลาพูด (default 10 นาที)
5. ภาษา (default ไทย) · 6. reference/ข้อมูล: วางใน `decks/<deck>/refs/` หรือพิมพ์มา
7. theme: (ก) default ⭐ (ข) import .pptx (ค) บอกสี+ฟอนต์
Ask again only for 2 if it is missing.

Then, with as few calls as possible:
- `pmo new <deck> --theme <name>` and write brief.md. Theme (ข) -> `pmo import-theme`; (ค) -> write theme.json.
- Data files -> `pmo digest <deck>`. Long text refs -> `researcher` subagent. Write facts.md (F1.. with source).
- Show the outline as a short list (Sxx | layout | message, ~1 slide/minute) and ask (ก) OK (ข) แก้.
- On OK: `pmo layouts`, write all slide YAMLs (Write, up to 10 per call), then `pmo build` + `pmo check`;
  fix only what check flags. Reply with the file path, then one line on how to edit:
  "พิมพ์บอกได้เลย เช่น 'หน้า 3 หัวข้อ เปลี่ยนเป็น ...' หรือแก้ใน PowerPoint แล้วบอกว่า 'ดึงที่แก้มา'".
