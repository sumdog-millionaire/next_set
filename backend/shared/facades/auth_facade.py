"""Firebase Auth: turns an ID token into the user it belongs to."""

import firebase_admin
from firebase_admin import auth

from ..config import config
from ..schemas.auth_user import AuthUser

# Verifying a token needs only the project id; Google's public signing keys are fetched on demand.
_app = firebase_admin.initialize_app(options={"projectId": config.gcp_project_id})


def verify_id_token(token: str) -> AuthUser | None:
    """Find the user an ID token belongs to.

    Args:
        token: the token the frontend got from Firebase when the user signed in.

    Returns:
        AuthUser | None: the user, or None when the token is invalid or expired, which the caller turns into a 401.
    """
    try:
        claims = auth.verify_id_token(token, app=_app)
    except auth.InvalidIdTokenError:
        return None
    # Phone and anonymous sign-ins carry no email claim.
    return AuthUser(uid=claims["uid"], email=claims.get("email"))
