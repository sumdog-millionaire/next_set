"""The API's own endpoints: health and the signed-in user."""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.shared.facades import auth_facade
from backend.shared.schemas.auth_user import AuthUser


@pytest.fixture
def client() -> TestClient:
    """A test client for the FastAPI app."""
    return TestClient(app)


def test_health_reports_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_me_without_a_token_is_refused(client: TestClient) -> None:
    assert client.get("/me").status_code == 401


def test_me_with_a_token_firebase_rejects_is_refused(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_facade, "verify_id_token", lambda token: None)

    response = client.get("/me", headers={"Authorization": "Bearer not-a-token"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or expired token"}


def test_me_returns_the_user_the_token_belongs_to(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    user = AuthUser(uid="user-1", email="jane@example.com")
    monkeypatch.setattr(auth_facade, "verify_id_token", lambda token: user if token == "good" else None)

    response = client.get("/me", headers={"Authorization": "Bearer good"})

    assert response.status_code == 200
    assert response.json() == {"uid": "user-1", "email": "jane@example.com"}
