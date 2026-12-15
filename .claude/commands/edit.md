---
description: Precise edit of one slide element, then rebuild and check only that slide
argument-hint: <deck> <Sxx.element> <what to change>
---
Edit request: $ARGUMENTS

1. Resolve the address. "S3 bullet 2" = `S03.bullets[2]`. If the owner described the slide
   instead of giving an id, run `python -m pmo outline <deck>` to find it (do not open all slides).
   If still ambiguous, ask one question with choices.
2. Route: text -> `writer`; layout/color/font -> `designer`; new data -> `researcher` first.
   Pass only: deck path, address, requested change.
3. `python -m pmo build <deck>` then `python -m pmo check <deck> Sxx`.
4. Reply in Thai in one or two lines: what changed (old -> new) and the check result.
