import asyncio

import pytest
from sqlalchemy import event

from app.cache.cache_manager import Cache, policy, safe
from app.database.connection import Store
from app.schemas.request import Chat


def query(s, **kw):
    return Chat(messages=[dict(role="user", content=s)], **kw)


@pytest.mark.asyncio
async def test_cache(tmp_path, monkeypatch):
    db = Store(f"sqlite+aiosqlite:///{tmp_path}/c.db")
    await db.init()
    cache = Cache(db)
    cache.threshold = 0.6
    q = query("Explain the meaning of supervised learning")
    await cache.put("a", q, {"value": 1})
    assert (await cache.lookup("a", q))[1] == "exact"
    assert not await cache.lookup("b", q)
    assert not await cache.lookup("a", query(q.prompt, cache=False))
    assert not await cache.lookup("a", query(q.prompt + " 42"))
    assert not await cache.lookup("a", query(q.prompt.replace("of", "of not")))
    assert (await cache.lookup("a", query(q.prompt + "?")))[1] == "semantic"
    await cache.clear("a")
    assert not await cache.lookup("a", q)
    monkeypatch.setitem(policy, "ttl", -1)
    await cache.put("a", q, {})
    assert not await cache.lookup("a", q)
    monkeypatch.setitem(policy, "ttl", 100)
    monkeypatch.setitem(policy, "capacity", 1)
    await cache.put("a", q, {})
    await cache.put("a", query("else"), {})
    assert not await cache.lookup("a", q)
    await db.engine.dispose()


def test_safety():
    assert not safe(query("weather today"))
    assert not safe(query("hello", temperature=1))


async def test_repeat_hits_are_read_only_and_preserve_lru(tmp_path, monkeypatch):
    monkeypatch.setitem(policy, "capacity", 2)
    db = Store(f"sqlite+aiosqlite:///{tmp_path}/lru.db")
    await db.init()
    cache = Cache(db)
    updates = []

    @event.listens_for(db.engine.sync_engine, "before_cursor_execute")
    def track(conn, cursor, statement, parameters, context, executemany):
        if statement.strip().startswith("UPDATE cache"):
            updates.append(statement)

    first, second, third = map(query, ["alpha", "beta", "gamma"])
    try:
        await cache.put("a", first, {"value": 1})
        await cache.put("a", second, {"value": 2})
        await cache.put("b", first, {"value": 3})
        hits = await asyncio.gather(*(cache.lookup("a", second) for _ in range(8)))
        assert all(hit[0]["value"] == 2 for hit in hits)
        assert not updates
        assert (await cache.lookup("a", first))[0]["value"] == 1
        assert len(updates) == 1
        assert (await cache.lookup("a", first))[1] == "exact"
        assert len(updates) == 1
        await cache.put("a", third, {"value": 4})
        assert await cache.lookup("a", second) is None
        assert await cache.lookup("a", first)
        assert (await cache.lookup("b", first))[0]["value"] == 3
    finally:
        await db.engine.dispose()
