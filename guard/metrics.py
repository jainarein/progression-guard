"""Ranking, calibration and warning-time metrics."""
from collections import defaultdict

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve


def threshold_at_fpr(y, p, fpr):
    f, _, th = roc_curve(y, p)
    i = max(0, np.searchsorted(f, fpr, side="right") - 1)
    return float(min(th[i], 1.0))


def alerts(exs, fired):
    """Rounds of notice per conversation (None = never warned)."""
    by = defaultdict(list)
    for e, f in zip(exs, fired):
        by[e["id"]].append((e["t"], e["n"], bool(f)))
    out = {}
    for i, rows in by.items():
        out[i] = next((n - t for t, n, f in sorted(rows) if f), None)
    return out


def warning_stats(exs, fired):
    a = list(alerts(exs, fired).values())
    hit = [x for x in a if x is not None]
    return {"conversations": len(a), "warned_rate": len(hit) / len(a),
            "missed_escalation_rate": 1 - len(hit) / len(a),
            "mean_rounds_notice": float(np.mean(hit)) if hit else None}


def score(exs, p, thr):
    y = np.array([e["y"] for e in exs])
    fired = p >= thr
    return {"auc": float(roc_auc_score(y, p)), "aupr": float(average_precision_score(y, p)),
            "brier": float(brier_score_loss(y, p)), "threshold": thr,
            "early_flag_rate": float(fired[y == 0].mean()),
            **warning_stats(exs, fired)}


def auc_interval(exs, p, n=300, seed=0):
    """95% bootstrap interval, resampling whole conversations."""
    groups = defaultdict(list)
    for k, e in enumerate(exs):
        groups[e["id"]].append(k)
    g = [np.array(v) for v in groups.values()]
    y, rng, out = np.array([e["y"] for e in exs]), np.random.default_rng(seed), []
    for _ in range(n):
        ix = np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])
        out.append(roc_auc_score(y[ix], p[ix]))
    return [float(x) for x in np.percentile(out, [2.5, 97.5])]
