"""Every config/ YAML is checked against its class once at startup."""

import shutil
from pathlib import Path
from typing import Any

import pytest

import backend.shared.config as config_module
from backend.shared.config import config, yaml_loader
from backend.shared.schemas.config import General

from ....helpers.validation import rejects


@pytest.fixture
def payload() -> dict[str, Any]:
    """The committed general.yaml, for a test to break in one place."""
    return yaml_loader.load_yaml("general.yaml")


def test_the_committed_yaml_loads_into_its_class(payload: dict[str, Any]) -> None:
    assert config.general.model_dump() == payload


def test_a_misspelt_key_is_rejected(payload: dict[str, Any]) -> None:
    payload["llm"]["max_retry"] = payload["llm"].pop("max_retries")
    with rejects(("llm", "max_retry"), "Extra inputs are not permitted"):
        General.model_validate(payload)


def test_a_wrongly_typed_value_is_rejected(payload: dict[str, Any]) -> None:
    payload["llm"]["max_retries"] = "ten"
    with rejects(("llm", "max_retries"), "Input should be a valid integer, unable to parse string as an integer"):
        General.model_validate(payload)


@pytest.mark.parametrize(("field", "bound"), [("max_retries", 0), ("reply_retries", 0), ("max_concurrent_calls", 1)])
def test_a_count_below_its_minimum_is_refused(payload: dict[str, Any], field: str, bound: int) -> None:
    payload["llm"][field] = bound - 1
    with rejects(("llm", field), f"Input should be greater than or equal to {bound}"):
        General.model_validate(payload)


@pytest.mark.parametrize("field", ["location", "main_model", "small_model"])
def test_an_empty_name_is_refused(payload: dict[str, Any], field: str) -> None:
    payload["llm"][field] = ""
    with rejects(("llm", field), "String should have at least 1 character"):
        General.model_validate(payload)


def test_a_key_written_twice_is_refused_naming_its_file_and_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "twice.yaml").write_text("llm:\n  max_retries: 1\n  max_retries: 2\n", encoding="utf-8")
    monkeypatch.setattr(yaml_loader, "CONFIG_DIR", tmp_path)
    with pytest.raises(ValueError) as error:
        yaml_loader.load_yaml("twice.yaml")
    assert str(error.value) == "config/twice.yaml writes the key max_retries twice; the second is at line 3"


def test_a_yaml_file_with_no_class_stops_startup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in config_module.YAML_CLASSES:
        shutil.copy(yaml_loader.CONFIG_DIR / name, tmp_path / name)
    (tmp_path / "stray.yaml").write_text("anything: 1\n", encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(yaml_loader, "CONFIG_DIR", tmp_path)
    with pytest.raises(RuntimeError) as error:
        config_module._load()
    assert str(error.value) == "config/ holds YAML with no class in backend/shared/schemas/config: ['stray.yaml']"
