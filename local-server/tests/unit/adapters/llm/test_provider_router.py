"""
Unit tests for LLMProviderRouter: Anthropic is the only LLM provider.

Tests verify:
- With no key the router is built with no provider, and every call names llm.anthropic_api_key
- A model id that is not a Claude model is refused before any request
- Completions and chat turns go to Anthropic, with the arguments given
- A rejected key raises a refusal, and every later call is refused without a request:
  nothing falls back to another provider
- An SDK failure of a known kind is raised as the domain's error for it, with a fixed message
- An error event part-way through a streamed response is a provider failure
"""

import json
from typing import Any
from unittest.mock import Mock

import anthropic as anthropic_sdk
import httpx2
import pytest

from adapters.llm.anthropic_provider import AnthropicProvider
from adapters.llm.provider_router import (
    KEY_REJECTED_MESSAGE,
    LLMProviderRouter,
    _completion_error,
)
from domain.chat.entities import ChatMessage
from domain.chat.value_objects import (
    ChatRole,
    ModelTurnEnded,
    StopReason,
    TextBlock,
    TextDelta,
)
from domain.extraction.llm_calls import failure_fields
from domain.pipelines.exceptions import (
    LLMNotConfiguredError,
    LLMProviderError,
    LLMRateLimitError,
    LLMRequestRefusedError,
    LLMTransientError,
)
from domain.pipelines.ports import LLMResponse

MODEL = "claude-sonnet-5-5"
QUESTION = ChatMessage(
    id="m0", conversation_id="c1", seq=0, role=ChatRole.USER, blocks=(TextBlock("hi"),)
)
_REQUEST = httpx2.Request("POST", "https://api.example.invalid/v1/messages")
_SECRET = "sk-ant-0123456789abcdef"


class FakeProvider:
    """Completion provider that answers, or raises the given error, counting calls."""

    def __init__(self, error: Exception | None = None):
        self._error = error
        self.calls = 0

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        self.calls += 1
        if self._error is not None:
            raise self._error
        return LLMResponse(
            content="ok",
            tokens_in=1,
            tokens_out=1,
            duration_ms=0.0,
            finish_reason="end_turn",
            model=model,
        )

    async def complete_async(self, system_prompt, user_prompt, model, **kwargs):
        return self.complete(system_prompt, user_prompt, model, **kwargs)

    def is_model_available(self, model):
        return model.startswith("claude-")

    def list_available_models(self):
        return [MODEL]


class FakeChatModel:
    """Chat model that yields one turn, or raises the given error before any event."""

    def __init__(self, error: Exception | None = None):
        self._error = error
        self.calls = 0

    def list_models(self):
        return [MODEL]

    async def stream_chat(self, **kwargs):
        self.calls += 1
        if self._error is not None:
            raise self._error
        yield TextDelta("ok")
        yield ModelTurnEnded(
            stop_reason=StopReason.END_TURN, tokens_in=1, tokens_out=1, blocks=(TextBlock("ok"),)
        )


class FakeStatusError(Exception):
    """Stands in for an SDK error carrying an HTTP status."""

    def __init__(self, status_code: int = 401):
        super().__init__(f"HTTP {status_code}: {_SECRET}")
        self.status_code = status_code


def _router(provider=None, chat_model=None) -> LLMProviderRouter:
    router = LLMProviderRouter(anthropic_api_key="test-key")
    # Fakes in place of the SDK-backed provider and chat model
    router._provider = provider or FakeProvider()  # type: ignore[assignment]
    router._chat_model = chat_model or FakeChatModel()  # type: ignore[assignment]
    return router


async def _complete(router, model=MODEL, use_async=False):
    if use_async:
        return await router.complete_async(system_prompt="s", user_prompt="u", model=model)
    return router.complete(system_prompt="s", user_prompt="u", model=model)


async def _chat(router, model=MODEL):
    return [
        event
        async for event in router.stream_chat(
            system="sys", messages=[QUESTION], tools=[], model=model
        )
    ]


class TestNoKey:
    def test_the_router_is_built_with_no_provider(self):
        """The app starts without a key; only the features that call a model are off."""
        router = LLMProviderRouter()

        assert router.list_available_providers() == []
        assert router.list_available_models() == []
        assert router.is_model_available(MODEL) is False
        assert router.supports_model(MODEL) is False
        assert router.list_models() == []

    @pytest.mark.parametrize("use_async", [False, True])
    async def test_a_completion_is_refused_naming_the_anthropic_key(self, use_async):
        with pytest.raises(LLMNotConfiguredError) as exc_info:
            await _complete(LLMProviderRouter(), use_async=use_async)

        assert isinstance(exc_info.value, LLMRequestRefusedError)
        message = str(exc_info.value)
        assert "llm.anthropic_api_key" in message
        assert "openrouter" not in message.lower()
        assert "OPENAI" not in message

    async def test_a_chat_turn_is_refused_naming_the_anthropic_key(self):
        with pytest.raises(LLMNotConfiguredError, match="llm.anthropic_api_key"):
            await _chat(LLMProviderRouter())


class TestRouting:
    def test_a_key_builds_the_anthropic_provider_and_chat_model(self):
        router = LLMProviderRouter(anthropic_api_key="test-key")

        assert router.list_available_providers() == ["anthropic"]
        assert router.is_model_available("claude-haiku-5-5")
        assert not router.is_model_available("google/gemini-3-flash-preview")
        assert "claude-sonnet-5-5" in router.list_models()

    def test_a_claude_id_the_provider_does_not_list_is_accepted(self):
        # A dated snapshot or a newer model: Anthropic answers for it, 404 if it has none
        router = LLMProviderRouter(anthropic_api_key="test-key")
        unlisted = "claude-sonnet-4-5-20250929"

        assert unlisted not in router.list_models()
        assert router.is_model_available(unlisted)
        assert router.supports_model(unlisted)

    @pytest.mark.parametrize("use_async", [False, True])
    @pytest.mark.parametrize("model", ["google/gemini-3-flash-preview", "gpt-4o"])
    async def test_a_model_that_is_not_claude_is_refused_before_a_request(self, use_async, model):
        provider = FakeProvider()
        router = _router(provider)

        with pytest.raises(ValueError, match="Anthropic is the only LLM provider"):
            await _complete(router, model, use_async)

        assert provider.calls == 0

    async def test_chat_with_a_model_that_is_not_claude_is_refused(self):
        chat_model = FakeChatModel()
        router = _router(chat_model=chat_model)

        with pytest.raises(ValueError, match="Anthropic is the only LLM provider"):
            await _chat(router, "openai/gpt-4o")

        assert chat_model.calls == 0

    def test_effort_is_passed_on_only_when_given(self):
        provider = Mock()
        provider.is_model_available.return_value = True
        router = _router(provider)

        router.complete("sys", "user", "claude-opus-5-5")
        router.complete("sys", "user", "claude-opus-5-5", max_tokens=64000, effort="high")

        first, second = provider.complete.call_args_list
        assert "effort" not in first.kwargs
        assert second.kwargs["effort"] == "high"
        assert second.kwargs["max_tokens"] == 64000

    @pytest.mark.parametrize("use_async", [False, True])
    async def test_a_completion_goes_to_anthropic(self, use_async):
        provider = FakeProvider()

        response = await _complete(_router(provider), use_async=use_async)

        assert response.content == "ok"
        assert provider.calls == 1

    async def test_a_chat_turn_streams_from_anthropic(self):
        events = await _chat(_router())

        assert [e.text for e in events if isinstance(e, TextDelta)] == ["ok"]
        assert events[-1].stop_reason == StopReason.END_TURN


class TestRejectedKey:
    @pytest.mark.parametrize("use_async", [False, True])
    async def test_a_rejected_key_is_a_refusal_and_refuses_every_later_call(self, use_async):
        error = FakeStatusError(401)
        provider = FakeProvider(error)
        router = _router(provider)

        with pytest.raises(LLMRequestRefusedError) as exc_info:
            await _complete(router, use_async=use_async)

        assert str(exc_info.value) == KEY_REJECTED_MESSAGE
        assert _SECRET not in str(exc_info.value)
        assert exc_info.value.__cause__ is error

        # Nothing falls back: later calls are refused without a request
        with pytest.raises(LLMRequestRefusedError, match="rejected the API key"):
            await _complete(router, use_async=use_async)
        assert provider.calls == 1
        assert router.supports_model(MODEL) is False
        assert router.list_models() == []

    @pytest.mark.parametrize("use_async", [False, True])
    async def test_permission_denied_refuses_that_request_only(self, use_async):
        # A 403 is the key lacking permission for this request, not a rejected key
        error = FakeStatusError(403)
        provider = FakeProvider(error)
        router = _router(provider)

        with pytest.raises(LLMRequestRefusedError, match="lacks permission") as exc_info:
            await _complete(router, use_async=use_async)

        assert MODEL in str(exc_info.value)
        assert exc_info.value.__cause__ is error
        assert router.supports_model(MODEL)
        with pytest.raises(LLMRequestRefusedError, match="lacks permission"):
            await _complete(router, use_async=use_async)
        assert provider.calls == 2

    async def test_a_chat_turn_with_a_rejected_key_raises_and_refuses_later_calls(self):
        error = FakeStatusError(401)
        chat_model = FakeChatModel(error)
        provider = FakeProvider()
        router = _router(provider, chat_model)

        with pytest.raises(FakeStatusError):
            await _chat(router)

        with pytest.raises(LLMRequestRefusedError):
            await _chat(router)
        with pytest.raises(LLMRequestRefusedError):
            await _complete(router)
        assert chat_model.calls == 1
        assert provider.calls == 0


class TestSdkFailures:
    # A failure that outlasted the SDK's own retries, as the SDK raises it,
    # with a text that must not be shown
    SDK_OUTAGES = {
        "overloaded": (
            lambda: anthropic_sdk.InternalServerError(
                f"Overloaded {_SECRET}",
                response=httpx2.Response(529, request=_REQUEST),
                body=None,
            ),
            "Anthropic answered with a server error: 529",
        ),
        "timeout": (
            lambda: anthropic_sdk.APITimeoutError(request=_REQUEST),
            "Anthropic did not answer in time",
        ),
        "connection": (
            lambda: anthropic_sdk.APIConnectionError(
                message=f"Illegal header value b'{_SECRET}'", request=_REQUEST
            ),
            "Anthropic could not be reached",
        ),
    }

    @pytest.mark.parametrize("use_async", [False, True])
    @pytest.mark.parametrize("outage", list(SDK_OUTAGES))
    async def test_an_sdk_outage_is_a_provider_failure_with_a_fixed_message(
        self, use_async, outage
    ):
        make_error, message = self.SDK_OUTAGES[outage]
        error = make_error()
        router = _router(FakeProvider(error))

        with pytest.raises(LLMProviderError) as exc_info:
            await _complete(router, use_async=use_async)

        assert str(exc_info.value) == message
        assert _SECRET not in str(exc_info.value)
        assert exc_info.value.__cause__ is error
        # The SDK already retried it: neither one to ask again nor a refusal
        assert type(exc_info.value) is LLMProviderError
        assert not isinstance(exc_info.value, (LLMTransientError, LLMRequestRefusedError))
        # Not a rejected key: the next request is sent
        assert router.supports_model(MODEL)

    @pytest.mark.parametrize("use_async", [False, True])
    async def test_a_rate_limit_is_raised_as_the_domains_rate_limit(self, use_async):
        error = FakeStatusError(429)
        router = _router(FakeProvider(error))

        with pytest.raises(LLMRateLimitError) as exc_info:
            await _complete(router, use_async=use_async)

        assert str(exc_info.value) == "Anthropic's rate limit was exceeded"
        assert exc_info.value.__cause__ is error
        assert router.supports_model(MODEL)

    @pytest.mark.parametrize("use_async", [False, True])
    async def test_an_unknown_model_is_a_refusal(self, use_async):
        error = FakeStatusError(404)
        router = _router(FakeProvider(error))

        with pytest.raises(LLMRequestRefusedError) as exc_info:
            await _complete(router, use_async=use_async)

        assert str(exc_info.value) == f"Anthropic has no model {MODEL}"
        assert router.supports_model(MODEL)

    @pytest.mark.parametrize("use_async", [False, True])
    async def test_another_error_is_raised_as_it_was(self, use_async):
        error = RuntimeError("boom")

        with pytest.raises(RuntimeError) as exc_info:
            await _complete(_router(FakeProvider(error)), use_async=use_async)

        assert exc_info.value is error
        assert exc_info.value.__cause__ is None


def _stream_with_error_event(error_type: str) -> bytes:
    """A streamed response that starts, then sends an error event part-way through."""
    message: dict[str, Any] = {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 1},
    }
    events = [
        ("message_start", {"type": "message_start", "message": message}),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        ),
        (
            "content_block_delta",
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": "{"},
            },
        ),
        ("error", {"type": "error", "error": {"type": error_type, "message": "secret detail"}}),
    ]
    return "".join(f"event: {e}\ndata: {json.dumps(d)}\n\n" for e, d in events).encode()


class TestStreamedErrorEvents:
    """
    An error event part-way through a streamed response (a request for more
    than 20,000 output tokens is streamed) is the provider failing, as the 5xx
    of a request that does not stream is: LLMProviderError, whose reason a run
    tells its caller.
    """

    @staticmethod
    def router_streaming(error_type: str) -> LLMProviderRouter:
        def handler(request):
            return httpx2.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=_stream_with_error_event(error_type),
            )

        provider = AnthropicProvider("test-key")
        provider._client = anthropic_sdk.Anthropic(
            api_key="test-key",
            http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
            max_retries=0,
        )
        return _router(provider)

    @pytest.mark.parametrize("error_type", ["overloaded_error", "api_error", "rate_limit_error"])
    def test_an_error_event_mid_stream_is_a_provider_failure(self, error_type):
        router = self.router_streaming(error_type)

        with pytest.raises(LLMProviderError) as exc_info:
            router.complete("sys", "user", "claude-opus-5-5", max_tokens=64000)

        error = exc_info.value
        assert not isinstance(error, (LLMRequestRefusedError, LLMRateLimitError))
        assert str(error) == f"Anthropic failed part-way through its answer: {error_type}"
        assert "secret detail" not in str(error)
        assert isinstance(error.__cause__, anthropic_sdk.APIStatusError)
        assert error.__cause__.status_code == 200
        # A run reads it as a provider failure written for its caller
        assert failure_fields(error)["provider_failed"] is True
        assert failure_fields(error)["provider_refused"] is False

    def test_an_overloaded_error_type_with_any_status_is_a_provider_failure(self):
        response = httpx2.Response(418, request=httpx2.Request("POST", "https://x"))
        error = anthropic_sdk.APIStatusError(
            "x", response=response, body={"type": "error", "error": {"type": "overloaded_error"}}
        )

        assert isinstance(_completion_error("m", error), LLMProviderError)

    def test_another_status_error_is_left_as_it_was(self):
        response = httpx2.Response(418, request=httpx2.Request("POST", "https://x"))
        error = anthropic_sdk.APIStatusError("x", response=response, body={"error": {"type": "x"}})

        assert _completion_error("m", error) is error
