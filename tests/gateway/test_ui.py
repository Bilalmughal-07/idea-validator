from fastapi.testclient import TestClient

from services.gateway.src.main import app


def test_ui_shell_is_served_by_the_gateway() -> None:
    client = TestClient(app)
    homepage = client.get("/", follow_redirects=False)
    assert homepage.status_code == 307
    assert homepage.headers["location"] == "/ui/"
    response = client.get("/ui/")
    assert response.status_code == 200
    assert "Idea Validator" in response.text
    assert "Create account" in response.text
    assert "Save profile" in response.text
    script = client.get("/ui/app.js")
    assert script.status_code == 200
    assert "/auth/" in script.text
