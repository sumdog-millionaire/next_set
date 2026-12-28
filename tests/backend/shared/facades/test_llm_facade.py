"""LLMFacade against a stand-in for Gemini's HTTP endpoint: retries, limits, token counts and unusable replies."""

import asyncio
import json
import logging
from collections.abc import Callable

import google.auth
import httpx2
import pytest
from google.oauth2.credentials import Credentials
from pydantic import BaseModel
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError

from backend.shared.config import config
from backend.shared.facades.llm_facade import (
    LLMContentFiltered,
    LLMFacade,
    LLMReplyInvalid,
    ReplyText,
    ToolCalled,
)
from backend.shared.schemas.llm import Turn
from backend.shared.utils.logging import logger

MODEL = "gemini-3.8-flash"
USAGE = {
    "promptTokenCount": 1200,
    "cachedContentTokenCount": 1024,
    "candidatesTokenCount": 3,
    "totalTokenCount": 1203,
}
BUSY = httpx2.Response(
    429,
    headers={"retry-after": "0"},
    json={"error": {"code": 429, "message": "Quota exceeded", "status": "RESOURCE_EXHAUSTED"}},
)


class Bird(BaseModel):
    """A structured reply to ask the model for."""

    name: str


def reply(*parts: dict, finish: str = "STOP") -> dict:
    """The body of a Gemini reply with these parts."""
    return {
        "candidates": [{"content": {"role": "model", "parts": list(parts)}, "finishReason": finish}],
        "usageMetadata": USAGE,
    }


def answer(text: str = "heron", finish: str = "STOP") -> httpx2.Response:
    """A whole reply of plain text."""
    return httpx2.Response(200, json=reply({"text": text}, finish=finish))


def stream(*bodies: dict) -> httpx2.Response:
    """A streamed reply of these chunks, in order."""
    content = "".join(f"data: {json.dumps(body)}\r\n\r\n" for body in bodies)
    return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=content.encode())


@pytest.fixture(autouse=True)
def signed_in(monkeypatch: pytest.MonkeyPatch) -> None:
    """A fake Google login, so nothing reaches the network to sign in."""
    monkeypatch.setattr(google.auth, "default", lambda **kwargs: (Credentials(token="test"), "test-project"))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retry at once, unless the service names a wait."""
    monkeypatch.setattr("backend.shared.facades.llm_facade.wait_retry_after", lambda: lambda state: 0)


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> pytest.LogCaptureFixture:
    """The backend logger's lines; the logger does not propagate to the root."""
    monkeypatch.setattr(logger, "handlers", [caplog.handler])
    return caplog


def facade(handler: Callable) -> LLMFacade:
    """A facade whose requests go to handler."""
    return LLMFacade(transport=httpx2.MockTransport(handler))


def facade_replying(*replies: httpx2.Response) -> tuple[LLMFacade, list[dict]]:
    """A facade that receives each reply in turn, repeating the last, and the request bodies it sent."""
    sent: list[dict] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(json.loads(request.content))
        source = replies[min(len(sent), len(replies)) - 1]
        return httpx2.Response(source.status_code, headers=source.headers, content=source.content)

    return facade(handler), sent


async def ask[T](llm: LLMFacade, output_type: type[T] = str, **options) -> T:
    """One call with the arguments these tests do not vary."""
    return await llm.complete(MODEL, "Name the bird.", "Which bird?", output_type, purpose="test", **options)


async def test_a_reply_is_returned_in_its_output_type() -> None:
    llm, _ = facade_replying(
        httpx2.Response(200, json=reply({"functionCall": {"name": "final_result", "args": {"name": "heron"}}}))
    )
    assert await ask(llm, Bird) == Bird(name="heron")


async def test_the_system_prompt_and_history_are_sent_before_the_message() -> None:
    llm, sent = facade_replying(answer())
    await ask(llm, history=[Turn(role="user", text="Hello."), Turn(role="assistant", text="Hi.")])

    [body] = sent
    assert body["systemInstruction"]["parts"] == [{"text": "Name the bird."}]
    assert [(turn["role"], turn["parts"]) for turn in body["contents"]] == [
        ("user", [{"text": "Hello."}]),
        ("model", [{"text": "Hi."}]),
        ("user", [{"text": "Which bird?"}]),
    ]


async def test_a_history_must_start_with_the_user() -> None:
    llm, sent = facade_replying(answer())
    with pytest.raises(ValueError) as error:
        await ask(llm, history=[Turn(role="assistant", text="Hi.")])
    assert str(error.value) == "a conversation starts with the user"
    assert sent == []


async def test_a_rate_limited_call_is_retried_and_logged(logs: pytest.LogCaptureFixture) -> None:
    llm, sent = facade_replying(BUSY, answer())

    assert await ask(llm) == "heron"
    assert len(sent) == 2
    assert (llm.input_tokens, llm.output_tokens, llm.cached_tokens) == (1200, 3, 1024)
    [retried] = [record for record in logs.records if record.action == "llm_call_retried"]
    assert (retried.purpose, retried.model, retried.status_code, retried.attempt) == ("test", MODEL, 429, 1)


async def test_a_call_still_rate_limited_after_every_retry_raises(logs: pytest.LogCaptureFixture) -> None:
    llm, sent = facade_replying(BUSY)

    with pytest.raises(ModelHTTPError) as error:
        await ask(llm)
    assert error.value.status_code == 429
    assert len(sent) == config.general.llm.max_retries + 1
    [failed] = [record for record in logs.records if record.levelno == logging.ERROR]
    assert (failed.action, failed.purpose, failed.status_code) == ("llm_call_failed", "test", 429)


async def test_a_dropped_connection_is_retried_then_raises() -> None:
    attempts = 0

    def drop(request: httpx2.Request) -> httpx2.Response:
        nonlocal attempts
        attempts += 1
        raise httpx2.ConnectError("connection refused", request=request)

    with pytest.raises(ModelAPIError):
        await ask(facade(drop))
    assert attempts == config.general.llm.max_retries + 1


async def test_a_reply_that_never_fits_its_type_raises_and_counts_every_request() -> None:
    llm, sent = facade_replying(answer("Not the structure asked for."))

    with pytest.raises(LLMReplyInvalid):
        await ask(llm, Bird)
    assert len(sent) == config.general.llm.reply_retries + 1
    assert llm.input_tokens == len(sent) * USAGE["promptTokenCount"]


async def test_a_blocked_prompt_raises_without_a_retry() -> None:
    blocked = httpx2.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}, "usageMetadata": USAGE})
    llm, sent = facade_replying(blocked)

    with pytest.raises(LLMContentFiltered):
        await ask(llm)
    assert len(sent) == 1


@pytest.mark.parametrize(("finish", "raised"), [("MAX_TOKENS", LLMReplyInvalid), ("SAFETY", LLMContentFiltered)])
async def test_part_of_an_answer_never_passes_as_the_whole(finish: str, raised: type[Exception]) -> None:
    llm, _ = facade_replying(answer("Half an ans", finish=finish))
    with pytest.raises(raised):
        await ask(llm)


async def test_no_more_calls_are_in_flight_than_configured() -> None:
    in_flight = peak = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.02)
        in_flight -= 1
        return answer()

    llm = facade(handler)
    await asyncio.gather(*(ask(llm) for _ in range(config.general.llm.max_concurrent_calls + 50)))
    assert peak == config.general.llm.max_concurrent_calls


async def test_a_stream_yields_tool_calls_and_text_and_counts_tokens() -> None:
    def count_birds(place: str) -> str:
        """Count the birds at a place."""
        return "3"

    llm, _ = facade_replying(
        stream(reply({"functionCall": {"name": "count_birds", "args": {"place": "pond"}}})),
        stream(
            {"candidates": [{"content": {"role": "model", "parts": [{"text": "Three "}]}}]}, reply({"text": "birds."})
        ),
    )
    events = [
        event async for event in llm.stream_chat(MODEL, "Be brief.", "How many?", tools=[count_birds], purpose="test")
    ]

    assert events == [ToolCalled("count_birds", {"place": "pond"}), ReplyText("Three "), ReplyText("birds.")]
    assert llm.input_tokens == 2 * USAGE["promptTokenCount"]


async def test_a_stream_cut_off_at_the_limit_raises_after_its_text() -> None:
    llm, _ = facade_replying(stream(reply({"text": "Half an ans"}, finish="MAX_TOKENS")))
    received = []

    with pytest.raises(LLMReplyInvalid) as error:
        async for event in llm.stream_chat(MODEL, "Be brief.", "A question?", purpose="test"):
            received.append(event)  # noqa: PERF401 - a comprehension would lose the events before the error
    assert str(error.value) == "The reply was cut off at the length limit"
    assert received == [ReplyText("Half an ans")]
