"""Runs signals, risk model and policy over a conversation. Stores nothing."""
import json
from pathlib import Path

from .policy import LEVELS, decide
from .signals import STAGE_LABELS, furthest_stage, merge, turn_signals


def to_conversation(messages):
    """First message = initial contact; then pair contact and user messages."""
    initial, turns = "", []
    for k, m in enumerate(messages):
        text = m["text"].strip()
        if m["sender"] == "contact":
            if k == 0:
                initial = text
            elif not turns or turns[-1]["user"] or m.get("new_turn"):
                turns.append({"contact": text, "user": ""})
            else:
                turns[-1]["contact"] += " " + text
        else:
            if not turns:
                turns.append({"contact": "", "user": ""})
            turns[-1]["user"] = (turns[-1]["user"] + " " + text).strip()
    return initial, turns


class Engine:
    def __init__(self, artifacts="artifacts"):
        root = Path(artifacts)
        self.model = self.tactics = None
        self.meta = {}
        if (root / "model.joblib").exists() and (root / "meta.json").exists():
            import joblib
            b = joblib.load(root / "model.joblib")
            self.model, self.tactics = b["risk"], b["tactics"]
            self.meta = json.loads((root / "meta.json").read_text(encoding="utf-8"))

    @property
    def trained(self):
        return self.model is not None

    def assess(self, messages):
        initial, turns = to_conversation(messages)
        sigs = [turn_signals(initial)] + [turn_signals(t["contact"], t["user"]) for t in turns]
        seen = merge(sigs)
        risk = None
        if self.model is not None and turns:
            ex = {"initial": initial, "turns": turns, "t": len(turns)}
            risk = float(self.model.predict([ex])[0])
        level = decide(risk, seen, self.meta.get("medium", 1.0), self.meta.get("high", 1.0))
        tactics = []
        if self.tactics is not None and turns and turns[-1]["contact"]:
            p = self.tactics.proba([turns[-1]["contact"]])[0]
            tactics = [c for v, c in sorted(zip(p, self.tactics.classes), reverse=True) if v >= 0.5][:3]
        stage = furthest_stage(seen)
        return {"risk": risk, "stage": stage, "stage_label": STAGE_LABELS[stage],
                "signals": seen, "tactics": tactics, "turns": len(turns), **LEVELS[level]}

    def timeline(self, messages):
        return [self.assess(messages[:k]) for k in range(1, len(messages) + 1)]
