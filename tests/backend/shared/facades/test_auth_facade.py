"""How Firebase's verdict on a token becomes a user, with Firebase stubbed."""

from typing import Any

import pytest
from firebase_admin import auth as firebase_auth

from backend.shared.facades.auth_facade import verify_id_token
from backend.shared.schemas.auth_user import AuthUser


def test_a_rejected_token_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(token: str, app: Any) -> dict[str, str]:
        """Reject every token, as Firebase does for a malformed or expired one."""
        raise firebase_auth.InvalidIdTokenError("Invalid token")

    monkeypatch.setattr(firebase_auth, "verify_id_token", refuse)

    assert verify_id_token("bad") is None


@pytest.mark.parametrize("email", ["jane@example.com", None])
def test_a_valid_token_becomes_its_user(monkeypatch: pytest.MonkeyPatch, email: str | None) -> None:
    # Firebase leaves the email claim out when the sign-in had none.
    claims = {"uid": "user-1"} | ({"email": email} if email else {})
    monkeypatch.setattr(firebase_auth, "verify_id_token", lambda token, app: claims)

    assert verify_id_token("good") == AuthUser(uid="user-1", email=email)
