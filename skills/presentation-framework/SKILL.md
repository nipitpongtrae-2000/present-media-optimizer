---
name: presentation-framework
description: Rules for making and editing slide decks with the pmo tool (decks/<deck>/slides/Sxx.yaml -> PowerPoint, HTML, Google Slides). Use whenever the user asks to make, change, preview or export slides or a presentation, or works in a decks/ folder.
---
# Present Media Optimizer
PowerPoint decks made with AI, cheap on tokens, edited precisely. Reply in the user's language.
`pmo` is on PATH (plugin `bin/`). If the shell can't find it, run `"${CLAUDE_PLUGIN_ROOT}/bin/pmo"` instead.
Decks live in `decks/` of the current project folder (made on the first `pmo new`); imported themes in `themes/`.
The first `pmo` run installs its Python libraries once (needs Python 3.9+); tell the user if it says Python is missing.

## Rules
1. Never write slide code. A slide is `decks/<deck>/slides/Sxx.yaml` (layout + text); `pmo` renders the .pptx.
2. Data files: run `pmo digest <deck>` (sums, means, groups by code) and read its output, never the raw rows.
   Long text refs: give them to the `researcher` subagent; you read only `facts.md`.
3. Small edits = ONE command, no file reads, no subagent:
   `pmo set <deck> S03.bullets[2] "text"` (also `.title`, `.chart.type`, `.left.bullets[1]`, `S03` = whole slide)
   `pmo insert <deck> S07 "{layout: bullets, ...}"` · `pmo delete <deck> S05` · `pmo theme-set <theme> colors.primary 047857 --deck <deck>`
   Swap a word everywhere: `pmo replace <deck> "old" "new"`. Don't know the address? `pmo find <deck> "words"`. Wrong change? `pmo undo <deck>`.
   Never edit Sxx.yaml by hand for an edit: the commands refuse numbers not in facts.md and word swaps in 2+ places
   (they print NOT CHANGED) so you ask the user first, then rerun with `--ok` / `--all`.
   Each prints one plain line (`แก้หน้า 3 หัวข้อ: A -> B`) + check result; repeat that line to the user, rebuilds, and logs to CHANGELOG.md.
4. Read the smallest thing: `pmo outline` (1 line/slide), `pmo get <deck> S03.title`. Never open all slides.
5. The user may type edits in plain Thai or edit the .pptx in PowerPoint. Follow `/pmo:edit` (steps in `${CLAUDE_PLUGIN_ROOT}/commands/edit.md`)
   for any change request, even without the slash. Ask first ONLY for: outcome words (ดูดีขึ้น/น่าสนใจ), a missing target or value,
   0 or 2+ matches, 2+ slides or slide delete, a number not in facts.md. A clear target + new text = act now, no question.
   Latin gibberish like "sohk 3" = Thai typed in English mode: `pmo th "<text>"` decodes it; then act on it right away, never ask
   "did you mean ...?" (start the reply with "(อ่านเป็น: ...)"). Existing slide files are changed only via pmo and facts.md is append-only: a hook blocks the rest.
   After NOT CHANGED or a 2+ slide block, stop and ask; `--all`/`--multi` only in the user's next message.
   PowerPoint edits come back with `pmo pull <deck> [file.pptx]` (default: export/<deck>.pptx, else build/) (text only; layout and colours come from YAML/theme).
6. Work loop: preview (`/pmo:preview`: HTML/Artifact from the same YAML) -> user comments -> edit -> when happy `/pmo:export`
   (PowerPoint, Google Slides via Google Drive, HTML; user picks).
7. One project folder = one company/client. Use only files in this folder's decks/ and themes/; never read or copy
   data from another folder (another client's decks, refs or themes) unless the user names it and asks for it.
8. All state is in the deck folder: start a fresh session for editing (`/clear`) and nothing is lost.

Bullets slides pick their drawing from the content (`pmo layouts bullets`): numbers -> stats, dates -> timeline,
numbered steps -> process (5-6 steps go in rows), agenda title -> agenda, 2-4 short points -> cards; `style:` overrides. Also `compare`.
Cards and two-col headings get icons from their words; `icons: [name, -, name]` picks (- = automatic), `icons: none` turns off.
A check line "'X' sits alone on its own line" means a Thai word got pushed to its own line: shorten that point by a word or two.
Font size fits the text. Quality gate: `pmo qa <deck>` pictures only flagged slides; fix, re-run, max 2 rounds.
Pictures: the user drops files in `decks/<deck>/refs/`. `image` = full picture; `image-text` = picture + bullets/text
(`side: left|right`, `fit: cover|contain`); cover/closing/section take `background:` (dark veil, white text);
`pmo logo <theme> <file>` puts a logo on every slide. Big files are shrunk and webp/gif converted automatically.
Never open picture files to read them; ask the user what a picture shows if it matters.

## Deck folder
brief.md (`theme:`) · refs/ (+ `_digest.md`) · facts.md (F1.. with source) · slides/Sxx.yaml · CHANGELOG.md · build/<deck>.pptx

## Commands
`/pmo:new-deck` · `/pmo:edit <deck> <what>` · `/pmo:preview <deck>` · `/pmo:export <deck>` · `/pmo:build <deck>` · `pmo -h`
A request without a slash ("make slides about X") = follow `${CLAUDE_PLUGIN_ROOT}/commands/new-deck.md`; "export" = `.../commands/export.md`.
