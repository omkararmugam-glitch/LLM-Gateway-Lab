import asyncio
import time
import uuid
from collections import Counter, defaultdict, deque

from fastapi import HTTPException

from app.cache.cache_manager import Cache, keys, safe
from app.config import cfg
from app.core.budget_manager import Budget
from app.providers.provider_manager import Manager
from app.routing.router_manager import Router

from .runtime_checker import acceptable


async def infer(q, u, router, manager):
    tier, reason, p = router.decide(q)
    meta = dict(
        simulated=True,
        backend_mode="mock",
        router=q.router,
        reason=reason,
        confidence=p,
        fallback=False,
        escalated=q.router in ("learned", "rule_based") and tier == "strong",
        calls=[],
        errors=[],
        input_tokens=0,
        output_tokens=0,
        cost=0.0,
        mock_delay_ms=0.0,
        checker_ms=0.0,
    )
    answer = await manager.call(u, q, tier, meta)
    if q.router == "cascade" and meta["model"] == "mock-cheap":
        start = time.perf_counter()
        passed = acceptable(q, answer)
        meta["checker_ms"] = (time.perf_counter() - start) * 1000
        if not passed:
            meta.update(escalated=True, reason="runtime check rejected cheap output")
            answer = await manager.call(u, q, "strong", meta, False)
    return {"text": answer, **meta}


class Gateway:
    def __init__(self, store):
        if cfg.backend_mode != "mock":
            raise RuntimeError("Interactive service is mock-only")
        self.cache = Cache(store)
        self.router = Router()
        self.manager = Manager(Budget(store))
        self.requests = defaultdict(deque)
        self.stats = defaultdict(Counter)
        self.slots = asyncio.Semaphore(cfg.concurrency)
        self.active = 0
        self.locks = [asyncio.Lock() for _ in range(257)]

    def admit(self, u):
        now = time.monotonic()
        window = self.requests[u]
        while window and window[0] <= now - 60:
            window.popleft()
        if len(window) >= cfg.rpm:
            raise HTTPException(
                429, "rate limit", headers={"Retry-After": str(max(1, int(61 - now + window[0])))}
            )
        window.append(now)
        self.stats[u]["requests"] += 1
        if self.active >= cfg.concurrency + cfg.queue:
            raise HTTPException(503, "queue full")

    async def run(self, u, q, rid=None):
        self.admit(u)
        self.active += 1
        start = time.perf_counter()
        try:
            async with self.slots:
                queue = (time.perf_counter() - start) * 1000
                key = keys(u, q, self.cache.version)[1]
                from contextlib import nullcontext

                async with self.locks[int(key, 16) % 257] if safe(q) else nullcontext():
                    hit = await self.cache.lookup(u, q)
                    if hit:
                        payload, status, score = hit
                        payload.update(
                            original_cost=payload["cost"],
                            cost=0,
                            input_tokens=0,
                            output_tokens=0,
                            calls=[],
                            errors=[],
                            fallback=False,
                            escalated=False,
                            mock_delay_ms=0,
                            checker_ms=0,
                            reason="cached generation: " + payload["reason"],
                        )
                    else:
                        status, score = (
                            (
                                "miss"
                                if safe(q)
                                and (
                                    cfg.enable_exact_cache
                                    or (cfg.enable_semantic_cache and q.semantic)
                                )
                                else "disabled"
                            ),
                            None,
                        )
                        payload = await infer(q, u, self.router, self.manager)
                        payload["original_cost"] = None
                        if not q.stream:
                            await self.commit(u, q, payload)
                    self.stats[u][status] += 1
                    return dict(
                        payload,
                        id=rid or uuid.uuid4().hex,
                        cache=status,
                        similarity=score,
                        queue_ms=queue,
                        latency_ms=(time.perf_counter() - start) * 1000,
                    )
        finally:
            self.active -= 1

    async def commit(self, u, q, payload):
        if (
            len(payload["text"]) < 4 * q.max_tokens
            and not payload["errors"]
            and not payload["fallback"]
            and acceptable(q, payload["text"])
        ):
            await self.cache.put(u, q, payload)
