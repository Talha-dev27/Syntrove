from fastapi.testclient import TestClient
from app.main import app


def test_oauth_callback_rejects_invalid_state():
    client = TestClient(app)
    client.get("/auth/github/login")
    response = client.get("/auth/github/callback?code=fake&state=wrong")
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired OAuth state"


def test_repository_routes_require_github_session():
    response = TestClient(app).get("/api/github/repositories")
    assert response.status_code == 401


def test_homepage_serves_syntrove_workspace():
    response = TestClient(app).get("/")
    assert response.status_code == 200
    assert "Syntrove" in response.text


def test_session_status_does_not_expose_credentials():
    response = TestClient(app).get("/api/session")
    assert response.status_code == 200
    assert response.json() == {"authenticated": False, "login": None}
