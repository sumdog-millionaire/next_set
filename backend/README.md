# backend/

The Python backend, built with FastAPI.

- `main.py`: the app, with `/health`, `/me` and every domain's router.
- `shared/`: code that more than one domain uses. See [shared/](shared/README.md).
- `<domain>/`: one folder per part of the product, such as `orders/`. The template has none on purpose.

## Adding a domain

1. Create `backend/<domain>/` with an `__init__.py`.
2. Put its routes in `api.py`, its own Pydantic shapes in `schemas.py`, and its logic in plainly named files, such as `pricing.py`.
3. Register its router in `main.py` with `app.include_router(...)`.
A route reads the request, calls the logic and returns a schema. The logic knows nothing about HTTP, so a script or a test can call it too.

## Style

Simple, readable, Pythonic code, written once. Imports are relative, such as `from ..shared.config import config`. Every function has type hints and a docstring that states the data in and out. The full rules and an example are in [CLAUDE.md](../CLAUDE.md).
