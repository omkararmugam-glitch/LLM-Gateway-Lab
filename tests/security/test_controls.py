from app.config import cfg

url = "/v1/chat/completions"
body = {"messages": [dict(role="user", content="hello")]}


def test_auth(client, monkeypatch):
    assert client.get("/v1/usage", headers={"Authorization": "Bearer bad"}).status_code == 401
    assert (
        client.get("/metrics", headers={"Authorization": "Bearer " + "b" * 32}).status_code == 403
    )
    monkeypatch.setattr(cfg, "rpm", 1)
    assert client.post(url, json=body).is_success
    assert client.post(url, json=body).status_code == 429


def test_budget(client, monkeypatch):
    monkeypatch.setattr(cfg, "daily_tokens", 1)
    assert client.post(url, json=body).status_code == 402
    assert client.app.state.g.manager.counts["calls"] == 0


def test_fallback(client, monkeypatch):
    m = client.app.state.g.manager
    monkeypatch.setattr(cfg, "trip", 1)
    m.provider.faults["cheap"] = ["unavailable"]
    assert client.post(url, json=body).json()["gateway"]["fallback"]
    assert m.circuits["cheap"].state == "open"


def test_retry(client):
    m = client.app.state.g.manager
    m.provider.faults["cheap"] = ["429"]
    p = client.post(url, json=body).json()["gateway"]
    assert p["calls"] == ["cheap", "cheap"]
    assert abs(client.get("/v1/usage").json()["cost"] - p["cost"]) < 1e-10
