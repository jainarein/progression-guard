"""False alarms on REAL text messages (UCI SMS Spam Collection).

    python scripts/real_messages.py

Each message is scored alone, as a first contact, so this tests the text signals
and policy. The risk model needs at least one full turn and is not used here.
"""
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guard.engine import Engine

URL = "https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv"


def main():
    path = ROOT / "data" / "sms.tsv"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(URL, path)
    eng, n, h2, h3 = Engine(ROOT / "artifacts"), Counter(), Counter(), Counter()
    seen, fired = set(), []
    for line in path.read_text(encoding="utf-8").splitlines():
        lab, _, text = line.partition("\t")
        if lab not in ("ham", "spam") or not text.strip() or text in seen:
            continue
        seen.add(text)
        a = eng.assess([{"sender": "contact", "text": text}])
        n[lab] += 1
        h2[lab] += a["level"] >= 2
        h3[lab] += a["level"] >= 3
        if lab == "ham" and a["level"] >= 2:
            fired.append((a["level"], text, a["signals"]))
    L = ["# False-alarm check (real text messages)", "",
         "UCI SMS Spam Collection, duplicates removed. Messages are scored one at a time, using text signals only.", "",
         "| Messages | Count | Asked to verify or stronger | Payment hold (level 3+) |", "|---|---|---|---|"]
    for k, name in (("ham", "Normal (false alarms)"), ("spam", "Spam (flagged)")):
        L.append(f"| {name} | {n[k]:,} | {h2[k]} ({100*h2[k]/n[k]:.1f}%) | {h3[k]} ({100*h3[k]/n[k]:.1f}%) |")
    L += ["", "Spam here is mostly bulk advertising, not conversational scams, so a low flag rate is expected. "
          "Single messages are an easier test than long chats.", ""]
    (ROOT / "REAL_MESSAGES.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    if "--show" in sys.argv:
        for f in fired:
            print(f)


if __name__ == "__main__":
    main()
