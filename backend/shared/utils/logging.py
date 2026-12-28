"""Structured logging: every backend line goes through ``log_message``.

Development writes readable lines to the console and JSON lines to logs/app.jsonl. Test and production write
JSON lines to stdout, which Cloud Run sends to Cloud Logging without any extra package.
"""

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, get_args

from ..config import config

# Backend modules and log_message share handlers through this parent.
logger = logging.getLogger("backend")
logger.setLevel(config.log_level)
logger.propagate = False

LOG_FILE = Path(__file__).resolve().parents[3] / "logs" / "app.jsonl"

FIELDS = ("action", "status", "duration", "reference", "dependency")
# The outside services a line can name, one per facade that logs, so a typo cannot make a second spelling.
Dependency = Literal["blob", "llm"]
# The attributes Python's own log record carries, read from a blank one; log_message set anything else.
STANDARD = frozenset(vars(logging.makeLogRecord({}))) | {"message", "asctime"}
# The keys the JSON formatter writes itself, which a queryable key would overwrite.
FORMATTER_KEYS = frozenset({"function", "logger", "severity", "stack_trace", "timestamp"})


class _JsonFormatter(logging.Formatter):
    """One flat JSON object per line, using the key names Cloud Logging and Error Reporting read."""

    def format(self, record: logging.LogRecord) -> str:
        fields = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "message": record.getMessage(),
            # Every attribute log_message set, its fields and queryable values alike.
            **{key: value for key, value in vars(record).items() if key not in STANDARD},
        }
        if record.exc_info:
            fields["stack_trace"] = self.formatException(record.exc_info)
        return json.dumps(fields)


def _handlers() -> list[logging.Handler]:
    """Choose where log lines go in this environment.

    Returns:
        list[logging.Handler]: console and logs/app.jsonl in development; JSON on stdout elsewhere.
    """
    if config.environment == "development":
        LOG_FILE.parent.mkdir(exist_ok=True)
        file = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file.setFormatter(_JsonFormatter())
        return [logging.StreamHandler(), file]
    stdout = logging.StreamHandler(sys.stdout)
    stdout.setFormatter(_JsonFormatter())
    return [stdout]


# Attached on import so scripts, tests and the API all log.
for _handler in _handlers():
    logger.addHandler(_handler)


def log_message(
    action: str,
    *,
    detail: str = "",
    status: str | None = None,
    duration: float | None = None,
    reference: str | None = None,
    dependency: Dependency | None = None,
    level: str = "info",
    exception: BaseException | None = None,
    queryable: dict[str, str | int | float] | None = None,
) -> None:
    """Write one line, "<action>: <detail>", with the other arguments as attributes to filter on.

    Args:
        action: a snake_case search key, such as "export_finished".
        detail: plain English for a person reading the log, without secrets or personal data.
        status: "started", "completed" or "failed".
        duration: seconds taken.
        reference: the id of the record or request the line is about.
        dependency: the outside service the line is about.
        level: "debug", "info", "warning" or "error".
        exception: adds its full stack trace.
        queryable: values worth filtering on, such as {"rows": 12}; each key becomes its own attribute.

    Raises:
        ValueError: dependency is not in Dependency, or a queryable key would overwrite a built-in attribute.
    """
    if dependency is not None and dependency not in get_args(Dependency):
        raise ValueError(f"dependency {dependency!r} is not one of {sorted(get_args(Dependency))}")
    fields = {
        "action": action,
        "status": status,
        "duration": duration,
        "reference": reference,
        "dependency": dependency,
    }
    extra = {key: value for key, value in fields.items() if value is not None}
    if queryable is not None:
        # A queryable key with a built-in attribute's name would overwrite it, so it is refused.
        clashes = sorted(set(queryable) & (STANDARD | set(FIELDS) | FORMATTER_KEYS))
        if clashes:
            raise ValueError(f"queryable keys {clashes} name built-in log attributes")
        extra |= queryable
    logger.log(
        logging.getLevelNamesMapping()[level.upper()],
        f"{action}: {detail}" if detail else action,
        extra=extra,
        exc_info=(type(exception), exception, exception.__traceback__) if exception is not None else None,
        # Attribute the line to log_message's caller, not to this function.
        stacklevel=2,
    )
