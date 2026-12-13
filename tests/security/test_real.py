import secrets

import httpx
import pytest

from app.config import cfg, prices
from app.providers.openai_compatible import Real
from app.schemas.request import Chat


def test_disabled():
    with pytest.raises(PermissionError):
        Real()


async def test_transport(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "backend_mode", "real")
    monkeypatch.setattr(cfg, "allow_real_api_calls", True)
    for k, v in dict(
        REAL_PROVIDER_BASE_URL="https://example.invalid/v1",
        REAL_PROVIDER_API_KEY=secrets.token_urlsafe(),
        CHEAP_MODEL_NAME="c",
        STRONG_MODEL_NAME="s",
        REAL_RUN_MAX_REQUESTS="1",
        REAL_RUN_MAX_COST_USD="1",
        REAL_RUN_MAX_TOKENS="100",
    ).items():
        monkeypatch.setenv(k, v)
    monkeypatch.setitem(
        prices,
        "real",
        dict(
            version=1,
            source="test",
            effective_date="2025-01-01",
            cheap=[1, 2],
            strong=[3, 4],
            context_tokens=dict(cheap=100, strong=100),
        ),
    )
    transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200,
            json=dict(
                usage=dict(prompt_tokens=5, completion_tokens=1),
                choices=[dict(message=dict(content="ok"))],
            ),
        )
    )
    adapter = Real(True, transport=transport, root=tmp_path)
    q = Chat(messages=[dict(role="user", content="hello")], max_tokens=10)
    for _ in range(2):
        assert (await adapter.complete(q, "cheap")).text == "ok"
    assert len(adapter.read()) == 1
    with pytest.raises(PermissionError):
        await adapter.complete(q, "strong")
