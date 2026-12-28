"""Test configuration: settings for the offline suite."""

import os
from pathlib import Path

# Set before any backend import builds the config singleton; a fresh clone has no .env.
os.environ.setdefault("APP_ENVIRONMENT", "development")
# Only without a .env: an environment variable outranks .env and would hide the real project in a live test.
if not Path(".env").exists():
    os.environ.setdefault("APP_GCP_PROJECT_ID", "test-project")
    os.environ.setdefault("APP_CORS_ORIGINS", '["http://localhost:5173"]')
