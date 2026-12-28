"""Log lines carry the attributes and key names that Cloud Logging filters on."""

import json
import logging
import sys
from collections.abc import Iterator
from io import StringIO
from pathlib import Path

import pytest

from backend.shared.utils import logging as app_logging
from backend.shared.utils.logging import log_message


@pytest.fixture
def lines(monkeypatch: pytest.MonkeyPatch) -> Iterator[StringIO]:
    """The JSON lines written during a test."""
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(app_logging._JsonFormatter())
    monkeypatch.setattr(app_logging.logger, "handlers", [handler])
    monkeypatch.setattr(app_logging.logger, "level", logging.INFO)
    yield stream


def written(lines: StringIO) -> list[dict]:
    """The lines so far, parsed."""
    return [json.loads(line) for line in lines.getvalue().splitlines()]


def test_a_line_carries_its_fields_and_names_its_caller(lines: StringIO) -> None:
    log_message("export_finished", status="completed", duration=0.5, dependency="blob", detail="ready")

    [line] = written(lines)
    assert line.pop("timestamp").endswith("+00:00")
    assert line == {
        "severity": "INFO",
        "logger": "backend",
        "module": "test_logging",
        "function": "test_a_line_carries_its_fields_and_names_its_caller",
        "message": "export_finished: ready",
        "action": "export_finished",
        "status": "completed",
        "duration": 0.5,
        "dependency": "blob",
    }


def test_a_backend_module_logger_shares_the_handlers(lines: StringIO) -> None:
    logging.getLogger("backend.example").info("from a module")

    assert [line["message"] for line in written(lines)] == ["from a module"]


def test_an_exception_adds_its_stack_trace(lines: StringIO) -> None:
    try:
        raise ValueError("broken")
    except ValueError as error:
        log_message("export_failed", level="error", exception=error)

    [line] = written(lines)
    assert line["severity"] == "ERROR"
    assert line["stack_trace"].startswith("Traceback (most recent call last)")
    assert line["stack_trace"].endswith("ValueError: broken")


def test_queryable_values_are_attributes_and_stay_out_of_the_message(lines: StringIO) -> None:
    log_message("call_completed", detail="A call finished", queryable={"purpose": "test", "input_tokens": 1200})

    [line] = written(lines)
    assert (line["message"], line["purpose"], line["input_tokens"]) == ("call_completed: A call finished", "test", 1200)


def test_a_queryable_key_that_would_overwrite_an_attribute_is_refused() -> None:
    with pytest.raises(ValueError) as error:
        log_message("call_completed", queryable={"status": "done", "module": "x", "severity": "e", "rows": 3})
    assert str(error.value) == "queryable keys ['module', 'severity', 'status'] name built-in log attributes"


def test_a_dependency_outside_the_allowed_list_is_refused() -> None:
    with pytest.raises(ValueError) as error:
        log_message("model_call", dependency="openai")  # type: ignore[arg-type]
    assert str(error.value) == "dependency 'openai' is not one of ['blob', 'llm']"


@pytest.mark.parametrize("environment", ["test", "production"])
def test_a_deployed_environment_writes_only_json_to_stdout(monkeypatch: pytest.MonkeyPatch, environment: str) -> None:
    monkeypatch.setattr(app_logging.config, "environment", environment)

    [handler] = app_logging._handlers()
    assert isinstance(handler, logging.StreamHandler)
    assert handler.stream is sys.stdout
    assert isinstance(handler.formatter, app_logging._JsonFormatter)


def test_development_also_writes_a_json_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(app_logging.config, "environment", "development")
    monkeypatch.setattr(app_logging, "LOG_FILE", tmp_path / "logs" / "app.jsonl")

    console, file = app_logging._handlers()
    file.close()
    assert console.formatter is None
    assert (tmp_path / "logs" / "app.jsonl").exists()
