import asyncio
import random
from collections import Counter

from fastapi import HTTPException

from app.config import cfg
from app.core.circuit_breaker import Circuit
from app.services.cost_calculator import cost

from .base import Failure
from .mock_provider import Mock


class Manager:
    def __init__(self, budget=None):
        self.provider = Mock()
        self.budget = budget
        self.circuits = {k: Circuit() for k in ["cheap", "strong"]}
        self.counts = Counter()

    async def call(self, u, q, tier, meta, fallback=True):
        for target in [tier] + (["strong" if tier == "cheap" else "cheap"] if fallback else []):
            if target != tier:
                meta["fallback"] = True
                self.counts["fallback"] += 1
            breaker = self.circuits[target]
            for attempt in range(cfg.retries + 1):
                if not breaker.enter():
                    break
                try:
                    entry = await self.budget.reserve(u, q, target) if self.budget else None
                except BaseException:
                    breaker.probe = False
                    raise
                if attempt:
                    self.counts["retry"] += 1
                self.counts["calls"] += 1
                meta["calls"].append(target)
                ans = None
                try:
                    ans = await asyncio.wait_for(
                        self.provider.complete(q, target, attempt), cfg.timeout
                    )
                    if not ans.text.strip():
                        raise Failure("invalid")
                except (TimeoutError, Failure) as exc:
                    breaker.finish(False)
                    self.counts["failure"] += 1
                    meta["errors"].append(str(exc) or "timeout")
                    if str(exc) in ("invalid", "unavailable"):
                        break
                except asyncio.CancelledError:
                    breaker.probe = False
                    raise
                else:
                    breaker.finish(True)
                    meta["model"] = "mock-" + target
                    return ans.text
                finally:
                    # Mock failures consume no tokens. Real evaluation has a separate conservative ledger.
                    i, o = (ans.input_tokens, ans.output_tokens) if ans else (0, 0)
                    c = cost(target, i, o)
                    meta["input_tokens"] += i
                    meta["output_tokens"] += o
                    meta["cost"] += c
                    if ans:
                        meta["mock_delay_ms"] += ans.delay_ms
                    if entry:
                        owner, d, n, reserved = entry
                        await asyncio.shield(self.budget.change(owner, d, i + o - n, c - reserved))
                if attempt < cfg.retries:
                    await asyncio.sleep(0.01 * 2**attempt + random.random() * 0.01)
        raise HTTPException(503, "backend unavailable")
