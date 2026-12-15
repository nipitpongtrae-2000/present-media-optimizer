---
description: Precise edit with one pmo command, no file reads
argument-hint: <deck> <what to change>
---
Edit request: $ARGUMENTS
1. If the request names the element (e.g. "S3 bullet 2"), run ONE command right away:
   text/number -> `pmo set <deck> S03.bullets[2] "..."` · chart -> `pmo set <deck> S03.chart.type line`
   whole slide / new layout -> `pmo set <deck> S03 "{layout: ..., ...}"` (check fields: `pmo layouts <name>`)
   new slide -> `pmo insert` · remove -> `pmo delete` · colour/font -> `pmo theme-set`
2. If it does not, run `pmo outline <deck>` (or `pmo get`) once, then the command. Ask one question with choices only if still ambiguous.
3. A new number must exist in facts.md; if check flags it, ask the owner for the source.
4. Reply in Thai in one line: old -> new, and the check result.
