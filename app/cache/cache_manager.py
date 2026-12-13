import asyncio
import hashlib
import json
import re
import time
from pathlib import Path

from sqlalchemy import text

from app.config import cfg, digest, mock, policy, prices, rules

from .embeddings import Similarity, signature


def safe(q):
    return (
        q.cache
        and q.temperature <= policy["max_temperature"]
        and not any(
            re.search(
                r"\b(now|today|current\w*|latest|live|tomorrow|yesterday|password|secret|token|weather|time|news|recent\w*)\b|api[ _-]?key",
                m.content,
                re.I,
            )
            for m in q.messages
        )
    )


def keys(user, q, version):
    data = q.model_dump(exclude={"messages", "cache", "semantic", "stream"})
    scope = digest([user, version, data, q.history[:-1], policy, cfg.random_seed])
    return scope, digest([scope, q.prompt])


class Cache:
    def __init__(self, store):
        self.store = store
        self.sim = Similarity()
        path = Path("models/router.joblib")
        self.version = digest(
            [
                mock,
                prices,
                rules,
                cfg.backend_mode,
                hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None,
            ]
        )
        self.threshold = policy["threshold"]
        path = Path("artifacts/simulated/threshold.json")
        if path.exists():
            selection = json.loads(path.read_text())
            if selection["method"] == self.sim.method:
                self.threshold = selection["threshold"]

    async def clear(self, user):
        async with self.store.engine.begin() as db:
            await db.execute(text("DELETE FROM cache WHERE owner=:u"), dict(u=user))

    async def _read_hit(self, user, key):
        # A repeat hit on the newest entry cannot change the owner's eviction order.
        async with self.store.engine.connect() as db:
            hit = (
                await db.execute(
                    text("""
                        SELECT payload, id = (
                            SELECT id FROM cache WHERE owner=:u
                            ORDER BY used DESC, rowid DESC LIMIT 1
                        ) AS newest
                        FROM cache WHERE id=:key AND owner=:u AND expires>:now
                    """),
                    dict(u=user, key=key, now=time.time()),
                )
            ).first()
        if hit is None:
            return None
        if not hit.newest:
            async with self.store.engine.begin() as db:
                result = await db.execute(
                    text("""
                        UPDATE cache SET used=:now
                        WHERE id=:key AND owner=:u AND expires>:now AND payload=:payload
                    """),
                    dict(u=user, key=key, now=time.time(), payload=hit.payload),
                )
                if not result.rowcount:
                    return None
        return json.loads(hit.payload)

    async def lookup(self, user, q):
        if not safe(q):
            return None
        scope, key = keys(user, q, self.version)
        if cfg.enable_exact_cache:
            payload = await self._read_hit(user, key)
            if payload is not None:
                return payload, "exact", None
        if not (q.semantic and cfg.enable_semantic_cache):
            return None
        async with self.store.engine.connect() as db:
            rows = (
                await db.execute(
                    text(
                        "SELECT id, prompt FROM cache WHERE scope=:s AND id!=:key AND expires>:now"
                    ),
                    dict(s=scope, key=key, now=time.time()),
                )
            ).all()
        target = signature(q.prompt)
        candidates = [r for r in rows if signature(r.prompt) == target]
        if candidates:
            scores = await asyncio.to_thread(
                self.sim.scores, q.prompt, [r.prompt for r in candidates]
            )
            best = int(scores.argmax())
            score = float(scores[best])
            if score >= self.threshold:
                # The candidate may have expired or been invalidated during scoring.
                payload = await self._read_hit(user, candidates[best].id)
                if payload is not None:
                    return payload, "semantic", score
        return None

    async def put(self, user, q, payload):
        if not safe(q) or not (
            cfg.enable_exact_cache or (cfg.enable_semantic_cache and q.semantic)
        ):
            return
        scope, key = keys(user, q, self.version)
        now = time.time()
        async with self.store.engine.begin() as db:
            await db.execute(text("DELETE FROM cache WHERE expires<=:now"), dict(now=now))
            await db.execute(
                text("INSERT OR REPLACE INTO cache VALUES(:k,:s,:u,:p,:a,:e,:t)"),
                dict(
                    k=key,
                    s=scope,
                    u=user,
                    p=q.prompt,
                    a=json.dumps(payload),
                    e=now + policy["ttl"],
                    t=now,
                ),
            )
            await db.execute(
                text(
                    "DELETE FROM cache WHERE id IN (SELECT id FROM cache WHERE owner=:u ORDER BY used DESC,rowid DESC LIMIT -1 OFFSET :n)"
                ),
                dict(u=user, n=policy["capacity"]),
            )
