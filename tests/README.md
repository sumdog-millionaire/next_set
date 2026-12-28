# tests/

Tests are written and run only when the user asks for them. The ones here cover the template's shared code.

- `backend/`: mirrors `backend/`. The tests for `shared/utils/retry.py` are in `backend/shared/utils/test_retry.py`.
- `helpers/`: helpers that several test files use.
- `conftest.py`: the settings the offline tests run with.

```bash
uv run pytest                   # offline tests, which need no .env and no Google login
uv run pytest -m integration    # tests that reach live services
```

A facade is tested with its SDK replaced, so the test checks what we send and how we treat each answer. The browser test is in `frontend/tests/e2e/`.
