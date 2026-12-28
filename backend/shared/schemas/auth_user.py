"""The signed-in user, as resolved from a verified ID token."""

from ._base import FrozenModel


class AuthUser(FrozenModel):
    """Identity of the user making a request."""

    uid: str
    # Phone and anonymous sign-ins have no email.
    email: str | None
