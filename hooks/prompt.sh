#!/usr/bin/env bash
# UserPromptSubmit: start a fresh "slides changed this request" list, then decode English-mode Thai (needs Python).
in=$(cat)
sid=$(printf '%s' "$in" | grep -o '"session_id" *: *"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
: > "${TMPDIR:-/tmp}/pmo-slides-${sid:-x}"
here=$(dirname "$0")
# pmo's own venv first, then system Python; on Windows python/python3 are often Store stubs, so also try py.
venv="${PMO_DATA:-$HOME/.pmo}/venv"
for py in "$venv/bin/python" "$venv/Scripts/python.exe" python3 python py; do
  if "$py" -c "import sys; assert sys.version_info >= (3, 8)" >/dev/null 2>&1; then
    printf '%s' "$in" | PYTHONIOENCODING=utf-8 "$py" "$here/prompt.py"
    exit 0
  fi
done
exit 0
