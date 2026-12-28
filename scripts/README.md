# scripts/

One-off and supporting scripts that are not deployed: data loads, backfills, checks and experiments.

- Group scripts by topic, such as `scripts/db/`.
- Run one from the repo root as a module, such as `uv run python -m scripts.db.load_orders`.
- A script may import from `backend/`, and uses its facades and `config`. `backend/` never imports from `scripts/`.
