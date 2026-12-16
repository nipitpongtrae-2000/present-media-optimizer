# Present Media Optimizer (pmo)

ทำสไลด์ด้วย Claude Code แบบประหยัด token แก้ได้ตรงจุด แล้ว export เป็น PowerPoint, Google Slides หรือ HTML
Make slide decks with Claude Code for fewer tokens, edit them precisely, export to PowerPoint, Google Slides or HTML.
[English below](#english)

---

## ภาษาไทย

### ติดตั้ง (ครั้งเดียว)
ต้องมี [Claude Code](https://claude.com/claude-code) และ Python 3.9 ขึ้นไป

ใน Claude Code พิมพ์:
```
/plugin install pmo --marketplace nipitpongtrae-2000/present-media-optimizer
```
ถ้า Claude Code รุ่นเก่ากว่า ใช้ 2 บรรทัดนี้แทน:
```
/plugin marketplace add nipitpongtrae-2000/present-media-optimizer
/plugin install pmo@present-media-optimizer
```
หรือจาก terminal: `claude plugin marketplace add nipitpongtrae-2000/present-media-optimizer` แล้ว `claude plugin install pmo@present-media-optimizer`

ครั้งแรกที่ใช้ คำสั่ง `pmo` จะติดตั้งไลบรารี Python (python-pptx ฯลฯ) ไว้ที่ `~/.pmo/venv` ให้เอง ใช้เวลาไม่ถึงนาที ครั้งต่อไปไม่ต้องรอ

### เริ่มโปรเจคใหม่
ไม่ต้อง clone repo นี้ เปิดโฟลเดอร์ไหนก็ได้:
```bash
mkdir my-slides && cd my-slides
claude
```
แล้วพิมพ์ `/pmo:new-deck` หรือพิมพ์ธรรมดาว่า "ทำสไลด์แนะนำบริษัทให้หน่อย" ก็ได้
Claude จะถามทีละข้อ (ผู้ฟัง เวลาพูด ข้อมูลอ้างอิง ธีม) ให้กดเลือก แล้วสร้างงานไว้ใน `decks/<ชื่องาน>/` ของโฟลเดอร์นั้น

| คำสั่ง | ทำอะไร |
|---|---|
| `/pmo:new-deck` | wizard สร้างสไลด์ใหม่ |
| `/pmo:edit <deck> <สิ่งที่อยากแก้>` | แก้ตามคำพูด ถ้าไม่แน่ใจจะถามก่อน |
| `/pmo:preview <deck>` | ดูตัวอย่าง (Artifact บน claude.ai หรือไฟล์ HTML) |
| `/pmo:export <deck>` | ส่งออก PowerPoint / Google Slides / HTML |
| `/pmo:build <deck>` | สร้าง .pptx + ตรวจอัตโนมัติ |

### แก้สไลด์แบบง่าย
พิมพ์บอกเป็นภาษาพูด ไม่ต้องจำคำสั่ง เช่น
- "หน้า 3 หัวข้อ เปลี่ยนเป็น ยอดขายโตทุกไตรมาส"
- "เปลี่ยนกราฟหน้า 3 เป็นกราฟเส้น" · "เพิ่มหน้าสรุปก่อนหน้าสุดท้าย" · "เปลี่ยนสีหลักเป็นสีเขียว"
- "คำว่า 'หน้าร้าน' เปลี่ยนเป็น 'สาขา'" (ไม่ต้องบอกเลขหน้าก็ได้)
- แก้ข้อความใน PowerPoint ตรงๆ แล้วบอกว่า "ดึงที่แก้มา" ข้อความจะกลับเข้าไฟล์สไลด์
- แก้ผิด บอกว่า "ย้อนกลับ"

ถ้าไม่แน่ใจ (เจอหลายที่, ขอแค่ "ทำให้ดูดีขึ้น", ตัวเลขใหม่ที่ไม่มีที่มา, ลบหน้า) Claude จะให้เลือกก่อนแก้

### ทำไมประหยัด token
- **AI ไม่เขียนโค้ดสไลด์** หนึ่งหน้าคือไฟล์ YAML สั้นๆ (layout + ข้อความ) แล้ว `pmo` สร้าง .pptx / HTML ให้
- **แก้ 1 จุด = 1 คำสั่ง** เช่น `pmo set my-deck S03.title "..."` ไม่ต้องเปิดไฟล์ ไม่ต้องสร้างใหม่ทั้งชุด
- **ข้อมูล CSV สรุปด้วยโค้ด** (`pmo digest`) AI อ่านแค่ผลสรุป ไม่อ่านทุกแถว
- **ตรวจด้วยสคริปต์ก่อน** (`pmo check`) ข้อความล้นกรอบ, ตัวเลขที่ไม่มีใน `facts.md`
- ผลจำลอง: แก้งาน ~1,900 token/ครั้ง เทียบกับ ~14,800 เมื่อให้แชทสร้างใหม่ (ดู `bench/`; เป็นค่าประมาณ ไม่รวม system prompt ของ Claude Code)

### ไฟล์ในโปรเจคของคุณ
```
decks/<deck>/brief.md      เป้าหมาย ผู้ฟัง ธีม
decks/<deck>/refs/         ไฟล์อ้างอิง/ข้อมูล (CSV ฯลฯ)
decks/<deck>/facts.md      ข้อเท็จจริงที่ใช้ (F1, F2 ... พร้อมที่มา)
decks/<deck>/slides/S01.yaml ...  หนึ่งไฟล์ต่อหน้า
decks/<deck>/export/       ไฟล์ที่ส่งออก ชื่อเดียวต่อรูปแบบ เขียนทับ (ของเก่า 3 ชุดล่าสุดอยู่ใน export/archive/)
themes/<name>/theme.json   ธีมที่ import จาก .pptx ของบริษัท หรือที่แก้เอง
```
Layout ที่มี: cover, section, bullets, two-col, compare (เปรียบเทียบ), timeline, process (ขั้นตอน), stats (ตัวเลขเด่นหลายตัว), agenda (วาระ), image, image-text, chart (bar/column/line/pie), table, big-number, quote, closing

**เลือกหน้าตาให้เองจากเนื้อหา:** หน้า bullets ที่เขียนเป็น "ตัวเลข: คำอธิบาย" 2–4 ข้อ จะกลายเป็นตัวเลขเด่น, "Q1 2027: ..." 3–6 ข้อ เป็นไทม์ไลน์, "1. ขั้นตอน: รายละเอียด" เป็นขั้นตอนมีลูกศร, หัวข้อ "วาระวันนี้" เป็นรายการวาระ, 2–4 ข้อสั้นเป็นการ์ด ไม่ชอบแบบไหนบอกได้ เช่น "หน้า 4 ทำเป็นรายการธรรมดา"

**ไอคอนอัตโนมัติ:** การ์ดและหัวคอลัมน์ได้ไอคอนเส้นตามเนื้อหา (เว็บไซต์ → ลูกโลก, การตลาด → โทรโข่ง, ถ่ายรูป → กล้อง ฯลฯ) ไม่ต้องหารูปเอง เลือกเองได้ด้วย `icons: [camera, globe]` หรือปิดด้วย `icons: none` (ดูชื่อทั้งหมดใน `pmo/icons/`)

**ภาษาไทยไม่ขาดกลางคำ:** ขนาดตัวอักษรคำนวณจากความกว้างตัวอักษรจริงและตัดคำด้วยพจนานุกรมไทย หน้า 5–6 ขั้นตอนเรียงเป็นแถวแนวตั้งแทนคอลัมน์แคบ `pmo check` เปิดสไลด์ในเบราว์เซอร์ (Chrome/Edge ที่มีในเครื่อง) วัดข้อความจริง จับข้อความล้นกรอบ และคำที่ตกไปอยู่บรรทัดเดียว เช่น "ได้" "ขึ้น" (`--fast` = ข้ามการเปิดเบราว์เซอร์)

**ตรวจก่อนส่ง:** `pmo qa <deck>` ตรวจข้อความล้น ตัวอักษรเล็กเกิน ที่ว่างเยอะเกิน โลโก้ทับข้อความ สีจางอ่านยาก และตัวเลขที่ไม่มีที่มา แล้วทำภาพ**เฉพาะหน้าที่มีปัญหา**ให้ Claude ดูและแก้ ไม่เกิน 2 รอบ จึงไม่เปลือง token กับหน้าที่ดีอยู่แล้ว

**ทุกการแก้สรุปกลับ 1 บรรทัด** เช่น `แก้หน้า 3 หัวข้อ: ยอดขาย -> ยอดขายโต 20%` ถ้าไม่ตรงที่ต้องการ บอก "ย้อนกลับ" ได้ทันที
ระบบจะหยุดถามก่อนเมื่อ: ตัวเลขใหม่ไม่มีใน facts.md, คำที่จะเปลี่ยนอยู่หลายที่, แก้หลายหน้าพร้อมกัน หรือคำสั่งกว้างๆ อย่าง "ทำให้ดูดีขึ้น" ส่วนภาษาไทยที่พิมพ์ตอนแป้นเป็นภาษาอังกฤษ (เช่น `sohk 3`) จะถูกแปลงกลับให้เอง

### ใส่รูป
วางไฟล์รูปไว้ใน `decks/<deck>/refs/` (.jpg .png .webp .gif หรือใส่ลิงก์ https ก็ได้) แล้วพิมพ์บอก เช่น
- "เพิ่มหน้ารูป office.jpg หลังหน้า 3" → หน้ารูปเต็ม (`layout: image`) มีหัวข้อและคำบรรยาย
- "หน้า 4 ใส่รูป team.jpg ไว้ซ้าย ข้อความขวา" → `layout: image-text` (`side: right` ให้รูปไปขวา, `fit: contain` ถ้าไม่อยากให้ตัดขอบรูป)
- "ใช้ cover.jpg เป็นพื้นหลังหน้าปก" → `background:` ใช้ได้กับหน้าปก หน้าปิด และหน้าคั่นบท ตัวหนังสือเปลี่ยนเป็นสีขาวบนชั้นมืดให้อ่านง่าย
- "ใส่โลโก้ logo.png ทุกหน้า" → `pmo logo <theme> logo.png` โลโก้อยู่มุมซ้ายล่างของทุกหน้า และมุมซ้ายบนของหน้าปกกับหน้าปิด (`--pos bottom-right|top-right` เปลี่ยนตำแหน่ง, `pmo logo <theme> none` เอาออก)

รูปใหญ่จะถูกย่อเหลือด้านยาว 1920px ให้อัตโนมัติ (ไฟล์ต้นฉบับไม่ถูกแก้) .pptx และ preview จึงไม่หนัก ยังไม่รองรับ .svg ให้แปลงเป็น PNG ก่อน รูปติดไปทั้ง PowerPoint, HTML และ Google Slides
ธีมในตัว: `default`, `pitch-dark`, `mockco` (ตัวอย่างธีมที่ import จากเทมเพลต .pptx) · import ธีมบริษัท: `pmo import-theme company.pptx acme`
ตอน import ระบบดึง สี ฟอนต์ พื้นหลังจริงของ master (เทมเพลตพื้นเข้มได้ธีมเข้ม) โลโก้บน master รูปหน้าปกจาก layout "Title Slide" และจำตำแหน่งแถบ footer/โลโก้ของบริษัทไว้ ให้ `pmo check` เตือนถ้าเนื้อหาจะไปทับ สรุปผลอยู่ใน `themes/<name>/IMPORT.txt`

### ทำงานให้หลายบริษัท
ใช้ **1 โฟลเดอร์ต่อ 1 บริษัท** แล้วเปิด Claude Code ในโฟลเดอร์ของบริษัทที่จะทำ:
```
Clients/
  ABC/   decks/ (สไลด์ของ ABC)   themes/ (ธีมของ ABC)
  XYZ/   decks/ (สไลด์ของ XYZ)   themes/ (ธีมของ XYZ)
```
```bash
cd Clients/ABC && claude      # ทำงาน ABC เห็นแค่ข้อมูลและธีมของ ABC
```
`pmo` ใช้ `decks/` กับ `themes/` ของโฟลเดอร์ที่เปิดอยู่เท่านั้น ไม่ไปค้นโฟลเดอร์แม่หรือโฟลเดอร์บริษัทอื่น
(ยกเว้นตอนอยู่ข้างใน `decks/` เช่น `decks/abc-q3/refs` จะใช้โฟลเดอร์ที่ถือ `decks/` นั้น) ถ้าตั้งตัวแปร `PMO_HOME` ไว้ จะใช้โฟลเดอร์นั้นแทน ควรตั้งเป็นโฟลเดอร์ของบริษัทเดียว

### Google Slides
`/pmo:export` แล้วเลือก Google Slides: Claude อัปโหลดเข้า Google Drive ของคุณผ่าน Google Drive connector (ต้องเชื่อม connector ใน Claude ก่อน)
ถ้าไม่มี connector ให้อัปโหลด `.pptx` ที่ drive.google.com แล้วเปิดด้วย Google Slides ฟอนต์ไทยจะถูกเปลี่ยนเป็นฟอนต์ Google (Noto Sans Thai) ให้อัตโนมัติ
ข้อจำกัด: Google Slides ตัดบรรทัดภาษาไทยกลางคำได้ และไม่ย่อตัวอักษรให้พอดีกรอบ

### ไม่ใช้ Claude Code ก็ได้
```bash
pip install git+https://github.com/nipitpongtrae-2000/present-media-optimizer
pmo new my-deck && pmo build my-deck
```
`pmo -h` ดูคำสั่งทั้งหมด ตัวอย่าง deck ครบทุก layout: [`decks/example`](decks/example), deck จากข้อมูลจำลอง + ธีมบริษัท: [`decks/mockco-q3`](decks/mockco-q3)

---

## English

### Install (once)
Needs [Claude Code](https://claude.com/claude-code) and Python 3.9+.

In Claude Code:
```
/plugin install pmo --marketplace nipitpongtrae-2000/present-media-optimizer
```
On older Claude Code versions:
```
/plugin marketplace add nipitpongtrae-2000/present-media-optimizer
/plugin install pmo@present-media-optimizer
```
From a terminal: `claude plugin marketplace add nipitpongtrae-2000/present-media-optimizer`, then `claude plugin install pmo@present-media-optimizer`.

The first `pmo` run installs its Python libraries (python-pptx etc.) into `~/.pmo/venv` by itself. Set `PMO_DATA` to put it elsewhere.

### Start a new project
No need to clone this repo. In any folder:
```bash
mkdir my-slides && cd my-slides
claude
```
Type `/pmo:new-deck`, or just ask "make a 10-minute deck about our Q3 sales". Claude asks one question at a time
(audience, length, references, theme) and writes the deck to `decks/<name>/` in that folder.

| Command | What it does |
|---|---|
| `/pmo:new-deck` | wizard for a new deck |
| `/pmo:edit <deck> <change>` | edit from plain words; asks first when unsure |
| `/pmo:preview <deck>` | preview as a claude.ai Artifact or an HTML file |
| `/pmo:export <deck>` | export to PowerPoint / Google Slides / HTML |
| `/pmo:build <deck>` | build the .pptx and run the checks |

### Editing
Say what you want: "slide 3 title: Sales grew every quarter", "make the chart on slide 3 a line chart",
"add a summary slide before the last one", "change 'store' to 'branch' everywhere", "undo".
You can also edit text in PowerPoint and say "pull my edits": the text goes back into the slide files.

### Layouts that pick themselves
A bullets slide written as 'number: label' x2-4 becomes big numbers, 'Q1 2027: ...' x3-6 a timeline,
'1. step: detail' a process with arrows, an agenda title an agenda, 2-4 short points cards (`style:` overrides).
Also `compare` (two panels with VS). Cards and column headings get a line icon picked from their words
(`icons: [camera, globe]` chooses, `icons: none` turns off). Font sizes use real glyph widths and a Thai word list,
5-6 steps go in rows, and `pmo check` opens the slides in your Chrome/Edge to measure the real text: overflow and a word
left alone on its own line are caught (`--fast` skips the browser). `pmo import-theme` also takes the master background,
the logo on the master, the cover picture and the footer/logo areas to keep clear (`themes/<name>/IMPORT.txt`). `pmo qa <deck>` runs every check (overflow, small font, empty space, logo overlap,
low contrast, numbers not in facts) and pictures only the flagged slides for Claude to fix, max 2 rounds.
Every edit is confirmed in one plain line, e.g. `แก้หน้า 3 หัวข้อ: Sales -> Sales up 20%`.
Edits stop and ask first when a new number isn't in facts.md, a word is in 2+ places, 2+ slides would change, or the ask
is vague ("make it look better"). Thai typed with the keyboard left in English mode is decoded (`pmo th "sohk 3"` -> หน้า 3).

### Pictures
Drop pictures in `decks/<deck>/refs/` (.jpg .png .webp .gif, or an https link) and ask: "add a picture slide with office.jpg",
"slide 4: team.jpg on the left, text on the right" (`layout: image-text`, `side: right`, `fit: contain`),
"use cover.jpg as the cover background" (`background:` on cover, closing and section slides; white text on a dark veil),
"put logo.png on every slide" (`pmo logo <theme> logo.png`, `--pos bottom-right|top-right`, `none` removes it).
Big pictures are shrunk to 1920px on the long side (originals untouched). SVG isn't supported; export it as PNG.

### Why it uses fewer tokens
- Claude never writes slide code. A slide is a short YAML file (layout + text); `pmo` renders .pptx and HTML from it.
- One change is one command (`pmo set my-deck S03.title "..."`), with no file reads and no full regeneration.
- Data files are summarised by code (`pmo digest`); Claude reads the summary, not every row.
- Scripted checks first (`pmo check`): overflowing text, numbers that are not in `facts.md`.
- Simulated: ~1.9k tokens per edit vs ~14.8k when a chat regenerates the deck (see `bench/`; estimates that exclude the Claude Code system prompt).

### Several client companies
Use **one folder per company** and start Claude Code in the folder of the company you're working on:
```
Clients/
  ABC/   decks/  themes/
  XYZ/   decks/  themes/
```
`cd Clients/ABC && claude` sees only ABC's decks, data and themes. `pmo` uses the `decks/` and `themes/` of the
current folder only and never searches parent or sibling folders (the one exception: inside a `decks/` tree, such as
`decks/abc-q3/refs`, it uses the folder that holds that `decks/`). `PMO_HOME`, if set, wins; point it at one company.

### Without Claude Code
```bash
pip install git+https://github.com/nipitpongtrae-2000/present-media-optimizer
pmo new my-deck && pmo build my-deck
```
`pmo -h` lists every command. Examples: [`decks/example`](decks/example) (every layout) and
[`decks/mockco-q3`](decks/mockco-q3) (mock CSV data + a theme imported from a company .pptx template).

### Notes
- The UI wording of the wizard is Thai-first; Claude answers in the language you write in.
- Google Slides export uploads to your own Google Drive through Claude's Google Drive connector.
  Google Slides may break Thai lines mid-word and never shrinks text to fit.
- Development: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
