import asyncio
import time
from typing import get_args

import pandas as pd
from fastapi import HTTPException

from app.config import experiment
from app.schemas.request import routers
from app.services.gateway_service import Manager, Router, infer

from .checkers import check
from .generate_dataset import load
from .statistics import bootstrap, save, savings, wilson
from .train_router import diagnostics, labeled, request


async def evaluate():
    data = load("test")
    router = Router()
    if router.model is None:
        raise RuntimeError("Train router before evaluation")
    rows = []
    for strategy in get_args(routers):
        manager = Manager()
        for r in data:
            q = request(r, router=strategy, cache=False)
            start = time.perf_counter()
            try:
                p = await infer(q, "lab", router, manager)
            except HTTPException:
                p = dict(
                    text="",
                    calls=[],
                    errors=["failed"],
                    cost=0,
                    input_tokens=0,
                    output_tokens=0,
                    escalated=False,
                    mock_delay_ms=0,
                    model=None,
                )
            elapsed = 1000 * (time.perf_counter() - start)
            rows.append(
                dict(
                    router=strategy,
                    prompt_id=r["prompt_id"],
                    family=r["template_family_id"],
                    ok=check(r, p["text"]),
                    cost=p["cost"],
                    input_tokens=p["input_tokens"],
                    output_tokens=p["output_tokens"],
                    cheap=p["calls"].count("cheap"),
                    strong=p["calls"].count("strong"),
                    escalated=p["escalated"],
                    failure=bool(p["errors"]),
                    latency_ms=elapsed,
                    configured_delay_ms=p["mock_delay_ms"],
                )
            )
    df = pd.DataFrame(rows)
    limitation = "Simulated, no cache or HTTP. Code excluded from quality. Few independent families. Wilson intervals are descriptive at prompt level."
    save("requests", rows, data, limitation, n=len(data))
    base = df[df.router == "always_strong"]
    summary = []
    for name, g in df.groupby("router", sort=False):
        scored = g.dropna(subset=["ok"])
        score = scored.ok.astype(float)
        delta = bootstrap(score, base.ok.dropna(), scored.family)
        c = g.cost.mean()
        n = len(g)
        item = dict(
            router=name,
            n=n,
            scored=len(score),
            excluded=n - len(score),
            quality=score.mean(),
            quality_ci=wilson(score.sum(), len(score)),
            delta_ci=delta,
            mean_cost=c,
            total_cost=g.cost.sum(),
            cost_delta_ci=bootstrap(g.cost, base.cost, g.family),
            savings_pct=savings(c, base.cost.mean()),
            meets_margin=bool(delta[0] >= -experiment["margin"]),
            mean_ms=g.latency_ms.mean(),
            latency_ci=bootstrap(g.latency_ms, groups=g.family),
            input_tokens=int(g.input_tokens.sum()),
            output_tokens=int(g.output_tokens.sum()),
        )
        for k in ["cheap", "strong", "escalated", "failure"]:
            count = int((g[k] > 0).sum())
            item[k] = count / n
            item[k + "_ci"] = wilson(count, n)
        for qt in [50, 95, 99]:
            item[f"p{qt}"] = g.latency_ms.quantile(qt / 100)
        summary.append(item)
    x, y = labeled("test")
    return save(
        "routing",
        summary,
        data,
        limitation,
        n=len(data),
        classifier=diagnostics(y, router.model.predict_proba(x)[:, 1], router.threshold),
    )


if __name__ == "__main__":
    print(asyncio.run(evaluate())[["router", "quality", "mean_cost", "meets_margin", "delta_ci"]])
