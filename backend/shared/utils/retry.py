"""The shared retry decorator: a WARNING before each retry and one ERROR when the call finally fails."""

from collections.abc import Callable
from typing import Any

from tenacity import RetryCallState, retry, retry_if_exception_type, wait_exponential

from .logging import Dependency, log_message


def build_retry(
    attempts: int, should_retry: Callable[[BaseException], bool], dependency: Dependency
) -> Callable[..., Any]:
    """Build a decorator that retries a call, waiting longer each time.

    Args:
        attempts: the most times to try, the first included; 1 only logs the failure.
        should_retry: given the error, returns True when a second try could succeed.
        dependency: the outside service the call reaches, named in every line logged.

    Returns:
        Callable[..., Any]: a decorator, used as RETRY = build_retry(...) and then @RETRY on a function.
    """

    def log_retry(retry_state: RetryCallState) -> None:
        """Log the failure as a WARNING, because another attempt follows."""
        log_message(
            "retry_attempt",
            detail=f"A call failed and will be retried: {retry_state.outcome.exception()}",
            level="warning",
            dependency=dependency,
            queryable={
                "retried_function": retry_state.fn.__name__,
                "attempt": retry_state.attempt_number,
                "wait_seconds": round(retry_state.next_action.sleep),
            },
        )

    def is_final(retry_state: RetryCallState) -> bool:
        """Whether this was the last attempt, or an error a second try would not fix."""
        return retry_state.attempt_number >= attempts or not should_retry(retry_state.outcome.exception())

    def log_final(retry_state: RetryCallState) -> None:
        """Log the final failure; tenacity calls this after every failed attempt."""
        if is_final(retry_state):
            error = retry_state.outcome.exception()
            log_message(
                "call_failed",
                status="failed",
                detail=f"A call failed after its last attempt: {error}",
                level="error",
                exception=error,
                dependency=dependency,
                queryable={
                    "retried_function": retry_state.fn.__name__,
                    "attempts": retry_state.attempt_number,
                    "error_type": type(error).__name__,
                },
            )

    return retry(
        # Every error passes through the hooks, and is_final decides when to stop.
        retry=retry_if_exception_type(Exception),
        stop=is_final,
        wait=wait_exponential(multiplier=2, min=2, max=60),
        before_sleep=log_retry,
        after=log_final,
        # The caller sees the call's own error, not tenacity's RetryError.
        reraise=True,
    )
