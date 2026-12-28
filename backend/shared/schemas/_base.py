"""The base class every shared schema extends."""

from pydantic import BaseModel, ConfigDict


class FrozenModel(BaseModel):
    """Rejects unknown keys and refuses to reassign a field after construction."""

    model_config = ConfigDict(extra="forbid", frozen=True)
