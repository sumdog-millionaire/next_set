"""Check the field and reason Pydantic rejected, without matching its formatted traceback."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from pydantic import ValidationError


@contextmanager
def rejects(location: tuple[str | int, ...], message: str) -> Iterator[None]:
    """Pass only when the block raises a ValidationError naming this location with this message."""
    with pytest.raises(ValidationError) as error:
        yield
    assert (location, message) in [(item["loc"], item["msg"]) for item in error.value.errors()]
