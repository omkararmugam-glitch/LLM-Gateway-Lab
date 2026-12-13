import asyncio
import json
import time
from pathlib import Path

from app.cache.embeddings import Similarity, signature
from app.config import experiment, out
from app.providers.mock_provider import Mock
from app.schemas.request import Chat
from app.services.cost_calculator import cost

from .statistics import ratio, save, wilson


def pairs(split):
    subjects = {
        "validation": [
            "gradient descent",
            "supervised learning",
            "network latency",
            "binary search",
            "a cache miss",
            "data drift",
            "a primary key",
            "query planning",
        ],
        "test": [
            "linear regression",
            "reinforcement learning",
            "packet loss",
            "merge sort",
            "a cache hit",
            "covariate shift",
            "a foreign key",
            "index selection",
        ],
    }[split]
    header = "Explain " if split == "validation" else "Define "
    for i, s in enumerate(subjects):
        a = header + s
        other = subjects[(i + 1) % len(subjects)]
        for kind, x, y, ok in [
            ("exact", a, a, True),
            ("paraphrase", a, "What is " + s + "?", True),
            ("equivalent", a, "Please " + a.lower() + ".", True),
            ("punctuation", a, a + "?", True),
            ("polite", a, "Please " + a, True),
            ("negation", a, "Do not " + a.lower(), False),
            ("entity", a, header + other, False),
            ("number", a + " in 10 words", a + " in 11 words", False),
            ("context", a, a, False),
            ("hard", a + " advantages", a + " disadvantages", False),
            ("intent", a + " vs " + other, header + other + " vs " + s, False),
        ]:
            yield dict(
                context_a="beginner",
                context_b="expert" if kind == "context" else "beginner",
                family=split + "-" + str(i),
                kind=kind,
                a=x,
                b=y,
                equivalent=ok,
                source_correct=i != 0,
            )


def score(rows, t):
    n = len(rows)
    hits = [r for r in rows if r["kind"] == "exact" or r["score"] >= t]
    exact = sum(r["kind"] == "exact" for r in hits)
    tp = sum(r["equivalent"] for r in hits)
    fp = len(hits) - tp
    bad = sum(r["equivalent"] and not r["source_correct"] for r in hits)
    pos = sum(r["equivalent"] for r in rows)
    result = dict(
        n=n,
        threshold=t,
        f1=ratio(2 * tp, len(hits) + pos),
        wrong_matches=fp,
        bad_source=bad,
        avoided_usd=sum(r["cost"] for r in hits),
        reduction_ms=(sum(r["latency"] for r in hits) - sum(r["lookup"] for r in rows)) / n,
    )
    for key, k, d in [
        ("exact", exact, n),
        ("semantic", len(hits) - exact, n),
        ("hit", len(hits), n),
        ("precision", tp, len(hits)),
        ("recall", tp, pos),
        ("false_positive", fp, n - pos),
        ("wrong_hit", fp + bad, len(hits)),
        ("incorrect", fp + bad, n),
        ("semantic_wrong", fp, len(hits) - exact),
    ]:
        result[key] = ratio(k, d)
        result[key + "_ci"] = wilson(k, d)
    return result


async def evaluate():
    sim = Similarity()
    provider = Mock()
    for split in ["validation", "test"]:
        data = list(pairs(split))
        Path(f"data/cache_pairs/{split}.json").write_text(json.dumps(data, indent=2))
        rows = []
        for pair in data:
            a, b = pair["a"], pair["b"]
            start = time.perf_counter()
            value = -1
            if pair["context_a"] == pair["context_b"] and a != b and signature(a) == signature(b):
                value = float(sim.scores(b, [a])[0])
            lookup = (time.perf_counter() - start) * 1000
            q = Chat(messages=[dict(role="user", content=b)])
            start = time.perf_counter()
            ans = await provider.complete(q, "cheap")
            rows.append(
                dict(
                    pair,
                    score=value,
                    lookup=lookup,
                    latency=(time.perf_counter() - start) * 1000,
                    cost=cost("cheap", ans.input_tokens, ans.output_tokens),
                )
            )
        grid = [score(rows, t) for t in experiment["thresholds"]]
        if split == "validation":
            chosen = max(grid, key=lambda r: (r["precision"], r["recall"], r["threshold"]))[
                "threshold"
            ]
            (out / "threshold.json").write_text(
                json.dumps(dict(simulated=True, method=sim.method, threshold=chosen))
            )
        frame = save(
            "cache_" + split,
            grid,
            data,
            "Pair replay with seeded incorrect source labels. Estimated avoidance from measured mock generation minus matching time, excluding storage/network.",
            method=sim.method,
            selected=chosen,
            n=len(data),
            router="always_cheap",
            pairs=rows,
        )
    return frame[frame.threshold == chosen]


if __name__ == "__main__":
    print(asyncio.run(evaluate())[["threshold", "hit", "wrong_hit", "precision", "recall"]])
