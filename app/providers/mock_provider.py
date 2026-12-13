import asyncio
import json
import random
from functools import lru_cache
from pathlib import Path

from app.config import cfg, digest, mock

from .base import Answer, Failure


@lru_cache
def _fixtures():
    path = Path("data/raw/tasks.json")
    return (
        {
            digest([dict(role="system", content=r["system_prompt"]), *r["messages"]]): r
            for r in json.loads(path.read_bytes())
        }
        if path.exists()
        else {}
    )


class Mock:
    def __init__(self):
        self.faults = {"cheap": [], "strong": []}

    def sample(self, q, tier):
        key = digest(q.history)
        row = _fixtures().get(key)
        spec = mock[tier]
        rng = random.Random(digest([cfg.random_seed, key, tier, "quality"]))
        if row:
            p = spec["quality"][["easy", "medium", "hard"].index(row["difficulty"])] - mock[
                "penalty"
            ].get(row["category"], 0) * (1 if tier == "cheap" else 0.35)
            text = (
                row["expected_answer"]
                if rng.random() < p
                else rng.choice(["I cannot answer", "unknown", "-999", "{}"])
            )
        else:
            text = f"Simulated mock-{tier} reply to: {q.prompt}"
            if q.response_format == "json":
                text = json.dumps({"simulation": text})
        text = text[: 4 * q.max_tokens]
        delay = random.Random(digest([cfg.random_seed, key, tier, "delay"])).uniform(
            *spec["delay_ms"]
        )
        return Answer(text, q.tokens, (len(text) + 3) // 4, delay)

    async def complete(self, q, tier, attempt=0):
        rng = random.Random(digest([cfg.random_seed, q.history, tier, attempt, "failure"]))
        fault = self.faults[tier].pop(0) if self.faults[tier] else None
        if not fault and rng.random() < mock["failure_probability"]:
            fault = rng.choice(["timeout", "429", "temporary", "invalid", "unavailable"])
        if fault == "timeout":
            await asyncio.sleep(cfg.timeout + 1)
        if fault:
            raise Failure(fault)
        ans = self.sample(q, tier)
        await asyncio.sleep(ans.delay_ms / 1000)
        return ans
