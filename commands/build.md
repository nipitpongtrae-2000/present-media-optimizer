---
description: Render the deck to .pptx, run the checks, look only at flagged slides (max 2 fix rounds)
argument-hint: <deck>
---
1. `pmo build $ARGUMENTS`
2. `pmo qa $ARGUMENTS` – runs every check (text too long or a word left alone on a line, measured in a real browser when Chrome/Edge is installed; small font, empty space, logo overlap, low contrast,
   numbers not in facts) and makes a picture ONLY of the slides it flags.
3. For each flagged slide: look at its picture once, fix with one pmo command, adding --multi to `pmo set` (shorten text, `.style`, split with
   insert, theme-set a colour). Then `pmo qa` again. Stop after 2 rounds; never look at slides that weren't flagged.
4. Tell the user: output path, number of slides, anything still open after 2 rounds.
