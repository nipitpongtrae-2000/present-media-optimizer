# Present Media Optimizer

Framework สำหรับทำ PowerPoint (.pptx) ด้วย Claude Code แบบประหยัด token และแก้งานได้ตรงจุด

## หลักการ
- **AI ไม่เขียนโค้ดสไลด์** สไลด์หนึ่งหน้าคือไฟล์ YAML สั้นๆ (layout + ข้อความ) แล้วสคริปต์ `pmo` สร้าง .pptx ให้
- **สไลด์แยกหน้าละไฟล์** แก้หน้าไหนก็อ่านแค่หน้านั้น
- **Reference อ่านครั้งเดียว** Researcher สรุปเป็น `facts.md` คนอื่นอ่านแค่ไฟล์สรุป
- **Theme อยู่ไฟล์เดียว** (`themes/<name>/theme.json`) import จาก .pptx ที่มีอยู่ได้
- **QA ด้วยสคริปต์ก่อน** `pmo check` ตรวจข้อความล้นกรอบ จำนวน bullet และตัวเลขที่ไม่มีใน facts.md แล้ว AI ดูเฉพาะหน้าที่ถูก flag

## ตำแหน่ง
| ตำแหน่ง | หน้าที่ |
|---|---|
| PM (session หลัก) | คุยกับคุณ, ถือ brief และ outline, ส่งงานต่อ |
| Researcher | สรุป reference/ข้อมูลเป็น facts.md ครั้งเดียว |
| Writer | เขียน/แก้ข้อความทีละหน้า |
| Designer | theme และการเลือก layout |
| QA | ตรวจ ไม่แก้เอง |

## เริ่มใช้งาน
```bash
pip install -r requirements.txt
claude            # เปิด Claude Code ในโฟลเดอร์นี้
/new-deck         # wizard ถามทีละข้อ กดเลือกคำตอบได้ หรือพิมพ์เองในขั้นเดียวกัน
```

## ขั้นตอนทำงาน (v0.6): ดูและแก้ก่อน แล้วค่อย export
1. `/new-deck` สร้างสไลด์ แล้วแสดงเป็น **preview** (Artifact บน claude.ai หรือไฟล์ `build/<deck>.html` เปิดในเบราว์เซอร์)
2. คอมเมนต์หรือพิมพ์บอกสิ่งที่อยากแก้ preview อัปเดตตามทุกครั้ง (ทั้ง HTML และ .pptx สร้างจาก YAML ชุดเดียวกัน)
3. พอใจแล้ว `/export` เลือกได้ว่าจะเอา **PowerPoint**, **Google Slides** (อัปโหลดเข้า Google Drive ของคุณผ่าน connector) หรือ **HTML**
   ด้วยคำสั่งตรง: `python -m pmo export <deck> pptx|html|gslides|all` · `python -m pmo html <deck>`
4. **ไฟล์ไม่รก:** export ได้ไฟล์ชื่อเดียวต่อรูปแบบใน `decks/<deck>/export/` เขียนทับทุกครั้ง ของเก่าย้ายไป `export/archive/`
   เก็บไว้แค่ 3 เวอร์ชันล่าสุด ส่วน Google Slides เก็บไว้ 3 ไฟล์ล่าสุด ไฟล์ที่เก่ากว่านั้นย้ายลงถังขยะของ Drive

## แก้สไลด์แบบง่าย (สำหรับผู้ใช้)
1. **พิมพ์บอกเป็นภาษาพูด** ไม่ต้องจำคำสั่ง เช่น
   - "หน้า 3 หัวข้อ เปลี่ยนเป็น ยอดขายโตทุกไตรมาส"
   - "ข้อ 2 ฝั่งซ้ายของหน้า 4 เปลี่ยนเป็น ..."
   - "เปลี่ยนกราฟหน้า 3 เป็นกราฟเส้น" · "เพิ่มหน้าสรุปก่อนหน้าสุดท้าย" · "เปลี่ยนสีหลักเป็นสีเขียว"
   - "คำว่า 'หน้าร้าน' เปลี่ยนเป็น 'สาขา'" (ไม่ต้องบอกเลขหน้าก็ได้)
2. **แก้ใน PowerPoint ตรงๆ** แก้ข้อความในไฟล์ .pptx แล้วบอก Claude ว่า "ดึงที่แก้มา" (`pmo pull`) ข้อความจะกลับเข้าไฟล์สไลด์ (ดึงกลับเฉพาะข้อความ ส่วนสีและตำแหน่งยึดตาม theme)
3. **ถ้าไม่แน่ใจ Claude จะถามก่อนแก้** เช่น หาข้อความเจอหลายที่, ขอแบบ "ทำให้ดูดีขึ้น", ตัวเลขใหม่ที่ไม่มีที่มา, ลบหน้า หรือเปลี่ยนทั้ง theme จะมีตัวเลือก (ก)(ข)(ค) ให้เลือก
4. **แก้ผิด** บอกว่า "ย้อนกลับ" (`pmo undo`)

## แก้งาน (v0.2: คำสั่งเดียว ไม่ต้องเปิดไฟล์)
```bash
python -m pmo set example "S04.left.bullets[1]" "ทั้งปี 700 ล้านบาท โตสูงสุด"
python -m pmo set example S03.chart.type line
python -m pmo insert example S06 "{layout: bullets, title: สรุป, bullets: [ก, ข]}"
python -m pmo theme-set default colors.primary 047857 --deck example
```
ทุกคำสั่ง build ใหม่ ตรวจเฉพาะหน้าที่แก้ และเขียน CHANGELOG.md ให้เอง

ค้นหาตำแหน่งจากข้อความ: `python -m pmo find example "หน้าร้าน"` · ย้อนการแก้ล่าสุด: `python -m pmo undo example`
สรุปไฟล์ข้อมูลด้วยสคริปต์ (ไม่ต้องให้ AI อ่านทุกแถว): `python -m pmo digest example`

## แก้งานผ่าน Claude
```
/edit example S04.left.bullets[1] เปลี่ยนเป็น "ทั้งปี 700 ล้านบาท เติบโตสูงสุด"
```
หรือพูดง่ายๆ ว่า "S4 bullet 1 ฝั่งซ้าย เปลี่ยนเป็น ..." ระบบจะแก้แค่ตรงนั้น บันทึกลง `CHANGELOG.md` แล้ว build + check เฉพาะหน้านั้น

## คำสั่ง
| คำสั่ง | ทำอะไร |
|---|---|
| `python -m pmo new <deck> --theme <name>` | สร้างโฟลเดอร์งานใหม่ |
| `python -m pmo outline <deck>` | ดูภาพรวม 1 บรรทัดต่อหน้า |
| `python -m pmo build <deck>` | สร้าง `decks/<deck>/build/<deck>.pptx` |
| `python -m pmo check <deck> [S03 ...]` | ตรวจแบบอัตโนมัติ |
| `python -m pmo layouts [name]` | ดู layout ทั้งหมดและช่องที่ต้องใส่ |
| `python -m pmo themes` | ดู theme ที่มี |
| `python -m pmo import-theme file.pptx <name>` | import theme จาก .pptx |
| `python -m pmo preview <deck> [S03]` | ทำรูป PNG ต่อหน้า (ต้องมี LibreOffice) |

## Layout ที่มี
cover, section, bullets, two-col, image, chart (bar/column/line/pie), table, big-number, quote, closing

**ขนาดตัวอักษรปรับเอง (v0.4):** ข้อความน้อยตัวอักษรจะใหญ่ขึ้นจนเต็มพื้นที่ (สูงสุด ~1.45 เท่า) และจัดกึ่งกลางแนวตั้ง
สไลด์ bullets ที่มี 2–4 ข้อสั้นๆ จะวาดเป็น **การ์ด** ให้อัตโนมัติ ใส่ `style: list` ถ้าอยากได้รายการธรรมดา
แก้การ์ดได้เหมือนเดิม (`pmo set <deck> S04.bullets[2] "..."` หรือแก้ใน PowerPoint แล้ว `pmo pull`)

ดูตัวอย่างครบทุกส่วนได้ที่ `decks/example/`

## ผลทดสอบ token (`bench/`)
- `python bench/cases.py` สร้าง 5 เคสตัวอย่าง (ข้อมูลจำลอง)
- `python bench/sim.py` จำลองการสร้าง + แก้ 5 รอบ เทียบ 4 วิธี (framework v0.2, v0.1, แชทสร้างใหม่ทุกรอบ, agent แก้สคริปต์) ได้ `bench/results.json` และ `bench/token_runs.csv`
- ผลโดยย่อ (v0.3): ตอนแก้ใช้ ~1,900 token/ครั้ง เทียบกับ ~14,800 (แชท) และ ~9,800 (agent); ตอนสร้าง ค่าใช้จ่ายเทียบเท่าต่ำกว่าแชท ~17% และใช้ token น้อยที่สุดในทุกเคส (สร้าง+แก้ 5 รอบ)
- ตัวเลขเป็นค่าประมาณจากจำนวนตัวอักษร (ไทย 2 ตัว/token อื่นๆ 3.5 ตัว/token) และไม่รวม system prompt ของ Claude Code
- **วัดจริง:** `python bench/live.py --cases 1-sales-review --model sonnet` รันแต่ละขั้นผ่าน `claude -p --output-format json`
  เก็บ token จริง (input, cache read/write, output) และค่าใช้จ่ายลง `bench/live_runs.csv` เทียบ framework กับ Claude Code เปล่า
  (ใช้โควตา/เงินจริง ลอง `--dry-run` ก่อน)
