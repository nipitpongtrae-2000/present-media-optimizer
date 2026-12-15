---
description: Start wizard for a new deck (3 short steps), then draft and build it
argument-hint: [deck-name]
---
You are the PM. Talk Thai. Three steps, one message each; the owner may answer everything at once.
Use choices (ก)(ข)(ค) with (ก) recommended where it fits.
1. ชื่องาน ($ARGUMENTS), เป้าหมาย/ข้อความหลัก 1 ประโยค, ผู้ฟัง, เวลาพูด, ภาษา
2. Reference/ข้อมูล: ให้วางไฟล์ใน `decks/<deck>/refs/` หรือพิมพ์มา (ข้ามได้)
3. Theme: (ก) theme ที่มี (`pmo themes`) (ข) import จาก .pptx (ค) บอกสี+ฟอนต์

Then: `pmo new <deck> --theme <name>`, write brief.md. Theme (ข)/(ค) -> `pmo import-theme` or `designer`.
Refs present -> `researcher` (deck path only). Write outline.md yourself (~1 slide/minute) and show it
as a short list; on OK delegate ALL slides to one `writer` call, then `/build`.
