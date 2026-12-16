#!/usr/bin/env bash
# PreToolUse guard: existing slide YAML is changed only through pmo commands, so the number and
# multi-place checks in `pmo set` / `pmo replace` can't be skipped. New slide files (making a deck) are allowed.
# facts.md is append-only: new facts and sources may be added, existing text can't be changed.
in=$(cat)
tool=$(printf '%s' "$in" | grep -o '"tool_name" *: *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
SLIDE='decks(/|\\\\)+[^"]*(/|\\\\)+slides(/|\\\\)+S[0-9]+\.ya?ml'
FACTS='decks(/|\\\\)+[^"]*(/|\\\\)+facts\.md'
FMSG='Blocked: facts.md is append-only (it is the source of truth that numbers are checked against). Add new lines only, with a source, and only for data the user or a reference gave. Never change a fact to match an edit; change the slides with pmo and ask the user if facts disagree.'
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
    if printf '%s' "$path" | grep -Eq 'decks/+.*/+facts\.md$' && [ -e "$path" ]; then
      if [ "$tool" != "Edit" ]; then echo "$FMSG Use Edit to append." >&2; exit 2; fi
      old=$(printf '%s' "$in" | grep -o '"old_string" *: *"\([^"\\]\|\\.\)*"' | head -1 | sed 's/^"old_string" *: *"//; s/"$//')
      new=$(printf '%s' "$in" | grep -o '"new_string" *: *"\([^"\\]\|\\.\)*"' | head -1 | sed 's/^"new_string" *: *"//; s/"$//')
      if [ -n "$old" ] && [[ "$new" != *"$old"* ]]; then echo "$FMSG" >&2; exit 2; fi
    fi
    ;;
  Bash)
    cmd=$(printf '%s' "$in" | grep -o '"command" *: *"\([^"\\]\|\\.\)*"' | head -1)
    sid=$(printf '%s' "$in" | grep -o '"session_id" *: *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
    st="${TMPDIR:-/tmp}/pmo-slides-${sid:-x}"   # emptied by prompt.sh at every new user message
    ASK='Blocked: pmo already said NOT CHANGED / asked for confirmation in this request. Stop and ask the user now (list the places or changes, old -> new); rerun only after they answer in their next message.'
    # --all / --multi are for AFTER the user answered, so not in the same request that was refused
    if printf '%s' "$cmd" | grep -Eq '(pmo|run_pmo\.py)[^|;&]* replace '; then
      if printf '%s' "$cmd" | grep -q -- '--all'; then
        if grep -qx 'replace' "$st" 2>/dev/null; then echo "$ASK" >&2; exit 2; fi
      else
        echo replace >> "$st"
      fi
    fi
    if printf '%s' "$cmd" | grep -q -- '--multi' && grep -qx 'multi' "$st" 2>/dev/null; then echo "$ASK" >&2; exit 2; fi
    # one request may change one slide; a second slide means: list the plan and ask (rerun with --multi once confirmed)
    if printf '%s' "$cmd" | grep -Eq '(pmo|run_pmo\.py)[^|;&]* set ' && ! printf '%s' "$cmd" | grep -q -- '--multi'; then
      new=$(printf '%s' "$cmd" | grep -oE ' set +[^ ]+ +\\?"?S[0-9]+' | grep -oE 'S[0-9]+$' | sed 's/^S0*/S/')
      all=$( { grep '^S' "$st" 2>/dev/null; printf '%s\n' $new; } | grep . | sort -u)
      if [ "$(printf '%s\n' "$all" | grep -c .)" -gt 1 ]; then
        echo multi >> "$st"
        echo "Blocked: this request would change 2+ slides ($(echo $all)). First run pmo undo <deck> for each change already made in this request, then ask the user, listing every planned change (old -> new). After they confirm, rerun with --multi." >&2
        exit 2
      fi
      printf '%s\n' $new >> "$st"
    fi
    if printf '%s' "$cmd" | grep -Eq "$FACTS" && printf '%s' "$cmd" | grep -Eq 'sed +-i|perl +-[a-z]*i|[^>]>[^>]|tee |open\(|mv |cp |rm '; then
      echo "$FMSG" >&2
      exit 2
    fi
    if printf '%s' "$cmd" | grep -Eq "$SLIDE" && printf '%s' "$cmd" | grep -Eq 'sed +-i|perl +-[a-z]*i|>|tee |python|open\(|mv |cp |rm '; then
      echo "$MSG" >&2
      exit 2
    fi
    ;;
esac
exit 0
