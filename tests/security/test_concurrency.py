import asyncio

import pytest
from fastapi import HTTPException

from app.cache.cache_manager import keys
from app.config import cfg
from app.core.circuit_breaker import Circuit
from app.database.connection import Store
from app.monitoring.logger import event
from app.schemas.request import Chat
from app.services.gateway_service import Gateway


@pytest.fixture
async def gateway(tmp_path):
    db = Store(f"sqlite+aiosqlite:///{tmp_path}/lab.db")
    await db.init()
    yield Gateway(db)
    await db.engine.dispose()


def query(**kw):
    return Chat(messages=[dict(role="user", content="hi")], **kw)


async def test_atomic(gateway, monkeypatch):
    q = query(cache=False)
    monkeypatch.setattr(cfg, "daily_tokens", q.tokens + q.max_tokens)
    b = gateway.manager.budget
    results = await asyncio.gather(
        *(b.reserve("a", q, "cheap") for _ in range(8)), return_exceptions=True
    )
    assert sum(isinstance(r, HTTPException) and r.status_code == 402 for r in results) == 7


async def test_cancel(gateway):
    started = asyncio.Event()

    async def hold(*args):
        started.set()
        await asyncio.sleep(10)

    gateway.manager.provider.complete = hold
    q = query(stream=True)
    job = asyncio.create_task(gateway.run("a", q))
    await asyncio.wait_for(started.wait(), 3)
    job.cancel()
    with pytest.raises(asyncio.CancelledError):
        await job
    assert gateway.active == 0 and not await gateway.cache.lookup("a", q)
    assert (await gateway.manager.budget.usage("a"))["tokens"] == 0


async def test_queue(gateway, monkeypatch):
    monkeypatch.setattr(cfg, "queue", 0)
    gateway.active = cfg.concurrency
    with pytest.raises(HTTPException) as exc:
        await gateway.run("a", query())
    assert exc.value.status_code == 503


def test_isolation():
    q = query()
    for role in ["system", "assistant", "user"]:
        altered = Chat(messages=[dict(role=role, content="context"), *q.history])
        assert keys("u", q, 1)[0] != keys("u", altered, 1)[0]
    assert keys("u", q, 1) != keys("u", q, 2)
    assert keys("u", q, 1) != keys("u", query(response_format="json"), 1)


def test_logging(caplog):
    event(prompt="private", authorization="private", id="abc")
    assert "private" not in caplog.text and "abc" in caplog.text


def test_breaker(monkeypatch):
    monkeypatch.setattr(cfg, "trip", 1)
    b = Circuit()
    assert b.enter()
    b.finish(False)
    assert not b.enter()
    b.until = 1
    assert b.state == "half-open" and b.enter() and not b.enter()
    b.finish(True)
    assert b.state == "closed"
