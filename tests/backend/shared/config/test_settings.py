"""The settings every deployment must supply."""

import pytest

from backend.shared.config.settings import Settings

from ....helpers.validation import rejects


@pytest.fixture(autouse=True)
def complete_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every required setting, so each test removes or changes only its own."""
    monkeypatch.setenv("APP_ENVIRONMENT", "production")
    monkeypatch.setenv("APP_GCP_PROJECT_ID", "a-project")
    monkeypatch.setenv("APP_CORS_ORIGINS", '["https://example.com"]')


@pytest.mark.parametrize("field", ["environment", "gcp_project_id", "cors_origins"])
def test_a_missing_required_setting_is_rejected(monkeypatch: pytest.MonkeyPatch, field: str) -> None:
    monkeypatch.delenv(f"APP_{field.upper()}")
    with rejects((field,), "Field required"):
        Settings(_env_file=None)


def test_an_unknown_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENVIRONMENT", "staging")
    with rejects(("environment",), "Input should be 'development', 'test' or 'production'"):
        Settings(_env_file=None)


def test_every_setting_is_read_with_the_app_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_LOG_LEVEL", "DEBUG")
    assert Settings(_env_file=None).model_dump() == {
        "environment": "production",
        "gcp_project_id": "a-project",
        "cors_origins": ["https://example.com"],
        "log_level": "DEBUG",
    }
