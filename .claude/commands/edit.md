---
description: Precise edit with one pmo command, no file reads
argument-hint: <deck> <what to change>
---
Edit request: $ARGUMENTS
1. Address known ("S3 bullet 2") -> one command: `pmo set` / `insert` / `delete` / `theme-set`.
   Address unknown -> `pmo find <deck> "words from the slide"` first (or `pmo outline`).
   Several matches -> ask one question with choices.
2. A new number must be in facts.md; if check flags it, ask for its source.
3. Owner says it is wrong -> `pmo undo <deck>`.
4. Reply in Thai in one line: old -> new, and the check result.
