import json
import uuid
from datetime import UTC, datetime

import numpy as np
import pandas as pd
from scipy.stats import norm

from app.config import cfg, digest, experiment, mock, out, policy, prices, rules


def ratio(a, b):
    return float(a / b) if b else None


def savings(c, base):
    return 100 * (base - c) / base if base else None


def wilson(k, n):
    if not n:
        return [None, None]
    z = float(norm.ppf(0.975))
    p = k / n
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return [
        max(0, (p + z * z / (2 * n) - h) / (1 + z * z / n)),
        min(1, (p + z * z / (2 * n) + h) / (1 + z * z / n)),
    ]


def bootstrap(a, b=None, groups=None):
    if not len(a):
        return [None, None]
    d = np.asarray(a, float) - (0 if b is None else np.asarray(b, float))
    if groups is not None:
        d = pd.Series(d).groupby(np.asarray(groups)).mean().values
    rng = np.random.default_rng(cfg.random_seed)
    return np.quantile(
        rng.choice(d, (experiment["bootstrap"], len(d))).mean(1), [0.025, 0.975]
    ).tolist()


def save(name, rows, dataset, limitations, **extra):
    frame = pd.DataFrame(rows)
    frame.insert(0, "simulated", True)
    frame.to_csv(out / f"{name}.csv", index=False)
    report = dict(
        id=uuid.uuid4().hex,
        date=datetime.now(UTC).isoformat(),
        mode="mock",
        simulated=True,
        seed=cfg.random_seed,
        dataset_hash=digest(dataset),
        config=dict(mock=mock, pricing=prices, routing=rules, cache=policy, evaluation=experiment),
        limitations=limitations,
        results=json.loads(frame.to_json(orient="records", double_precision=15)),
        **extra,
    )
    (out / f"{name}.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    return frame
