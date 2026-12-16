---
description: Render the deck to .pptx and run QA checks
argument-hint: <deck>
---
1. `pmo build $ARGUMENTS`
2. `pmo check $ARGUMENTS`
3. If check reports problems, delegate to `qa` only for the flagged slides, then route fixes
   (text -> writer, look -> designer). Do not re-check slides that passed.
4. Tell the user: output path, number of slides, any open issues.
