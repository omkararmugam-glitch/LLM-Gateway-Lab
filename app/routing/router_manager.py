import pickle
from pathlib import Path

import joblib

from app.config import rules

from .features import features


def rule(q):
    f = features(q)
    signals = [k for k in ["length", "tokens", "turns"] if f[k] > rules[k]]
    signals.extend(k for k in ["math", "programming", "block", "reasoning", "structured"] if f[k])
    score = len(signals) + sum(f[k] for k in ["math", "programming", "block", "reasoning"])
    return (
        "strong" if score >= rules["min_score"] else "cheap",
        f"score {score}: " + (", ".join(signals) or "simple input"),
        None,
    )


class Router:
    def __init__(self, path=Path("models/router.joblib")):
        try:
            self.model, self.threshold = joblib.load(path)
        except (
            OSError,
            EOFError,
            ValueError,
            KeyError,
            pickle.UnpicklingError,
            ImportError,
            AttributeError,
            TypeError,
            IndexError,
        ):
            self.model = None

    def decide(self, q):
        if q.router.startswith("always_"):
            return q.router[7:], "fixed policy", None
        if q.router == "cascade":
            return "cheap", "inspect cheap output first", None
        if q.router == "learned":
            if self.model is not None:
                p = float(self.model.predict_proba([features(q)])[0, 1])
                return (
                    "cheap" if p > self.threshold else "strong",
                    f"cheap probability {p:.3f} vs {self.threshold:.3f}",
                    p,
                )
            tier, why, _ = rule(q)
            return tier, "learned unavailable, rule fallback: " + why, None
        return rule(q)
