"""FastAPI dependencies shared by every domain."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .facades import auth_facade
from .schemas.auth_user import AuthUser

bearer_scheme = HTTPBearer()


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> AuthUser:
    """Find the signed-in user; an endpoint asks for it with Depends(current_user).

    Args:
        credentials: the token from the request's "Authorization: Bearer <token>" header.

    Returns:
        AuthUser: the user the token belongs to.

    Raises:
        HTTPException: 401 when the token is invalid or expired.
    """
    user = auth_facade.verify_id_token(credentials.credentials)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
