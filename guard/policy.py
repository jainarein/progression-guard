"""Graduated interventions: the least restrictive step the evidence supports.

The risk model is trained on scams only, so its score means "if this is a scam,
how close is the final stage?". It cannot tell a scam from a normal chat. The
policy therefore never restricts anything on the score alone: it also needs a
harm signal found in the text.
"""
from .signals import HARM_STAGES

LEVELS = [
    {"level": 0, "key": "observe", "title": "Keep watching",
     "action": "Nothing to do. No warning signs so far."},
    {"level": 1, "key": "nudge", "title": "Stay alert",
     "action": "Don't share codes, money or documents with someone you haven't verified."},
    {"level": 2, "key": "verify", "title": "Verify first",
     "action": "Contact the person or company using a number you find yourself, not one they gave you."},
    {"level": 3, "key": "cooldown", "title": "Pause this conversation",
     "action": "Wait before replying or paying. Links are held, and a trusted contact can take a look."},
    {"level": 4, "key": "restrict", "title": "Hold payments and save evidence",
     "action": "Payments and links are held. Save the evidence. In India, call 1930 or report at cybercrime.gov.in."},
]


def decide(risk, signals, medium, high):
    """risk may be None (no trained model, or too early to score)."""
    harm = [s for s in HARM_STAGES if s in signals]
    r = 0 if risk is None else 2 if risk >= high else 1 if risk >= medium else 0
    if "loss" in harm:
        return 4
    if not harm:
        return 1 if (r or "trust" in signals) else 0
    if "request" in harm and "coercion" in harm:
        return 4 if r == 2 else 3
    if "request" in harm:
        return 3 if r == 2 else 2
    return 2 if r else 1
