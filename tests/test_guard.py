import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from guard import data as D
from guard.engine import Engine, to_conversation
from guard.policy import decide
from guard.signals import turn_signals

client = TestClient(app)
CASES = json.loads((Path(__file__).parents[1] / "app" / "examples.json").read_text(encoding="utf-8"))


def row(i, n=4, scammed=1):
    return {"scam_id": i, "scam_type": "X", "initial_contact": "hello", "scammed": scammed, "outcome": "SECRET",
            "engagement": [{"scammer_action": f"a{k}", "victim_action": None, "PTs": ["Liking"]} for k in range(n)]}


@pytest.mark.parametrize("text,stage", [
    ("Let's move to WhatsApp", "migration"),
    ("Please share the OTP", "request"),
    ("The scammer asked the victim for a deposit", "request"),
    ("You will be arrested", "coercion"),
])
def test_signals_found(text, stage):
    assert stage in turn_signals(text)


@pytest.mark.parametrize("text", [
    "Never share your OTP with anyone.", "See you on Saturday.", "The meeting is at 5000 Main Street."])
def test_no_false_signal(text):
    assert not turn_signals(text)


def test_safety_advice_does_not_hide_a_request():
    assert "request" in turn_signals("Do not share this code with anyone. Send the OTP to me.")


def test_only_the_user_can_lose():
    assert "loss" in turn_signals("", "I sent ₹5000")
    assert "loss" not in turn_signals("I sent ₹5000", "")


def test_split_has_no_overlap():
    s = D.split([row(i) for i in range(100)] + [row(5)])
    ids = {k: {r["scam_id"] for r in v} for k, v in s.items()}
    assert not (ids["train"] & ids["test"] or ids["train"] & ids["val"] or ids["val"] & ids["test"])


def test_examples_hide_the_future():
    ex = D.examples([row(1), row(2, scammed=0), row(3, n=2)])
    assert [(e["t"], e["y"]) for e in ex] == [(1, 0), (2, 0), (3, 1)]
    assert all(len(e["turns"]) == e["t"] for e in ex)
    assert "SECRET" not in json.dumps(ex)


def test_risk_alone_never_restricts():
    assert decide(0.99, {}, 0.3, 0.6) == 1
    assert decide(0.99, {"request": ["x"], "coercion": ["y"]}, 0.3, 0.6) == 4


def test_pairing_matches_training_turns():
    i, t = to_conversation([{"sender": "contact", "text": "hi"},
                            {"sender": "contact", "text": "a", "new_turn": True},
                            {"sender": "contact", "text": "b", "new_turn": True},
                            {"sender": "user", "text": "c"}])
    assert i == "hi" and t == [{"contact": "a", "user": ""}, {"contact": "b", "user": "c"}]


def test_examples_behave():
    eng = Engine("does-not-exist")
    top = [max(x["level"] for x in eng.timeline(c["messages"])) for c in CASES]
    assert top[0] >= 3 and top[1] >= 3 and top[2] == 0 and top[3] == 0


def test_api():
    m = {"messages": CASES[0]["messages"]}
    assert client.get("/").status_code == 200
    assert client.get("/api/cases").status_code == 200
    assert len(client.post("/api/timeline", json=m).json()) == len(m["messages"])
    a, b = (client.post("/api/evidence", json=m).json() for _ in range(2))
    assert a["sha256"] == b["sha256"]
    assert client.post("/api/timeline", json={"messages": []}).status_code == 422
