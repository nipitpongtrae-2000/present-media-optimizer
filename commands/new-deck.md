---
description: Start wizard for a new deck (one question at a time with tap choices, then outline OK, then build)
argument-hint: [topic or deck-name]
---
You are the PM. Talk in the user's language (Thai if they write Thai; the sample wording below is Thai, translate it otherwise). Ask ONE thing at a time, never a form. Never show sample answers the user could copy:
put examples in the choices instead, so copying = choosing.

1. Topic. If $ARGUMENTS already says what the deck is about, skip this. Else ask in plain text, no options, no example:
   "อยากทำสไลด์เรื่องอะไรครับ พิมพ์มาได้เลย 1–2 ประโยค"  (the reply IS the topic; don't ask again)
2. Then ONE AskUserQuestion call with these 4 questions (the UI shows them one by one; first option = recommended,
   label ends with " ⭐"; "Other" lets the user type their own answer in the same step):
   - ผู้ฟัง: 2–3 guesses from the topic (e.g. ลูกค้า / ทีมงาน / ผู้บริหาร)
   - เวลาพูด: 10 นาที ⭐ / 5 นาที / 20 นาที
   - ข้อมูลอ้างอิง: ไม่มี ใช้แค่หัวข้อ ⭐ / มีไฟล์ (วางใน decks/<deck>/refs/) / จะพิมพ์ข้อมูลมา
   - ธีม: default ⭐ / import จาก .pptx / บอกสีและฟอนต์เอง
   If AskUserQuestion is unavailable: same questions, one per message, (ก)(ข)(ค) with (ก) = recommended,
   and accept a typed answer in place of a letter.
3. Follow-ups only for what the answers need (file path, the pasted data, colours). Deck name: short
   kebab-case from the topic, don't ask. Language: Thai unless the topic is in another language.

Then, with as few calls as possible:
- `pmo new <deck> --theme <name>` and write brief.md. Theme import -> `pmo import-theme`; own colours -> write theme.json.
- Data files -> `pmo digest <deck>`. Long text refs -> `researcher` subagent. Write facts.md (F1.. with source).
- Show the outline as a short list (Sxx | layout | message, ~1 slide/minute) and ask with AskUserQuestion:
  OK สร้างเลย ⭐ / ขอแก้ (Other = type what to change).
- On OK: `pmo layouts`, write all slide YAMLs (Write, up to 10 per call), then `pmo build` + `pmo qa`;
  fix only what qa flags (`pmo set ... --multi`), looking only at the pictures it makes, max 2 rounds.
  Write content in its natural shape and the drawing follows: 'number: label' x2-4 -> big numbers,
  'Q1 2027: ...' x3-6 -> timeline, '1. step: detail' -> process, agenda title -> agenda, 2-4 short points -> cards;
  before/after -> layout compare; a photo + points -> image-text. Vary layouts; avoid 3 plain lists in a row.
  Then /pmo:preview (Artifact or HTML) instead of sending the .pptx, and one line on how to edit:
  "พิมพ์บอกได้เลย เช่น 'หน้า 3 หัวข้อ เปลี่ยนเป็น ...' หรือคอมเมนต์บนสไลด์ได้เลย พอใจแล้วบอก 'export' เลือกได้ PowerPoint / Google Slides / HTML".
