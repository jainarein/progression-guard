"""PreScam loading, splitting and example building.

Inputs never include `outcome`, `scammed`, `scammed_reason`, `detected_turn`,
`PTs` or the total number of turns: none is known while a chat is in progress.
`scam_type` is also excluded, because a deployed system would not be told it.
"""
import json
import random

VIEWS = ("summary", "verbatim")


def _s(x):
    if x is None:
        return ""
    if isinstance(x, (list, tuple)):
        return " ".join(_s(i) for i in x)
    x = str(x).strip()
    return "" if x.lower() in ("null", "none", "nan", "n/a") else x


def load(path):
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a non-empty JSON list")
    missing = {"scam_id", "engagement", "scammed", "initial_contact"} - set(rows[0])
    if missing:
        raise ValueError(f"unexpected schema, missing fields: {sorted(missing)}")
    return rows


def pt_labels(turn):
    pts = turn.get("PTs") or []
    if isinstance(pts, str):
        pts = pts.split(",")
    if isinstance(pts, dict):
        pts = [k for k, v in pts.items() if v]
    out = []
    for p in pts:
        if isinstance(p, dict):
            p = p.get("name") or p.get("label") or p.get("PT") or ""
        p = _s(p)
        if p:
            out.append(p)
    return out


def turns(row, view="summary"):
    out = []
    for t in row.get("engagement") or []:
        c, u = _s(t.get("scammer_action")), _s(t.get("victim_action"))
        if view == "verbatim":
            c = _s(t.get("scammer_action_verbatim")) or c
            u = _s(t.get("victim_action_verbatim")) or u
        out.append({"contact": c, "user": u})
    return out


def split(rows, seed=42):
    """8:1:1 by scam_id, so no conversation appears in two splits."""
    ids = sorted({str(r["scam_id"]) for r in rows})
    random.Random(seed).shuffle(ids)
    n = len(ids)
    a, b = int(n * 0.8), int(n * 0.9)
    where = {i: ("train" if k < a else "val" if k < b else "test")
             for k, i in enumerate(ids)}
    out = {"train": [], "val": [], "test": []}
    for r in rows:
        out[where[str(r["scam_id"])]].append(r)
    return out


def examples(rows, view="summary", min_rounds=3):
    """One example per prefix t=1..N-1 of each successful scam.

    label=1 at t=N-1. This is PreScam's real-time termination task with
    positive_last_k=1 and sampling_mode="all".
    """
    out = []
    for r in rows:
        if int(r.get("scammed") or 0) != 1:
            continue
        ts = turns(r, view)
        n = len(ts)
        if n < min_rounds:
            continue
        for t in range(1, n):
            out.append({"id": str(r["scam_id"]), "initial": _s(r.get("initial_contact")),
                        "turns": ts[:t], "t": t, "n": n, "y": int(t == n - 1)})
    return out
