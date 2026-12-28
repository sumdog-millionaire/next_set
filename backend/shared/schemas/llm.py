"""The shapes LLMFacade takes from its callers."""

from typing import Literal

from ._base import FrozenModel


class Turn(FrozenModel):
    """One message: what was asked of the model, or what it returned, as text."""

    role: Literal["user", "assistant"]
    text: str
