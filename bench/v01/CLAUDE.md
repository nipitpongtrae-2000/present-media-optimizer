# Present Media Optimizer

A framework for making PowerPoint (.pptx) decks with AI while spending as few tokens as possible,
and for editing them precisely. The owner writes in Thai: talk to them in Thai.

## Golden rules (token budget)
1. **Never write slide XML/HTML or python-pptx code per slide.** A slide is a short YAML file
   (`layout` + text). `python -m pmo build` renders the .pptx.
2. **Read the smallest thing that answers the question.**
   - Deck overview: `python -m pmo outline <deck>` (one line per slide). Do not open every slide.
   - One slide: open only `decks/<deck>/slides/Sxx.yaml`.
   - Facts: read `facts.md`, never the raw files in `refs/` (the Researcher summarises them once).
   - Theme: never paste theme values into prompts; slides refer to the theme by role names.
3. **Edit, don't regenerate.** Change only the element that was asked for. Never rewrite a whole
   slide, and never rebuild the outline, unless the owner asks for it.
4. **Hand off by file path, not by content.** Subagents get paths and ids, and return a one-line
   result.

## Deck folder
```
decks/<deck>/
  brief.md       # wizard answers: goal, audience, duration, theme, output
  refs/          # raw references the owner attached (read once, by Researcher only)
  facts.md       # Researcher's summary; numbered facts F1, F2 ... with source
  outline.md     # one line per slide: Sxx | layout | message
  slides/Sxx.yaml
  CHANGELOG.md   # one line per change: date | Sxx.element | what changed
  build/<deck>.pptx
```

## Addressing (precise edits)
`S03.title`, `S03.bullets[2]` (1-based), `S03.left`, `S03.chart`, `S03.notes`.
The owner may say "S03 bullet2 ..." – that means `S03.bullets[2]`.
Rendered shapes are named the same way, so the .pptx can be matched back to the YAML.

## Roles (subagents in .claude/agents)
| Role | Owns | Reads | Writes |
|---|---|---|---|
| pm (main session) | brief, outline, routing, talking to owner | brief, outline, `pmo outline` | brief.md, outline.md |
| researcher | turning refs/data into facts | refs/* (once) | facts.md |
| writer | slide text | brief, facts, outline line, one slide | slides/Sxx.yaml |
| designer | theme and layout choice | theme.json, `pmo layouts` | themes/*, `layout:` fields |
| qa | checking | one slide + facts | report only (no edits) |

## Commands
- `/new-deck` – start wizard (asks one question at a time, then scaffolds the deck)
- `/edit <deck> <Sxx.element> <change>` – precise edit loop
- `/build <deck>` – render + QA check
- `python -m pmo new <deck>` · `outline <deck>` · `build <deck>` · `check <deck> [Sxx]`
  · `layouts` · `import-theme <file.pptx> <name>` · `preview <deck> [Sxx]`

## Slide YAML schema
See `python -m pmo layouts` for every layout and its fields. Numbers in slide text should come
from facts.md; tag them with the fact id in `src:` so QA can verify them.
