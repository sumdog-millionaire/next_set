"""The shape of config/general.yaml, checked once at startup."""

from pydantic import Field

from .._base import FrozenModel


class Llm(FrozenModel):
    """Limits and model names for LLMFacade."""

    # The Google Cloud location that serves the models.
    location: str = Field(min_length=1)
    # Retries of a rate-limited, failed or dropped call.
    max_retries: int = Field(ge=0)
    # Times the model is asked again after a reply that does not fit its output type.
    reply_retries: int = Field(ge=0)
    # Calls the process sends at once; the rest wait their turn.
    max_concurrent_calls: int = Field(ge=1)
    # Passed as the facade's model argument.
    main_model: str = Field(min_length=1)
    small_model: str = Field(min_length=1)


class General(FrozenModel):
    """Everything in general.yaml, one field per topic."""

    llm: Llm
