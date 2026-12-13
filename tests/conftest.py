import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import cfg
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "database_url", f"sqlite+aiosqlite:///{tmp_path}/test.db")
    monkeypatch.setattr(cfg, "gateway_key", SecretStr("a" * 32))
    monkeypatch.setattr(cfg, "user_keys", {"guest": SecretStr("b" * 32)})
    with TestClient(app, headers={"Authorization": "Bearer " + "a" * 32}) as c:
        yield c
