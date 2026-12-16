#!/usr/bin/env bash
# PreToolUse guard: existing slide YAML is changed only through pmo commands, so the number and
# multi-place checks in `pmo set` / `pmo replace` can't be skipped. New slide files (making a deck) are allowed.
in=$(cat)
tool=$(printf '%s' "$in" | grep -o '"tool_name" *: *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
SLIDE='decks(/|\\\\)+[^"]*(/|\\\\)+slides(/|\\\\)+S[0-9]+\.ya?ml'
MSG='Blocked: change slides only with pmo (pmo set <deck> S06.table.rows[3][2] "1.6", pmo replace <deck> "old" "new", pmo insert/delete). pmo checks numbers against facts.md and word swaps in 2+ places; when it prints NOT CHANGED, ask the user, then rerun with --ok / --all. Whole slide: pmo set <deck> S03 "{layout: ..., ...}".'
case "$tool" in
  Edit|MultiEdit|Write)
    path=$(printf '%s' "$in" | grep -o '"file_path" *: *"[^"]*"' | head -1 | sed 's/^"file_path" *: *"//; s/"$//; s/\\\\/\//g')
    if printf '%s' "$path" | grep -Eq 'decks/+.*/+slides/+S[0-9]+\.ya?ml$'; then
      if [ "$tool" != "Write" ] || [ -e "$path" ]; then
        echo "$MSG" >&2
        exit 2
      fi
    fi
    ;;
  Bash)
    cmd=$(printf '%s' "$in" | grep -o '"command" *: *"\([^"\\]\|\\.\)*"' | head -1)
    # one request may change one slide; a second slide means: list the plan and ask (rerun with --multi once confirmed)
    if printf '%s' "$cmd" | grep -Eq '(pmo|run_pmo\.py)[^|;&]* set ' && ! printf '%s' "$cmd" | grep -q -- '--multi'; then
      sid=$(printf '%s' "$in" | grep -o '"session_id" *: *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
      st="${TMPDIR:-/tmp}/pmo-slides-${sid:-x}"
      new=$(printf '%s' "$cmd" | grep -oE ' set +[^ ]+ +\\?"?S[0-9]+' | grep -oE 'S[0-9]+$' | sed 's/^S0*/S/')
      all=$( { cat "$st" 2>/dev/null; printf '%s\n' $new; } | grep . | sort -u)
      if [ "$(printf '%s\n' "$all" | grep -c .)" -gt 1 ]; then
        echo "Blocked: this request would change 2+ slides ($(echo $all)). First run pmo undo <deck> for each change already made in this request, then ask the user, listing every planned change (old -> new). After they confirm, rerun with --multi." >&2
        exit 2
      fi
      printf '%s\n' $new >> "$st"
    fi
    if printf '%s' "$cmd" | grep -Eq "$SLIDE" && printf '%s' "$cmd" | grep -Eq 'sed +-i|perl +-[a-z]*i|>|tee |python|open\(|mv |cp |rm '; then
      echo "$MSG" >&2
      exit 2
    fi
    ;;
esac
exit 0
