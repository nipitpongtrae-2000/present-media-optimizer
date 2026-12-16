---
description: Export a finished deck as PowerPoint, Google Slides and/or HTML (the owner picks)
argument-hint: <deck> [pptx|gslides|html]
---
Talk Thai. Deck = first word of $ARGUMENTS. If no format was given, ONE AskUserQuestion (multiSelect: true):
"ส่งออกเป็นแบบไหน" -> PowerPoint (.pptx) ⭐ / Google Slides (เข้า Google Drive ของคุณ) / HTML (เปิดในเบราว์เซอร์).
No AskUserQuestion: (ก) PowerPoint ⭐ (ข) Google Slides (ค) HTML, several letters allowed.

Files: ONE name per format in decks/<deck>/export/ (<deck>.pptx, <deck>.html), overwritten each export; the
previous one moves to export/archive/ and only the newest 3 stay there. Never make v2/v3/final copies.

- PowerPoint: `pmo export <deck> pptx` -> give the path of export/<deck>.pptx.
- HTML: `pmo export <deck> html` -> export/<deck>.html (one file, works offline except the web font; "นำเสนอ" button = full screen, arrow keys).
- Google Slides: `pmo export <deck> gslides`, then upload build/<deck>.pptx with the Google Drive connector
  (`create_file`, title = deck title, contentMimeType
  application/vnd.openxmlformats-officedocument.presentationml.presentation; Drive converts it to Google Slides).
  upload export/<deck>.pptx. Verify with `read_file_content` (all slides there) and give the link.
  brief.md keeps the exports as lines `gslides: <date> <link>` (newest first). Drive can't replace a file's
  content, so each export is a new file: keep the newest 3 lines; for each older one, `trash_file` it with the
  Drive connector (check canTrash first; Drive only lets the connector trash files it made) and delete its line.
  Tell the owner which old export went to Drive's trash (restorable there for 30 days).
  No Google Drive connector: tell the owner to connect Google Drive, or upload the .pptx at drive.google.com
  (New > File upload > Open with Google Slides).
  Google Slides has no Leelawadee UI and never shrinks text: if text looks off there, offer
  `pmo theme-set <theme> fonts.body "Noto Sans Thai" --deck <deck>` (and fonts.heading) before exporting.
