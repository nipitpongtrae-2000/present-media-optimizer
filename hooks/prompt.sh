#!/usr/bin/env bash
# UserPromptSubmit: start a fresh "slides changed this request" list, then decode English-mode Thai (needs Python).
in=$(cat)
sid=$(printf '%s' "$in" | grep -o '"session_id" *: *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
: > "${TMPDIR:-/tmp}/pmo-slides-${sid:-x}"
here=$(dirname "$0")
for py in python3 python; do
  if "$py" -c "import sys" >/dev/null 2>&1; then
    printf '%s' "$in" | PYTHONIOENCODING=utf-8 "$py" "$here/prompt.py"
    exit 0
  fi
done
exit 0
