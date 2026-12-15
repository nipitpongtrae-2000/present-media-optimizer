"""Token estimate used for every approach alike (no tokenizer API is available offline).

Thai text: ~2 characters per token. Everything else (English, code, YAML, numbers): ~3.5 characters per token.
Absolute numbers are estimates (±30%); the comparison between approaches uses the same rule, so the ratios hold.
"""


def est(text: str) -> int:
    thai = sum(1 for ch in text if "฀" <= ch <= "๿")
    other = len(text) - thai
    return round(thai / 2 + other / 3.5)
