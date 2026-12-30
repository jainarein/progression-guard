"""API and demo page. Conversation text is processed in memory and never saved."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from guard.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
engine = Engine(ROOT / "artifacts")
app = FastAPI(title="Progression Guard")


class Message(BaseModel):
    sender: Literal["contact", "user"]
    text: str = Field(min_length=1, max_length=4000)
    new_turn: bool = False


class Conversation(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=60)

    def rows(self):
        return [m.model_dump() for m in self.messages]


@app.get("/")
def home():
    return FileResponse(ROOT / "app" / "static" / "index.html")


@app.get("/api/status")
def status():
    m = engine.meta
    return {"trained": engine.trained, "model": m.get("chosen"),
            "medium": m.get("medium"), "high": m.get("high")}


@app.get("/api/cases")
def cases():
    out = json.loads((ROOT / "app" / "examples.json").read_text(encoding="utf-8"))
    real = ROOT / "artifacts" / "demo_cases.json"
    if real.exists():
        out = json.loads(real.read_text(encoding="utf-8")) + out
    return out


@app.post("/api/timeline")
def timeline(c: Conversation):
    return engine.timeline(c.rows())


@app.post("/api/evidence")
def evidence(c: Conversation):
    """Evidence file with a SHA-256 of the messages, so later edits are detectable."""
    msgs = [{"sender": m.sender, "text": m.text} for m in c.messages]
    canon = json.dumps(msgs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "messages": msgs, "sha256": hashlib.sha256(canon.encode()).hexdigest(),
            "assessment": engine.assess(c.rows()),
            "note": "Automated assessment, not proof of a crime. Keep the original chat and payment records.",
            "report_in_india": ["Call 1930", "https://cybercrime.gov.in"]}
