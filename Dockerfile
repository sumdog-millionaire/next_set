# The backend image for Cloud Run; it sits at the root because `gcloud run deploy --source .` looks for it here
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /bin/

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"

# Packages first, so a code change does not reinstall them
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY backend ./backend
COPY config ./config

# Run as an ordinary user, who may write only to logs/
RUN useradd --create-home app && mkdir logs && chown app logs
USER app

# Cloud Run sends traffic to port 8080
EXPOSE 8080
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8080"]
