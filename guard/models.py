"""Risk models: position baseline, TF-IDF + logistic regression, XGBoost."""
import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .signals import CONTACT_STAGES, STAGES, merge, turn_signals


def history(ex):
    parts = [ex["initial"]]
    for t in ex["turns"]:
        parts += [t["contact"], t["user"]]
    return " \n ".join(p for p in parts if p)


def last_turn(ex):
    t = ex["turns"][-1]
    return f"{t['contact']} \n {t['user']}"


NUMERIC_NAMES = (
    ["turn", "log_words", "last_words", "user_replied"]
    + [f"seen_{s}" for s in STAGES[1:]]
    + [f"now_{s}" for s in STAGES[1:]]
    + [f"count_{s}" for s in STAGES[1:]]
    + ["n_stages"]
)


def numeric(ex):
    sigs = [turn_signals(ex["initial"])] + [turn_signals(t["contact"], t["user"]) for t in ex["turns"]]
    seen, now = merge(sigs), sigs[-1]
    st = STAGES[1:]
    return (
        [len(ex["turns"]), np.log1p(len(history(ex).split())),
         len(last_turn(ex).split()), float(bool(ex["turns"][-1]["user"]))]
        + [float(s in seen) for s in st]
        + [float(s in now) for s in st]
        + [float(sum(s in g for g in sigs)) for s in st]
        + [float(len(seen))]
    )


class PositionModel:
    """Turn count only. Any useful model has to beat this."""

    def fit(self, exs, y):
        self.m = LogisticRegression().fit([[e["t"]] for e in exs], y)
        return self

    def predict(self, exs):
        return self.m.predict_proba([[len(e["turns"])] for e in exs])[:, 1]


class _Text:
    def _vec(self, exs, fit=False):
        if fit:
            kw = dict(ngram_range=(1, 2), min_df=3, sublinear_tf=True, strip_accents="unicode")
            self.v_all = TfidfVectorizer(max_features=20000, **kw)
            self.v_last = TfidfVectorizer(max_features=10000, **kw)
        a, b = [history(e) for e in exs], [last_turn(e) for e in exs]
        num = np.array([numeric(e) for e in exs], dtype=float)
        if fit:
            self.scale = np.maximum(np.abs(num).max(axis=0), 1.0)
            A, B = self.v_all.fit_transform(a), self.v_last.fit_transform(b)
        else:
            A, B = self.v_all.transform(a), self.v_last.transform(b)
        return hstack([A, B, csr_matrix(num / self.scale)]).tocsr()


class TfidfModel(_Text):
    def fit(self, exs, y):
        self.m = LogisticRegression(C=1.0, max_iter=2000).fit(self._vec(exs, True), y)
        return self

    def predict(self, exs):
        return self.m.predict_proba(self._vec(exs))[:, 1]


class XGBModel(_Text):
    def fit(self, exs, y):
        from xgboost import XGBClassifier
        self.m = XGBClassifier(
            n_estimators=400, max_depth=5, learning_rate=0.06, subsample=0.8,
            colsample_bytree=0.4, min_child_weight=3, tree_method="hist",
            eval_metric="logloss", random_state=42, n_jobs=-1,
        ).fit(self._vec(exs, True), y)
        return self

    def predict(self, exs):
        return self.m.predict_proba(self._vec(exs))[:, 1]


class TacticModel:
    """Multi-label classifier: contact's action -> psychological techniques."""

    def fit(self, texts, labels, min_count=20):
        from sklearn.multiclass import OneVsRestClassifier
        self.classes = sorted({l for ls in labels for l in ls
                               if sum(l in x for x in labels) >= min_count})
        Y = self.binarise(labels)
        self.v = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=20000, sublinear_tf=True)
        self.m = OneVsRestClassifier(
            LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced")
        ).fit(self.v.fit_transform(texts), Y)
        return self

    def binarise(self, labels):
        return np.array([[int(c in ls) for c in self.classes] for ls in labels])

    def proba(self, texts):
        return np.asarray(self.m.predict_proba(self.v.transform(texts)))


MODELS = {"position": PositionModel, "tfidf_lr": TfidfModel, "xgboost": XGBModel}
