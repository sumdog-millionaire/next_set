"""build_retry logs a WARNING before each retry and one ERROR when the call finally fails."""

import logging
from collections.abc import Callable

import pytest
from tenacity import wait_none

from backend.shared.utils.logging import logger
from backend.shared.utils.retry import build_retry

# Three attempts, retrying only a dropped connection.
RETRY = build_retry(3, lambda error: isinstance(error, ConnectionError), "blob")


@pytest.fixture(autouse=True)
def captured(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    """Send the backend logger's lines to caplog; the logger does not propagate to the root."""
    monkeypatch.setattr(logger, "handlers", [caplog.handler])


def failing_with(*outcomes: Exception | None) -> Callable[[], str]:
    """A retried call that raises each outcome in turn, and answers "ok" at a None."""
    remaining = iter(outcomes)

    @RETRY
    def call() -> str:
        error = next(remaining)
        if error is not None:
            raise error
        return "ok"

    return call.retry_with(wait=wait_none())


def lines(caplog: pytest.LogCaptureFixture) -> list[tuple[str, str]]:
    """The level and named service of each line."""
    return [(logging.getLevelName(record.levelno), record.dependency) for record in caplog.records]


def test_a_call_that_recovers_logs_only_a_warning(caplog: pytest.LogCaptureFixture) -> None:
    assert failing_with(ConnectionError("dropped"), None)() == "ok"
    assert lines(caplog) == [("WARNING", "blob")]


def test_a_call_that_keeps_failing_raises_its_own_error(caplog: pytest.LogCaptureFixture) -> None:
    with pytest.raises(ConnectionError) as error:
        failing_with(*[ConnectionError("down")] * 3)()
    assert str(error.value) == "down"
    assert lines(caplog) == [("WARNING", "blob"), ("WARNING", "blob"), ("ERROR", "blob")]


def test_an_error_not_worth_retrying_fails_at_once(caplog: pytest.LogCaptureFixture) -> None:
    with pytest.raises(ValueError) as error:
        failing_with(ValueError("bad request"))()
    assert str(error.value) == "bad request"
    assert lines(caplog) == [("ERROR", "blob")]
