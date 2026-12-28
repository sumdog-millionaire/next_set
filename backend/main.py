"""FastAPI entrypoint: health check, the signed-in user, and every domain router."""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .shared.config import config
from .shared.dependencies import current_user
from .shared.schemas.auth_user import AuthUser

app = FastAPI(title="App API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Report that the API is up."""
    return {"status": "ok"}


@app.get("/me")
def me(user: Annotated[AuthUser, Depends(current_user)]) -> AuthUser:
    """Return the signed-in user, which proves the frontend's token reaches the backend."""
    return user


# Each domain's router is registered here with app.include_router, as domains are added under backend/<domain>/.
