"""Summarise data files in refs/ with code, so no model has to read every row.

CSV/TSV: row count, numeric columns (sum, mean, min, max), and for each text column with few
distinct values: counts and the mean of every numeric column per value.
Text/Markdown: headings and the sentences that hold numbers, with line numbers, so the reader
can open only the parts it needs.
"""
import csv
import re
import statistics as st
from pathlib import Path

MAX_GROUPS = 12


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def _fmt(x):
    return f"{x:,.0f}" if abs(x) >= 100 or float(x).is_integer() else f"{x:,.2f}".rstrip("0").rstrip(".")


def table(path: Path) -> str:
    text = path.read_text(encoding="utf-8-sig")
    dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=",;\t")
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    cols = list(rows[0].keys()) if rows else []
    numeric = [c for c in cols if c.lower() not in ("id", "no", "index") and all(_num(r[c]) is not None for r in rows if r[c] != "")]
    out = [f"### {path.name}: {len(rows)} rows, columns: {', '.join(cols)}"]
    if len(rows) <= 15:
        out.append("| " + " | ".join(cols) + " |")
        out += ["| " + " | ".join(r[c] for c in cols) + " |" for r in rows]
    for c in numeric:
        vals = [_num(r[c]) for r in rows if r[c] != ""]
        out.append(f"- {c}: sum {_fmt(sum(vals))}, mean {_fmt(st.mean(vals))}, min {_fmt(min(vals))}, max {_fmt(max(vals))}")
    for c in cols:
        if c in numeric:
            continue
        groups = {}
        for r in rows:
            groups.setdefault(r[c], []).append(r)
        if len(groups) > MAX_GROUPS or len(groups) == len(rows):
            continue
        out.append(f"- by {c}:")
        for g, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            means = ", ".join(f"{n} mean {_fmt(st.mean([_num(r[n]) for r in rs if r[n] != '']))}"
                              for n in numeric if n.lower() not in ("id",))
            out.append(f"  - {g}: {len(rs)} rows" + (f"; {means}" if means else ""))
    return "\n".join(out)


def text(path: Path) -> str:
    out = [f"### {path.name}: {len(path.read_text(encoding='utf-8').split())} words"]
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        s = line.strip()
        if s.startswith("#"):
            out.append(f"- L{i} {s}")
            continue
        for sent in re.split(r"(?<=[.!?])\s+|\s{2,}", s):
            if re.search(r"\d", sent) and len(out) < 80:
                out.append(f"- L{i} {sent.strip()[:160]}")
    return "\n".join(out)


def run(deck) -> str:
    parts = []
    for p in sorted((deck.path / "refs").glob("*")):
        if p.name.startswith((".", "_")) or not p.is_file():
            continue
        if p.suffix.lower() in (".csv", ".tsv"):
            parts.append(table(p))
        elif p.suffix.lower() in (".md", ".txt"):
            parts.append(text(p))
        else:
            parts.append(f"### {p.name}: not summarised (open it only if needed)")
    full = "\n\n".join(parts) or "no refs"
    (deck.path / "refs" / "_digest.md").write_text(full + "\n", encoding="utf-8")
    # print only the data tables: text refs are for the researcher, who reads refs/_digest.md
    shown = [x for x in parts if not x.split("\n", 1)[0].endswith("words")]
    hidden = len(parts) - len(shown)
    return "\n\n".join(shown) + (f"\n({hidden} text file(s) summarised in refs/_digest.md for the researcher)" if hidden else "")
