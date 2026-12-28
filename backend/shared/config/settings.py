"""Environment variables and secrets, loaded with pydantic-settings."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every environment variable the backend reads, from the process or the local .env.

    Each carries the APP_ prefix. A required setting has no default, so a missing one fails at startup.
    """

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "test", "production"]
    # One project serves Firebase Auth, the models and storage; a Firebase project is a Google Cloud project.
    gcp_project_id: str
    # Browser origins allowed to call the API, as a JSON list.
    cors_origins: list[str]

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
