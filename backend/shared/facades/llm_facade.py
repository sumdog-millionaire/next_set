"""Model calls through PydanticAI, to Gemini on Vertex AI: typed replies and streamed chat."""

import asyncio
import time
from collections.abc import AsyncIterator, Callable, Sequence
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any
from weakref import WeakKeyDictionary

import httpx2
from pydantic_ai import Agent
from pydantic_ai.exceptions import ContentFilterError, ModelAPIError, ModelHTTPError, UnexpectedModelBehavior
from pydantic_ai.messages import (
    FunctionToolCallEvent,
    ModelMessage,
    ModelRequest,
    ModelResponse,
    PartDeltaEvent,
    PartStartEvent,
    TextPart,
    TextPartDelta,
    UserPromptPart,
)
from pydantic_ai.models import create_async_httpx2_client
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google_cloud import GoogleCloudProvider
from pydantic_ai.retries import AsyncHTTPX2TenacityTransport, RetryConfig, wait_retry_after
from pydantic_ai.run import AgentRunResultEvent
from pydantic_ai.settings import ModelSettings, ThinkingLevel
from pydantic_ai.usage import RunUsage
from tenacity import RetryCallState, retry_if_exception_type, stop_after_attempt

from ..config import config
from ..schemas.llm import Turn
from ..utils.logging import log_message

# Values attached to a log line, such as {"purpose": "summary", "input_tokens": 1200}.
type Queryable = dict[str, str | int | float]

# A rate limit, a timeout or a server error, which the same request can survive a moment later.
RETRYABLE_STATUSES = frozenset({408, 429, 500, 502, 503, 504})


class LLMUnusableReply(Exception):
    """The call produced nothing usable because of what was sent or returned; another call can still succeed."""


class LLMReplyInvalid(LLMUnusableReply):
    """The reply was cut off, or still did not fit its output type after the facade's retries."""


class LLMContentFiltered(LLMUnusableReply):
    """The safety filter blocked the prompt or the reply; the same prompt is blocked again, so a retry cannot help."""


@dataclass(frozen=True)
class ReplyText:
    """A piece of a streamed reply, in the order written."""

    text: str


@dataclass(frozen=True)
class ToolCalled:
    """A tool the model called during a streamed reply; the tool's result stays inside the run."""

    name: str
    # Argument values by name, such as {"place": "pond"}.
    args: dict[str, Any]


# The purpose and model of the call being made, so that the retry log can name them.
_call: ContextVar[Queryable] = ContextVar("llm_call")


def _log_retry(state: RetryCallState) -> None:
    """Log a retry that is about to be made.

    Args:
        state: tenacity's record of the call: its last error, attempt number and planned wait.
    """
    error = state.outcome.exception()
    # A dropped connection or timeout has no status code.
    status = {"status_code": error.response.status_code} if isinstance(error, httpx2.HTTPStatusError) else {}
    log_message(
        "llm_call_retried",
        status="failed",
        level="warning",
        dependency="llm",
        detail="The model call is being retried after a refusal or failure",
        queryable=_call.get()
        | status
        | {
            "error_type": type(error).__name__,
            "attempt": state.attempt_number,
            "wait_seconds": round(state.next_action.sleep, 2),
        },
    )


def _raise_if_retryable(response: httpx2.Response) -> None:
    """Turn a retryable status into an error, which the transport then retries.

    Args:
        response: any answer from the model service; one with another status passes through.

    Raises:
        httpx2.HTTPStatusError: the status is in RETRYABLE_STATUSES.
    """
    if response.status_code in RETRYABLE_STATUSES:
        response.raise_for_status()


# One gate per event loop: an asyncio semaphore cannot be shared across loops.
_gates: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = WeakKeyDictionary()


def _gate() -> asyncio.Semaphore:
    """Cap the calls in flight at once, so a burst queues rather than trips the rate limit.

    Returns:
        asyncio.Semaphore: the running loop's gate, with max_concurrent_calls places.
    """
    loop = asyncio.get_running_loop()
    if loop not in _gates:
        _gates[loop] = asyncio.Semaphore(config.general.llm.max_concurrent_calls)
    return _gates[loop]


def _messages(history: Sequence[Turn]) -> list[ModelMessage]:
    """Convert an earlier conversation into PydanticAI's own message types.

    Args:
        history: the turns so far, oldest first; empty for a new conversation.

    Returns:
        list[ModelMessage]: one message per turn, in the same order.

    Raises:
        ValueError: the first turn is not the user's.
    """
    if history and history[0].role != "user":
        raise ValueError("a conversation starts with the user")
    return [
        ModelRequest(parts=[UserPromptPart(turn.text)])
        if turn.role == "user"
        else ModelResponse(parts=[TextPart(turn.text)])
        for turn in history
    ]


def _refuse_partial(finish_reason: str | None) -> None:
    """Refuse a reply that stopped early, since part of an answer must not pass as the whole.

    Args:
        finish_reason: why the model stopped, such as "stop", "length" or "content_filter".

    Raises:
        LLMContentFiltered: the safety filter stopped the reply.
        LLMReplyInvalid: the reply reached the length limit.
    """
    if finish_reason == "content_filter":
        raise LLMContentFiltered("The reply was filtered")
    if finish_reason == "length":
        raise LLMReplyInvalid("The reply was cut off at the length limit")


def _log_started(call: Queryable, system_prompt: str, user_message: str, history: Sequence[Turn]) -> None:
    """Log the start of one call, with the size of what is sent and never the text itself.

    Args:
        call: the call's purpose and model.
        system_prompt: the instructions sent.
        user_message: the message sent.
        history: the earlier turns sent.
    """
    characters = len(system_prompt) + len(user_message) + sum(len(turn.text) for turn in history)
    log_message(
        "llm_call_started",
        status="started",
        dependency="llm",
        detail="Calling the model",
        queryable=call | {"characters": characters, "turns": len(history)},
    )


def _log_completed(call: Queryable, usage: RunUsage, started: float) -> None:
    """Log one completed call with its token counts.

    Args:
        call: the call's purpose and model.
        usage: the tokens and requests the call spent.
        started: time.perf_counter() when the call began.
    """
    counts: Queryable = {
        # More than one when the model was asked again after an unusable reply, or used a tool.
        "requests": usage.requests,
        "input_tokens": usage.input_tokens,
        "cached_tokens": usage.cache_read_tokens,
        "output_tokens": usage.output_tokens,
        # PydanticAI leaves this count out when the model did no thinking.
        "thinking_tokens": usage.details.get("thoughts_tokens", 0),
    }
    log_message(
        "llm_call_completed",
        status="completed",
        dependency="llm",
        duration=time.perf_counter() - started,
        detail="The model answered",
        queryable=call | counts,
    )


def _log_failure(call: Queryable, error: Exception, started: float) -> None:
    """Log one failed call.

    Args:
        call: the call's purpose and model.
        error: what went wrong; its status code is logged when the service answered with one.
        started: time.perf_counter() when the call began.
    """
    status = {"status_code": error.status_code} if isinstance(error, ModelHTTPError) else {}
    log_message(
        "llm_call_failed",
        status="failed",
        level="error",
        dependency="llm",
        duration=time.perf_counter() - started,
        detail=f"The model call failed: {error}",
        queryable=call | {"error_type": type(error).__name__} | status,
    )


class LLMFacade:
    """Run model calls without exposing PydanticAI or the provider to callers.

    To change provider, change _model and the provider built in __init__; callers stay the same.

    Attributes:
        input_tokens: tokens sent by every call of this instance, so a caller can price a run.
        output_tokens: tokens received by every call of this instance.
        cached_tokens: the part of input_tokens that was served from the provider's cache.
    """

    def __init__(self, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        """Build the provider, signed in with the Google login of the process.

        Args:
            transport: replaces the network in tests; None sends real requests.
        """
        llm = config.general.llm
        retrying = AsyncHTTPX2TenacityTransport(
            RetryConfig(
                retry=retry_if_exception_type((httpx2.HTTPStatusError, httpx2.TransportError)),
                # Waits as long as the service asks, and otherwise longer each time.
                wait=wait_retry_after(),
                stop=stop_after_attempt(llm.max_retries + 1),
                before_sleep=_log_retry,
                # The caller sees the call's own error, not tenacity's RetryError.
                reraise=True,
            ),
            wrapped=transport,
            validate_response=_raise_if_retryable,
        )
        self._provider = GoogleCloudProvider(
            project=config.gcp_project_id,
            location=llm.location,
            http_client=create_async_httpx2_client(transport=retrying),
        )
        self.input_tokens = 0
        self.output_tokens = 0
        self.cached_tokens = 0

    def _model(self, name: str) -> GoogleModel:
        """Return the PydanticAI model for a model name, such as "gemini-3.8-flash"."""
        return GoogleModel(name, provider=self._provider)

    def _add_tokens(self, usage: RunUsage) -> None:
        """Add one call's tokens to this instance's totals."""
        self.input_tokens += usage.input_tokens
        self.output_tokens += usage.output_tokens
        self.cached_tokens += usage.cache_read_tokens

    async def complete[T](
        self,
        model: str,
        system_prompt: str,
        user_message: str,
        output_type: type[T],
        history: Sequence[Turn] = (),
        temperature: float | None = None,
        thinking: ThinkingLevel | None = None,
        *,
        purpose: str,
    ) -> T:
        """Ask the model for one whole reply, checked against a type.

        Args:
            model: the model's name, normally config.general.llm.main_model or small_model.
            system_prompt: the instructions for the model.
            user_message: the message to answer.
            output_type: str for plain text, or a Pydantic model for a structured reply.
            history: the earlier conversation, oldest first.
            temperature: sent only when given; otherwise the model uses its own default.
            thinking: how hard to think, such as "low" or "high"; sent only when given.
            purpose: the step making the call, for the logs, in snake_case, such as "document_summary".

        Returns:
            T: an instance of output_type.

        Raises:
            LLMReplyInvalid: the reply was cut off or never fitted output_type.
            LLMContentFiltered: the safety filter blocked the prompt or the reply.
            ModelAPIError: the service still failed or refused after every retry.
        """
        settings = ModelSettings()
        if temperature is not None:
            settings["temperature"] = temperature
        if thinking is not None:
            settings["thinking"] = thinking
        agent = Agent(
            self._model(model),
            instructions=system_prompt,
            output_type=output_type,
            retries=config.general.llm.reply_retries,
            model_settings=settings,
        )
        messages = _messages(history)
        call: Queryable = {"purpose": purpose, "model": model}
        started = time.perf_counter()
        _log_started(call, system_prompt, user_message, history)
        # Filled request by request, so a call that fails still counts the tokens it spent.
        usage = RunUsage()
        token = _call.set(call)
        try:
            async with _gate():
                result = await agent.run(user_message, message_history=messages, usage=usage)
            _refuse_partial(result.response.finish_reason)
        except (LLMUnusableReply, ModelAPIError) as error:
            _log_failure(call, error, started)
            raise
        # ContentFilterError is a kind of UnexpectedModelBehavior, so it is caught first.
        except ContentFilterError as error:
            _log_failure(call, error, started)
            raise LLMContentFiltered(str(error)) from error
        except UnexpectedModelBehavior as error:
            _log_failure(call, error, started)
            raise LLMReplyInvalid(str(error)) from error
        finally:
            _call.reset(token)
            self._add_tokens(usage)
        _log_completed(call, usage, started)
        return result.output

    async def stream_chat(
        self,
        model: str,
        system_prompt: str,
        user_message: str,
        history: Sequence[Turn] = (),
        tools: Sequence[Callable[..., str]] = (),
        *,
        purpose: str,
    ) -> AsyncIterator[ReplyText | ToolCalled]:
        """Stream a chat reply as it is written.

        Args:
            model: the model's name, normally config.general.llm.main_model or small_model.
            system_prompt: the instructions for the model.
            user_message: the message to answer.
            history: the earlier conversation, oldest first.
            tools: functions the model may call and run itself; it reads each one's type hints and docstring.
            purpose: the step making the call, for the logs, in snake_case, such as "support_chat".

        Yields:
            ReplyText | ToolCalled: each piece of text, and each tool call, as it happens.

        Raises:
            LLMReplyInvalid: the reply was cut off; the text already yielded is not a whole answer.
            LLMContentFiltered: the safety filter blocked the prompt or the reply.
            ModelAPIError: the service still failed or refused after every retry.
        """
        agent = Agent(self._model(model), instructions=system_prompt, tools=list(tools))
        messages = _messages(history)
        call: Queryable = {"purpose": purpose, "model": model}
        started = time.perf_counter()
        _log_started(call, system_prompt, user_message, history)
        usage = RunUsage()
        token = _call.set(call)
        try:
            async with (
                _gate(),
                agent.run_stream_events(user_message, message_history=messages, usage=usage) as stream,
            ):
                async for event in stream:
                    # A text part opens with its first words, then grows by deltas.
                    if isinstance(event, PartStartEvent) and isinstance(event.part, TextPart) and event.part.content:
                        yield ReplyText(event.part.content)
                    elif isinstance(event, PartDeltaEvent) and isinstance(event.delta, TextPartDelta):
                        yield ReplyText(event.delta.content_delta)
                    elif isinstance(event, FunctionToolCallEvent):
                        yield ToolCalled(event.part.tool_name, event.part.args_as_dict())
                    # The last event, which carries the finished reply.
                    elif isinstance(event, AgentRunResultEvent):
                        _refuse_partial(event.result.response.finish_reason)
        except ContentFilterError as error:
            _log_failure(call, error, started)
            raise LLMContentFiltered(str(error)) from error
        except Exception as error:
            _log_failure(call, error, started)
            raise
        finally:
            _call.reset(token)
            self._add_tokens(usage)
        _log_completed(call, usage, started)
