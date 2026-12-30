"""Transparent stage signals.

Every rule is a readable pattern, so a warning can always be explained by the
words that caused it. Patterns cover first-person chat ("send me the OTP") and
the third-person summaries used in PreScam ("asked the victim for a code").
"""
import re

STAGES = ["contact", "trust", "migration", "request", "coercion", "loss"]
STAGE_LABELS = {
    "contact": "Initial contact",
    "trust": "Trust-building",
    "migration": "Platform migration",
    "request": "Money or information request",
    "coercion": "Pressure or coercion",
    "loss": "Payment made or data shared",
}

_P = {
    "trust": [
        r"\b(trust me|my dear|darling|sweetheart|soulmate|i love you|miss you|falling for)\b",
        r"\b(guaranteed|risk[- ]free|double your|huge (profit|return)s?|high returns?)\b",
        r"\b(built|gained?|established) (trust|rapport|credibility)\b",
        r"\b(claimed|pretended|posed|impersonat\w+)\b",
        r"\byou(?:'ve| have)? (won|been selected|been approved)\b",
    ],
    "migration": [
        r"\b(whats ?app|telegram|signal app|wechat|google (chat|hangouts?)|hangouts?|zangi|viber)\b",
        r"\b(move|switch|continue|chat|talk)\w* (to|on|over to) (another|a different|a private) (app|platform|chat)\b",
        r"\b(any ?desk|team ?viewer|quick ?support|screen ?shar\w+|remote access)\b",
    ],
    "request": [
        r"\b(gift ?cards?|wire transfer|western union|moneygram|bitcoin|btc|usdt|crypto(currency)?)\b",
        r"\b(zelle|cash ?app|venmo|paypal|paytm|phonepe|google pay|gpay|upi)\b",
        r"\b(send|sending|transfer|pay|deposit|wire|invest)\w*\b[^.?!]{0,40}(\$|₹|\brs\.?|\binr\b|\bmoney\b|\bfees?\b|\bpayment\b|\bfunds?\b|\d{3,})",
        r"\b(asked|requested|demanded|instructed|told|want(ed|s)?|need(ed|s)?)\b[^.?!]{0,60}\b(money|payment|fees?|deposit|funds?|bank (details|account)|card (number|details)|social security|ssn|password|otp|pin|aadhaar|pan card)\b",
        r"\b(share|send|give|tell|provide|confirm|verify|enter)\w*\b[^.?!]{0,40}\b(otp|pin|cvv|password|passcode|verification code|account number|card number|social security|ssn|aadhaar|bank details)\b",
        r"\b(processing|registration|customs|clearance|release|activation|withdrawal) (fee|charge|tax)\b",
    ],
    "coercion": [
        r"\b(arrest(ed)?|warrant|legal action|lawsuit|police case|jail|prosecut\w+)\b",
        r"\b(immediately|right now|urgent(ly)?|act fast|last chance|final (notice|warning)|expires? (today|soon)|within \d+ (minutes?|hours?))\b",
        r"\b(do not|don'?t|never) (tell|inform|talk to|disconnect|hang up)\b",
        r"\b(threat\w*|blackmail\w*|expos(e|ed) (you|your|him|her|the)|leak (your|the)|suspend\w*|pressur\w+)\b",
        r"\bkeep (this|it) (a )?(secret|confidential|between us)\b",
    ],
    "loss": [
        r"\b(i(?:'ve| have)?|victim|consumer|he|she|they) (?:just |already |then )?(sent|paid|transferred|wired|deposited|invested|purchased|bought|shared|gave|provided|entered)\b[^.?!]{0,60}(\$|₹|\brs\.?|\bmoney\b|\bpayment\b|\bfees?\b|\bgift ?cards?\b|\bfunds?\b|\botp\b|\bcode\b|\bbank\b|\bcard\b|\bssn\b|\bsocial security\b|\bdeposit\b|\d{3,})",
        r"\b(payment|transfer|deposit) (is )?(done|sent|completed?|made)\b",
    ],
}
_RULES = {s: [re.compile(p, re.I) for p in ps] for s, ps in _P.items()}

# Genuine safety advice ("never share your OTP") must not look like a request.
# "or", "else" and "unless" after it signal a threat, so those are not exempt.
_SAFETY = re.compile(
    r"\b(never|do not|don'?t|will not ask you to|won'?t ask you to|not to) "
    r"(share|send|give|disclose|tell)\b(?![^.?!\n]*\b(or|else|unless)\b[^.?!\n]*\b(arrest|block|suspend))"
    r"[^.?!\n]*\b(otp|pin|cvv|password|passcode|code|bank details|card number|money)\b[^.?!\n]*",
    re.I,
)

# Only the person at risk can suffer a loss; only the contact can apply tactics.
CONTACT_STAGES = ["trust", "migration", "request", "coercion"]
HARM_STAGES = ("migration", "request", "coercion", "loss")


def _find(stages, text):
    text = _SAFETY.sub(" ", text or "")
    out = {}
    for s in stages:
        hits = []
        for rx in _RULES[s]:
            m = rx.search(text)
            if m:
                hits.append(m.group(0).strip()[:80])
        if hits:
            out[s] = hits
    return out


def turn_signals(contact_text, user_text=""):
    """Stages evidenced in one turn, with the matching words."""
    out = _find(CONTACT_STAGES, contact_text)
    out.update(_find(["loss"], user_text))
    return out


def merge(signal_list):
    out = {}
    for sig in signal_list:
        for s, hits in sig.items():
            bucket = out.setdefault(s, [])
            bucket += [h for h in hits if h not in bucket]
    return out


def furthest_stage(signals):
    reached = [s for s in STAGES if s in signals]
    return reached[-1] if reached else "contact"
