---
description: Export a finished deck as PowerPoint, Google Slides and/or HTML (the owner picks)
argument-hint: <deck> [pptx|gslides|html]
---
Talk Thai. Deck = first word of $ARGUMENTS. If no format was given, ONE AskUserQuestion (multiSelect: true):
"ส่งออกเป็นแบบไหน" -> PowerPoint (.pptx) ⭐ / Google Slides (เข้า Google Drive ของคุณ) / HTML (เปิดในเบราว์เซอร์).
No AskUserQuestion: (ก) PowerPoint ⭐ (ข) Google Slides (ค) HTML, several letters allowed.

- PowerPoint: `pmo export <deck> pptx` -> give the path of build/<deck>.pptx.
- HTML: `pmo export <deck> html` -> build/<deck>.html (one file, works offline except the web font; "นำเสนอ" button = full screen, arrow keys).
- Google Slides: `pmo export <deck> gslides`, then upload build/<deck>.pptx with the Google Drive connector
  (`create_file`, title = deck title, contentMimeType
  application/vnd.openxmlformats-officedocument.presentationml.presentation; Drive converts it to Google Slides).
  Verify with `read_file_content` (all slides there), give the link, and write `gslides: <link>` in brief.md.
  Exporting again makes a NEW Slides file (Drive can't replace the content): say so and give the new link.
  No Google Drive connector: tell the owner to connect Google Drive, or upload the .pptx at drive.google.com
  (New > File upload > Open with Google Slides).
  Google Slides has no Leelawadee UI and never shrinks text: if text looks off there, offer
  `pmo theme-set <theme> fonts.body "Noto Sans Thai" --deck <deck>` (and fonts.heading) before exporting.
