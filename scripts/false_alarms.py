"""False alarms on normal conversations, and detection on scams from the same source.

    python scripts/false_alarms.py data/calls

PreScam has scams only, so it cannot measure false alarms on normal chats. This
uses a SYNTHETIC set holding both kinds in one format. Expects CSV files with a
`dialogue` column ("Suspect: ... Innocent: ...") and a `label`/`labels` column.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guard.engine import Engine

csv.field_size_limit(10_000_000)
SPK = re.compile(r"\b(suspect|innocent|caller|receiver)\s*:", re.I)


def parse(text):
    p = SPK.split(text)
    return [{"sender": "contact" if who.lower() in ("suspect", "caller") else "user", "text": t.strip()}
            for who, t in zip(p[1::2], p[2::2]) if t.strip()]


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data/calls")
    files = sorted(root.rglob("*.csv")) if root.is_dir() else [root]
    if not files:
        sys.exit(f"no CSV files in {root}")
    eng, seen = Engine(), set()
    total, hit2, hit3, skipped = Counter(), Counter(), Counter(), 0
    for f in files:
        with open(f, encoding="utf-8", newline="") as h:
            for r in csv.DictReader(h):
                text = r.get("dialogue") or ""
                lab = str(r.get("labels") or r.get("label") or "").strip()
                msgs = parse(text)
                if lab not in ("0", "1", "0.0", "1.0") or len(msgs) < 2:
                    skipped += 1
                    continue
                if text in seen:
                    continue
                seen.add(text)
                y = int(float(lab))
                top = max(x["level"] for x in eng.timeline(msgs))
                total[y] += 1
                hit2[y] += top >= 2
                hit3[y] += top >= 3
    if not total[0] or not total[1]:
        sys.exit(f"need both labels, found {dict(total)} (skipped {skipped})")
    L = ["# False-alarm check (synthetic phone calls)", "",
         f"Mode: {'trained model + signals' if eng.trained else 'signals only (no trained model)'}. Skipped rows: {skipped}.", "",
         "| Conversations | Count | Asked to verify or stronger | Payment hold (level 3+) |", "|---|---|---|---|"]
    for y, n in ((0, "Normal (false alarms)"), (1, "Scam (detected)")):
        L.append(f"| {n} | {total[y]} | {100*hit2[y]/total[y]:.1f}% | {100*hit3[y]/total[y]:.1f}% |")
    L += ["", "These calls are AI-generated. Real false-alarm rates may differ.", ""]
    Path("FALSE_ALARMS.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
