url = "/v1/chat/completions"
body = {"messages": [dict(role="user", content="hello")]}


def test_http(client):
    for path in [
        "/docs",
        "/openapi.json",
        "/ready",
        "/health",
        "/v1/models",
        "/metrics",
        "/v1/status",
        "/v1/usage",
    ]:
        assert client.get(path).is_success
    assert client.post(url, json={**body, "tools": []}).status_code == 422
    p = client.post(url, json=body).json()
    assert p["gateway"]["simulated"] and p["gateway"]["cost"] > 0
    h = client.post(url, json=body).json()["gateway"]
    assert h["cache"] == "exact" and h["original_cost"] and not h["cost"]
    assert "[DONE]" in client.post(url, json={**body, "stream": True, "cache": False}).text
