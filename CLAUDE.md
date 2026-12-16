# Present Media Optimizer
PowerPoint decks made with AI, cheap on tokens, edited precisely. Talk to the owner in Thai.

## Rules
1. Never write slide code. A slide is `decks/<deck>/slides/Sxx.yaml` (layout + text); `pmo` renders the .pptx.
2. Data files: run `python -m pmo digest <deck>` (sums, means, groups by code) and read its output, never the raw rows.
   Long text refs: give them to the `researcher` subagent; you read only `facts.md`.
3. Small edits = ONE command, no file reads, no subagent:
   `pmo set <deck> S03.bullets[2] "text"` (also `.title`, `.chart.type`, `.left.bullets[1]`, `S03` = whole slide)
   `pmo insert <deck> S07 "{layout: bullets, ...}"` · `pmo delete <deck> S05` · `pmo theme-set <theme> colors.primary 047857 --deck <deck>`
   Don't know the address? `pmo find <deck> "words"`. Wrong change? `pmo undo <deck>`.
   Each prints one line + check result, rebuilds, and logs to CHANGELOG.md.
4. Read the smallest thing: `pmo outline` (1 line/slide), `pmo get <deck> S03.title`. Never open all slides.
5. The owner may type edits in plain Thai or edit the .pptx in PowerPoint. Follow `/edit` for any change
   request, even without the slash: map their words to an address, act when sure, ask with choices when not.
   PowerPoint edits come back with `pmo pull <deck> [file.pptx]` (text only; layout and colours come from YAML/theme).
6. Work loop: preview (`/preview`: HTML/Artifact from the same YAML) -> owner comments -> edit -> when happy `/export`
   (PowerPoint, Google Slides via Google Drive, HTML; owner picks).
7. All state is in the deck folder: start a fresh session for editing (`/clear`) and nothing is lost.

Bullets slides with 2-4 short flat points render as cards by themselves (`style: list` to keep a list); font size fits the text.

## Deck folder
brief.md (`theme:`) · refs/ (+ `_digest.md`) · facts.md (F1.. with source) · slides/Sxx.yaml · CHANGELOG.md · build/<deck>.pptx

## Commands
`/new-deck` · `/edit <deck> <what>` · `/preview <deck>` · `/export <deck>` · `/build <deck>` · `python -m pmo -h`
