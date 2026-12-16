"""UserPromptSubmit: if the message is Thai typed with the keyboard in English mode, hand Claude the decoded text."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pmo.kedmanee import decode, looks_mistyped  # noqa: E402

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)
text = (data.get("prompt") or "").strip()
cmd = ""
if text.startswith("/"):
    cmd, _, text = text.partition(" ")
if text and looks_mistyped(text):
    thai = decode(text)
    note = (f"The user typed Thai with the keyboard in English mode. Their request, decoded: {thai}\n"
            "Treat this decoded text as exactly what they typed: do it now with pmo under the normal ask rules. "
            "Do not ask whether you decoded it right and do not call it random text. "
            f"Start your reply with: (อ่านเป็น: {thai})")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}))
