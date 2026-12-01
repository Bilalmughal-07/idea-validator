from fastapi.testclient import TestClient

from services.gateway.src.main import app


def test_ui_shell_is_served_by_the_gateway() -> None:
    client = TestClient(app)
    response = client.get("/ui/")
    assert response.status_code == 200
    assert "Idea Validator" in response.text
