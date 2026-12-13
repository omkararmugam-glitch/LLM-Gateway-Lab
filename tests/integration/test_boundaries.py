import pytest

from app.config import cfg
from app.database.connection import Store
from app.schemas.request import Chat
from app.services.gateway_service import Gateway
from app.services.streaming_service import chunks

url = "/v1/chat/completions"
body = {"messages": [{"role": "user", "content": "Explain a cache miss"}]}


async def test_interrupted_stream(tmp_path):
    store = Store(f"sqlite+aiosqlite:///{tmp_path}/stream.db")
    await store.init()
    try:
        g = Gateway(store)
        q = Chat(**body, stream=True)
        p = await g.run("alice", q)
        p["finish_reason"] = "stop"
        events = chunks(g, "alice", q, p)
        assert "delta" in await anext(events)
        await events.aclose()
        assert not await g.cache.lookup("alice", q)
        assert (await g.manager.budget.usage("alice"))["tokens"] == p["input_tokens"] + p[
            "output_tokens"
        ]
    finally:
        await store.engine.dispose()


def test_truncation(client):
    for _ in range(2):
        r = client.post(url, json={**body, "max_tokens": 1}).json()
        assert r["choices"][0]["finish_reason"] == "length"
        assert r["gateway"]["cache"] == "miss"


def test_monetary_cap(client, monkeypatch):
    monkeypatch.setattr(cfg, "daily_usd", 0.0000001)
    assert client.post(url, json=body).status_code == 402
    assert client.get("/v1/usage").json()["tokens"] == 0


def test_hit_after_budget_exhaustion(client, monkeypatch):
    r = client.post(url, json=body).json()["gateway"]
    monkeypatch.setattr(cfg, "daily_tokens", r["input_tokens"] + r["output_tokens"])
    assert client.post(url, json=body).json()["gateway"]["cost"] == 0
    assert client.post(url, json={**body, "cache": False}).status_code == 402


@pytest.mark.parametrize(
    "field", ["tools", "tool_choice", "functions", "expected_answer", "difficulty"]
)
def test_reject_private_and_unsupported(client, field):
    r = client.post(url, json={**body, field: "private-sentinel"})
    assert r.status_code == 422 and "private-sentinel" not in r.text
