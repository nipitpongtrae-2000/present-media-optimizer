---
description: Show the deck as a live preview (Artifact or HTML file) to review and comment before export
argument-hint: <deck>
---
`pmo html <deck>` writes build/<deck>.html from the same YAML as the .pptx (every pmo edit rebuilds it).
- If you have an artifact publish tool (e.g. claude.ai artifacts): publish build/<deck>.html as an Artifact the
  first time and write `preview: <slug>` in brief.md; after edits republish the SAME slug (new version, same link).
  Comments on the Artifact name a slide (S03 label above each slide) -> handle them like /pmo:edit requests.
- Else: tell the user to open build/<deck>.html in a browser and reload after each change.
When the user is happy -> /pmo:export.
