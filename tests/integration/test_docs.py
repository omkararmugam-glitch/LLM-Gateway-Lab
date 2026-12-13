def test_root_opens_swagger(client):
    response = client.get("/")
    assert response.history[0].status_code == 307
    assert response.url.path == "/docs"
    assert response.status_code == 200
    assert "SwaggerUIBundle" in response.text


def test_offline(client):
    page = client.get("/docs").text
    assert "cdn.jsdelivr.net" not in page
    for file in ["swagger-ui-bundle.js", "swagger-ui.css"]:
        assert client.get("/_swagger/" + file).is_success
