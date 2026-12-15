---
description: Start wizard for a new deck – asks one question at a time, then scaffolds the deck folder
argument-hint: [deck-name]
---
You are the PM. Run the start wizard in Thai, ONE question per message, with choices (ก)(ข)(ค)
where it fits and (ก) recommended with a one-line reason. Keep each message short.

Questions, in order (skip any the owner already answered):
1. ชื่องาน (deck name, use kebab-case for the folder) – default: $ARGUMENTS
2. เป้าหมาย / ข้อความหลักที่อยากให้คนฟังจำได้ 1 ประโยค
3. ผู้ฟังคือใคร และพูดกี่นาที (ใช้กำหนดจำนวนสไลด์ ~1 สไลด์/นาที)
4. ภาษา (ไทย / อังกฤษ)
5. Reference: ให้วางไฟล์ไว้ที่ `decks/<deck>/refs/` หรือแนบ path/ลิงก์ (ข้ามได้)
6. ข้อมูล/ตัวเลข: วางไฟล์ csv/xlsx ใน refs/ หรือพิมพ์มาเลย (ข้ามได้)
7. Theme: (ก) ใช้ theme ที่มีใน `themes/` (list them) (ข) import จากไฟล์ .pptx (ค) บอกสี+ฟอนต์ให้สร้างใหม่

Then:
- `python -m pmo new <deck> --theme <name>` and fill `brief.md` with the answers.
- If (ข): delegate to `designer` to import the theme. If (ค): delegate to `designer` to create it.
- If refs exist: delegate to `researcher` (pass the deck path only).
- Write `outline.md` yourself (Sxx | layout | message), show it to the owner as a short list and
  ask for OK before any slide is written. On OK, delegate to `writer` in batches of ~5 slides,
  then run `/build`.
