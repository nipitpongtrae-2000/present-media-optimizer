# Present Media Optimizer
PowerPoint decks made with AI, cheap on tokens, edited precisely. Talk to the owner in Thai.

## Rules
1. Never write slide code. A slide is `decks/<deck>/slides/Sxx.yaml` (layout + text); `pmo` renders the .pptx.
2. Small edits = ONE command, no file reads, no subagent:
   `python -m pmo set <deck> S03.bullets[2] "new text"` (also `.title`, `.chart.type`, `.left.bullets[1]`, `S03` = whole slide)
   `python -m pmo insert <deck> S07 "{layout: bullets, title: ..., bullets: [...]}"` · `python -m pmo delete <deck> S05`
   `python -m pmo theme-set <theme> colors.primary 047857 --deck <deck>`
   Each prints one line + check result, rebuilds, and writes CHANGELOG.md itself.
3. Read the smallest thing: `pmo outline <deck>` (1 line/slide) or `pmo get <deck> S03.title`. Never open all slides.
   Never read `refs/`; read `facts.md` (written once by the researcher).
4. All state lives in the deck folder, so a fresh session can continue any time. Suggest `/clear` after a deck is built.
5. Subagents only for bulk work: `researcher` (refs -> facts.md), `writer` (draft many slides),
   `designer` (new/imported theme). Hand over paths, get one line back.

## Deck folder
brief.md (wizard answers, `theme:`) · refs/ · facts.md (F1.. with source) · outline.md (Sxx | layout | message)
· slides/Sxx.yaml · CHANGELOG.md · build/<deck>.pptx

## Commands
`/new-deck` wizard · `/edit <deck> <what>` · `/build <deck>` ·
`pmo new|outline|get|set|insert|delete|build|check|preview|layouts|themes|import-theme|theme-set` (`python -m pmo -h`)
