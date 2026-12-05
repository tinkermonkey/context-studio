"""
The LLM adapter in front of Anthropic, the only LLM provider.

Completions go to the Anthropic provider and tool-calling chat turns to the
Anthropic chat model. There is no other provider and nothing to fall back to:
a model id that is not a Claude model is refused before any request is sent.

A completion that fails because Anthropic rejected the API key, has no such
model, is rate limited, or failed to answer (a server error, a timeout, no
connection) raises the domain's LLMProviderError for it, so a run can tell a
failure every request will meet from one about a single request, and can tell
its caller what happened. Once the key has been rejected, every later
completion and chat turn is refused without a request.

This adapter implements the LLMProvider and ChatModel ports and is used by the
Knowledge Extraction and LLM Pipeline services.
"""

import re
from typing import AsyncIterator, Literal, Sequence

from adapters.llm.anthropic_chat import AnthropicChatModel
from adapters.llm.anthropic_provider import AnthropicProvider
from domain.chat.entities import ChatMessage
from domain.chat.value_objects import ModelEvent, ToolSpec
from domain.pipelines.exceptions import (
    LLM_NOT_CONFIGURED_MESSAGE,
    LLMNotConfiguredError,
    LLMProviderError,
    LLMRateLimitError,
    LLMRequestRefusedError,
)
from domain.pipelines.ports import LLMResponse
from utils.logger import get_logger

logger = get_logger(__name__)

PROVIDER_NAME = "anthropic"

# HTTP status meaning "Anthropic will not accept our API key" (the SDK's
# AuthenticationError). Only it disables the router: a 403 (PermissionDeniedError)
# is the key lacking permission for one request, such as one model, so it
# refuses that request alone.
_KEY_REJECTED_STATUS = 401
_PERMISSION_DENIED_STATUS = 403
# Every Claude model id starts with it; Anthropic answers 404 for one it does not serve
_CLAUDE_MODEL_PREFIX = "claude-"

KEY_REJECTED_MESSAGE = (
    "Anthropic rejected the API key in llm.anthropic_api_key. Set a working key in"
    " Settings (or in config.json) and restart."
)


def _is_auth_failure(error: Exception) -> bool:
    """Return True if the error is Anthropic rejecting the API key."""
    return getattr(error, "status_code", None) == _KEY_REJECTED_STATUS


def _is_claude_model(model: str) -> bool:
    """Whether the id names a Claude model, listed or not (a dated snapshot, a newer model)."""
    return isinstance(model, str) and model.startswith(_CLAUDE_MODEL_PREFIX)


def _completion_error(model: str, error: Exception) -> Exception:
    """
    What a failed completion is raised as. A domain error is returned as it
    is. An SDK error of a known kind becomes the domain's error for it, with a
    fixed message that names the kind and never quotes the SDK error's text:

    - an HTTP status that every request for the model will meet is a refusal
      or the rate limit;
    - a server error, a timeout or a failed connection is a plain
      LLMProviderError, neither a refusal nor one to ask again: the SDK has
      already retried it;
    - so is an error event part-way through a streamed response
      (_streamed_error_type), which the SDK does not retry: asking again
      would pay for the whole answer again.

    Any other error is returned as it is.
    """
    # Deferred: the SDK is heavy and only a failed request needs its error classes
    import anthropic

    if isinstance(error, LLMProviderError):
        return error
    status = getattr(error, "status_code", None)
    if status == _KEY_REJECTED_STATUS:
        return LLMRequestRefusedError(KEY_REJECTED_MESSAGE)
    if status == _PERMISSION_DENIED_STATUS:
        return LLMRequestRefusedError(
            f"Anthropic refused this request for model {model}: the API key lacks permission"
        )
    if status == 404:
        return LLMRequestRefusedError(f"Anthropic has no model {model}")
    if status == 429:
        return LLMRateLimitError("Anthropic's rate limit was exceeded")
    if isinstance(status, int) and (status == 408 or status >= 500):
        return LLMProviderError(f"Anthropic answered with a server error: {status}")
    streamed = _streamed_error_type(error)
    if streamed is not None:
        return LLMProviderError(f"Anthropic failed part-way through its answer: {streamed}")
    # The SDK's timeout error subclasses its connection error
    if isinstance(error, anthropic.APITimeoutError):
        return LLMProviderError("Anthropic did not answer in time")
    if isinstance(error, anthropic.APIConnectionError):
        return LLMProviderError("Anthropic could not be reached")
    return error


# The error types a provider reports for a failure of its own, whatever the
# HTTP status the error came with
_SERVER_ERROR_TYPES = ("overloaded_error", "api_error")
_ERROR_TYPE = re.compile(r"^[a-z_]{1,40}$")


def _streamed_error_type(error: Exception) -> str | None:
    """
    The error type of a failure that came as an Anthropic error event
    part-way through a streamed response (an `overloaded_error` after
    `message_start`, say). The SDK raises it as an APIStatusError with the
    stream's status, 200, which no status check above maps; the same failure
    of a request that does not stream comes as a 5xx. None for any other
    error. Only the type is returned, a word from the API's fixed list, never
    the error's text.
    """
    # Deferred: the SDK is heavy and only a failed request needs its error classes
    import anthropic

    if not isinstance(error, anthropic.APIStatusError):
        return None
    body = getattr(error, "body", None)
    detail = body.get("error") if isinstance(body, dict) else None
    kind = detail.get("type") if isinstance(detail, dict) else None
    kind = kind if isinstance(kind, str) and _ERROR_TYPE.match(kind) else None
    if error.status_code == 200 or kind in _SERVER_ERROR_TYPES:
        return kind or "error"
    return None


class LLMProviderRouter:
    """
    Sends LLM requests to Anthropic, the only LLM provider.

    With no key it is built with no provider: the app runs (many workflows
    need no model), and every completion or chat turn raises
    LLMNotConfiguredError. A model id that is not a Claude model id is refused with
    a ValueError before a request is sent. When Anthropic rejects the key, the
    request raises LLMRequestRefusedError and so does every later one, without
    a request: nothing falls back to another provider.
    """

    def __init__(self, anthropic_api_key: str = "") -> None:
        """
        Args:
            anthropic_api_key: The Anthropic API key from config.json
                (llm.anthropic_api_key); empty when none is set
        """
        self._provider: AnthropicProvider | None = None
        self._chat_model: AnthropicChatModel | None = None
        self._key_rejected = False
        if not anthropic_api_key:
            logger.warning(LLM_NOT_CONFIGURED_MESSAGE)
            return
        self._provider = AnthropicProvider(anthropic_api_key)
        self._chat_model = AnthropicChatModel(anthropic_api_key)
        logger.info("Anthropic provider initialized")

    def _usable_provider(self, model: str) -> AnthropicProvider:
        """
        The provider to send a request for the model to.

        Raises:
            LLMNotConfiguredError: If no key is configured
            LLMRequestRefusedError: If Anthropic has rejected the key
            ValueError: If the model id is not a Claude model id
        """
        if self._provider is None:
            raise LLMNotConfiguredError()
        if self._key_rejected:
            raise LLMRequestRefusedError(KEY_REJECTED_MESSAGE)
        if not _is_claude_model(model):
            raise ValueError(
                f"No provider available for model: {model}"
                " (Anthropic is the only LLM provider; use a Claude model id)"
            )
        return self._provider

    def _reject_key(self, error: Exception) -> None:
        """Refuse every later request: Anthropic rejected the key."""
        self._key_rejected = True
        logger.error(
            f"Anthropic rejected its API key (HTTP {getattr(error, 'status_code', '?')}:"
            f" {type(error).__name__}); LLM calls are refused until the key is fixed"
        )

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
        timeout: float | None = None,
        seed: int | None = None,
        effort: str | None = None,
    ) -> LLMResponse:
        """
        Request a completion from Anthropic.

        Args:
            effort: How much the model thinks ("low" to "max"); passed on only
                when given

        Raises:
            LLMNotConfiguredError: If no key is configured
            ValueError: If the model id is not a Claude model id
            LLMRequestRefusedError: If Anthropic rejected the key, now or in an
                earlier call, or has no such model
            LLMRateLimitError: If the rate limit turned the request away
            LLMProviderError: If Anthropic failed to answer in another known
                way (a server error, a timeout, no connection)
            Exception: The SDK's own error for any other failure
        """
        provider = self._usable_provider(model)
        try:
            return provider.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
                timeout=timeout,
                seed=seed,
                **({"effort": effort} if effort is not None else {}),
            )
        except Exception as e:
            failure = self._failure(model, e)
            if failure is e:
                raise
            raise failure from e

    async def complete_async(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
        timeout: float | None = None,
        seed: int | None = None,
    ) -> LLMResponse:
        """Request a completion from Anthropic (async version); raises as `complete` does."""
        provider = self._usable_provider(model)
        try:
            return await provider.complete_async(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
                timeout=timeout,
                seed=seed,
            )
        except Exception as e:
            failure = self._failure(model, e)
            if failure is e:
                raise
            raise failure from e

    def _failure(self, model: str, error: Exception) -> Exception:
        """What a failed completion raises; a rejected key also refuses later requests."""
        if _is_auth_failure(error):
            self._reject_key(error)
        return _completion_error(model, error)

    def supports_model(self, model: str) -> bool:
        """Whether chat can use the model: a key is set, not rejected, and the id names a Claude model."""
        return self._provider is not None and not self._key_rejected and _is_claude_model(model)

    def list_models(self) -> list[str]:
        """The Claude model ids chat can use; none without a usable key."""
        if self._chat_model is None or self._key_rejected:
            return []
        return self._chat_model.list_models()

    async def stream_chat(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        model: str,
        max_tokens: int = 16000,
    ) -> AsyncIterator[ModelEvent]:
        """
        Stream one tool-calling chat turn from Anthropic. Implements the ChatModel port.

        Raises:
            LLMNotConfiguredError: If no key is configured
            LLMRequestRefusedError: If Anthropic has rejected the key
            ValueError: If the model id is not a Claude model id
            Exception: The SDK's own error for any failure of the turn; a
                rejected key also refuses every later request
        """
        self._usable_provider(model)
        assert self._chat_model is not None
        try:
            async for event in self._chat_model.stream_chat(
                system=system,
                messages=messages,
                tools=tools,
                model=model,
                max_tokens=max_tokens,
            ):
                yield event
        except Exception as e:
            if _is_auth_failure(e):
                self._reject_key(e)
            raise

    def forget(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
    ) -> None:
        """Nothing to drop: Anthropic keeps no responses for us."""

    def is_model_available(self, model: str) -> bool:
        """Whether a key is configured and the id names a Claude model."""
        return self._provider is not None and _is_claude_model(model)

    def list_available_models(self) -> list[str]:
        """The Claude model ids Anthropic serves; none without a key."""
        return self._provider.list_available_models() if self._provider else []

    def list_available_providers(self) -> list[str]:
        """["anthropic"] when a key is configured, else []."""
        return [PROVIDER_NAME] if self._provider else []
