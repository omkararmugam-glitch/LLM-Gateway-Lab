import json

import joblib
import numpy as np
from sklearn import metrics as m
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.config import cfg, out
from app.providers.mock_provider import Mock
from app.routing.features import features
from app.schemas.request import Chat

from .checkers import check
from .generate_dataset import load


def request(r, **kw):
    return Chat(messages=[dict(role="system", content=r["system_prompt"]), *r["messages"]], **kw)


def labeled(name):
    provider = Mock()
    pairs = []
    for row in load(name):
        q = request(row)
        ok = check(row, provider.sample(q, "cheap").text)
        if ok is not None:
            pairs.append((features(q), int(ok)))
    x, y = zip(*pairs, strict=False)
    return list(x), np.array(y)


def diagnostics(y, p, t):
    pred = p > t
    actual, mean = calibration_curve(y, p, n_bins=6)
    return dict(
        n=len(y),
        threshold=float(t),
        accuracy=m.accuracy_score(y, pred),
        precision=m.precision_score(y, pred, zero_division=0),
        recall=m.recall_score(y, pred, zero_division=0),
        f1=m.f1_score(y, pred, zero_division=0),
        auc=m.roc_auc_score(y, p) if len(set(y)) > 1 else None,
        brier=m.brier_score_loss(y, p),
        matrix=m.confusion_matrix(y, pred, labels=[0, 1]).tolist(),
        actual=actual.tolist(),
        mean=mean.tolist(),
    )


def train():
    x, y = labeled("train")
    base = make_pipeline(
        DictVectorizer(sparse=False),
        StandardScaler(),
        LogisticRegression(random_state=cfg.random_seed),
    )
    model = CalibratedClassifierCV(base, cv=3).fit(x, y)
    x, v = labeled("validation")
    p = model.predict_proba(x)[:, 1]
    threshold = max(
        np.linspace(0.35, 0.95, 61),
        key=lambda t: (m.fbeta_score(v, p > t, beta=0.5, zero_division=0), t),
    )
    joblib.dump((model, float(threshold)), "models/router.joblib")
    result = dict(simulated=True, training_n=len(y), validation=diagnostics(v, p, threshold))
    (out / "training.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    print(train())
