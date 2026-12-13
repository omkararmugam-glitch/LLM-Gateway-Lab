"""No automatic entry point. Requires separate authorization after MCP Agent Lab."""

import json
from datetime import UTC, datetime

from app.config import cfg, digest
from app.providers.openai_compatible import Real

from .checkers import check
from .generate_dataset import load
from .train_router import request


async def evaluate(authorized=False):
    provider = Real(authorized)
    rows = load("test")
    # Balanced round robin over category and difficulty.
    groups = {}
    for row in rows:
        groups.setdefault((row["category"], row["difficulty"]), []).append(row)
    sample = []
    while any(groups.values()) and len(sample) < 100:
        sample.extend(g.pop() for g in groups.values() if g)
    sample = sample[:100]
    report = dict(
        mode="real",
        id=provider.identity,
        date=datetime.now(UTC).isoformat(),
        dataset_hash=digest(sample),
        seed=cfg.random_seed,
        n=len(sample),
        models=provider.models,
        pricing=provider.table,
        caps=provider.caps,
        partial=True,
        limitations="Paired baselines with checkpoint reuse. No end-to-end timing. Code skipped.",
        results=[],
    )
    try:
        for r in sample:
            for tier in ["cheap", "strong"]:
                ans = await provider.complete(request(r), tier)
                report["results"].append(
                    dict(
                        prompt_id=r["prompt_id"],
                        router="always_" + tier,
                        correct=check(r, ans.text),
                        input_tokens=ans.input_tokens,
                        output_tokens=ans.output_tokens,
                        billed=ans.billed,
                    )
                )
        report["partial"] = False
    finally:
        report["attempts"] = len(provider.read())
        provider.path.with_name("summary.json").write_text(json.dumps(report, indent=2))
    return report
