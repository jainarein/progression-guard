"""Train and evaluate on PreScam. Writes the model, metrics and demo cases.

    python train.py --data data/prescam_full.json
"""
import argparse
import json
import re
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import f1_score

from guard import data as D
from guard.metrics import auc_interval, score, threshold_at_fpr, warning_stats
from guard.models import MODELS, TacticModel
from guard.policy import decide
from guard.signals import merge, turn_signals


def scrub(s):
    s = re.sub(r"\S+@\S+", "[email]", s)
    s = re.sub(r"https?://\S+|www\.\S+", "[link]", s)
    return re.sub(r"\+?\d[\d\s().-]{7,}\d", "[number]", s)


def signals_of(e):
    return merge([turn_signals(e["initial"])] + [turn_signals(t["contact"], t["user"]) for t in e["turns"]])


def compare_policies(exs, p, medium, high):
    """Level >= 2 counts as an intervention. All before the final stage."""
    sig = [signals_of(e) for e in exs]
    rules = {
        "Risk score only": p >= high,
        "Signals only": np.array([decide(None, s, medium, high) >= 2 for s in sig]),
        "Combined policy": np.array([decide(r, s, medium, high) >= 2 for r, s in zip(p, sig)]),
        "Combined, payment hold (level 3+)": np.array(
            [decide(r, s, medium, high) >= 3 for r, s in zip(p, sig)]),
    }
    return {k: {**warning_stats(exs, f), "turns_interrupted": float(np.mean(f))} for k, f in rules.items()}


def demo_cases(rows, exs, p, medium, high, k=6):
    """Test-set conversations: a mix of warned and missed, not only successes."""
    ids = {}
    for e, s in zip(exs, p):
        ids[e["id"]] = ids.get(e["id"], False) or decide(s, signals_of(e), medium, high) >= 2
    want = [i for i, f in ids.items() if f][: k - 2] + [i for i, f in ids.items() if not f][:2]
    out = []
    for r in rows:
        if str(r["scam_id"]) not in want:
            continue
        msgs = [{"sender": "contact", "text": scrub(D._s(r["initial_contact"])) or "(no detail)"}]
        for t in D.turns(r):
            if t["contact"]:
                msgs.append({"sender": "contact", "text": scrub(t["contact"]), "new_turn": True})
            if t["user"]:
                msgs.append({"sender": "user", "text": scrub(t["user"])})
        out.append({"title": f"{r.get('scam_type') or 'Scam'} ({'warned in time' if ids[str(r['scam_id'])] else 'missed'})",
                    "source": "PreScam test set", "messages": msgs})
    return out


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def num(x):
    return "n/a" if x is None else f"{x:.2f}"


def write_results(m, path):
    L = ["# Results", "", f"Data: `{m['data_file']}`, {m['records']:,} records. Test set: "
         f"{m['models'][m['chosen']]['conversations']:,} successful scams. Split 8:1:1 by `scam_id`, seed 42.",
         "", "## Predicting that the next step is the final stage", "",
         "| Model | AUC (95% interval) | AUPR | Early flags | Missed escalations | Rounds of notice |",
         "|---|---|---|---|---|---|"]
    for k, r in m["models"].items():
        L.append(f"| {k}{' (deployed)' if k == m['chosen'] else ''} | {100*r['auc']:.1f} "
                 f"({100*r['auc_ci'][0]:.1f} to {100*r['auc_ci'][1]:.1f}) | {100*r['aupr']:.1f} | "
                 f"{pct(r['early_flag_rate'])} | {pct(r['missed_escalation_rate'])} | {num(r['mean_rounds_notice'])} |")
    v = m["verbatim"]
    L += ["", "The model and thresholds were chosen on validation data. \"Early flags\" are turns flagged "
          "before the last one, not false alarms on normal chats. Rounds of notice counts warned conversations only.",
          "", f"Using victims' quoted words where available, instead of summaries, the deployed model's AUC is "
          f"**{100*v['auc']:.1f}**. This is the closer guide to live chat.", "",
          "## Intervention policies", "",
          "| Policy | Scams warned in time | Missed | Rounds of notice | Turns interrupted |", "|---|---|---|---|---|"]
    for k, r in m["policies"].items():
        L.append(f"| {k} | {pct(r['warned_rate'])} | {pct(r['missed_escalation_rate'])} | "
                 f"{num(r['mean_rounds_notice'])} | {pct(r['turns_interrupted'])} |")
    L += ["", "\"Warned in time\" means shown before the final stage. It does not show that a person would have acted on it.",
          "", f"Tactic classifier macro-F1: {m['tactic_macro_f1']:.2f} on test actions.", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--data", default="data/prescam_full.json")
    a.add_argument("--out", default="artifacts")
    a.add_argument("--results", default="RESULTS.md")
    a = a.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = D.load(a.data)
    sp = D.split(rows)
    tr = D.examples(sp["train"], "summary") + D.examples(sp["train"], "verbatim")
    va, te, te_v = D.examples(sp["val"]), D.examples(sp["test"]), D.examples(sp["test"], "verbatim")
    ytr, yva = [e["y"] for e in tr], np.array([e["y"] for e in va])
    print(f"{len(rows)} records; examples: train {len(tr)} (two text views), val {len(va)}, test {len(te)}")

    fitted, val_aupr, res, preds = {}, {}, {}, {}
    for name, cls in MODELS.items():
        print("training", name, flush=True)
        m = fitted[name] = cls().fit(tr, ytr)
        pv = m.predict(va)
        high = threshold_at_fpr(yva, pv, 0.10)
        val_aupr[name] = score(va, pv, high)["aupr"]
        preds[name] = m.predict(te)
        res[name] = {**score(te, preds[name], high), "auc_ci": auc_interval(te, preds[name]),
                     "val_aupr": val_aupr[name]}
        print(f"  test AUC {100*res[name]['auc']:.1f}  AUPR {100*res[name]['aupr']:.1f}")

    # The position baseline is a yardstick, not a candidate for deployment.
    best = max((k for k in fitted if k != "position"), key=val_aupr.get)
    model, high = fitted[best], res[best]["threshold"]
    medium = min(threshold_at_fpr(yva, model.predict(va), 0.25), high)

    acts = {s: [(t["scammer_action"], D.pt_labels(t)) for r in sp[s] for t in r["engagement"]
                if D._s(t.get("scammer_action"))] for s in ("train", "test")}
    tac = TacticModel().fit(*map(list, zip(*acts["train"])))
    tx, ty = map(list, zip(*acts["test"]))
    f1 = f1_score(tac.binarise(ty), tac.proba(tx) >= 0.5, average="macro", zero_division=0)

    meta = {"chosen": best, "medium": medium, "high": high, "records": len(rows),
            "data_file": Path(a.data).name, "models": res, "verbatim": score(te_v, model.predict(te_v), high),
            "policies": compare_policies(te, preds[best], medium, high), "tactic_macro_f1": float(f1)}
    joblib.dump({"risk": model, "tactics": tac}, out / "model.joblib", compress=3)
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (out / "demo_cases.json").write_text(
        json.dumps(demo_cases(sp["test"], te, preds[best], medium, high), indent=1, ensure_ascii=False), encoding="utf-8")
    pins = []
    for pkg in ("numpy", "scipy", "scikit-learn", "joblib", "xgboost"):
        try:
            pins.append(f"{'xgboost-cpu' if pkg == 'xgboost' else pkg}=={version(pkg)}")
        except PackageNotFoundError:
            pass
    (out / "requirements-model.txt").write_text("\n".join(pins) + "\n", encoding="utf-8")
    write_results(meta, a.results)
    print(f"deployed model: {best}. See {a.results}")


if __name__ == "__main__":
    main()
