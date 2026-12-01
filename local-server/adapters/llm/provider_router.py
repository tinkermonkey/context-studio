"""
LLM provider router implementation.

Routes requests to the appropriate LLM provider based on the model identifier.
Manages multiple LLM providers (OpenAI, Anthropic, etc.) and routes completion
requests to the appropriate provider based on model availability. When a provider
rejects its API key (HTTP 401/403), the request falls through to the next provider
that supports the model, and the rejecting provider is skipped from then on. Chat
turns also fall through, for that call only, when a provider can't be reached.
A completion that fails because the last provider rejected its key, has no such
model, is rate limited, or failed to answer (a server error, a timeout, no
connection) raises the domain's LLMProviderError for it, so a run can tell a
failure every request will meet from one about a single request, and can tell
its caller what happened. So does every later completion for a model left with
no provider by rejected keys.

This adapter implements the LLMProvider port and is used by the Knowledge Extraction
and LLM Pipeline services.
"""

import re
from typing import AsyncIterator, Literal, Protocol, Sequence

import httpx

from adapters.llm.anthropic_chat import AnthropicChatModel
from adapters.llm.anthropic_provider import AnthropicProvider
from adapters.llm.openai_provider import OpenAIProvider
from adapters.llm.openrouter_chat import OpenRouterChatModel
from adapters.llm.openrouter_provider import OpenRouterProvider
from domain.chat.entities import ChatMessage
from domain.chat.value_objects import ModelEvent, ToolSpec
from domain.pipelines.exceptions import (
    LLM_NOT_CONFIGURED_MESSAGE,
    LLMNotConfiguredError,
    LLMProviderError,
    LLMRateLimitError,
    LLMRequestRefusedError,
)
from domain.pipelines.ports import LLMProvider, LLMResponse
from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

logger = get_logger(__name__)

# HTTP statuses meaning "this provider will not accept our API key". The OpenAI and
# Anthropic SDK errors (AuthenticationError / PermissionDeniedError) carry them as
# `status_code`.
_AUTH_FAILURE_STATUSES = (401, 403)


def _is_auth_failure(error: Exception) -> bool:
    """Return True if the error is a provider rejecting its API key."""
    return getattr(error, "status_code", None) in _AUTH_FAILURE_STATUSES


def _timeout_errors() -> tuple[type[Exception], ...]:
    """
    The SDKs' errors for a request that got no answer in time; they subclass the
    SDKs' connection errors.
    """
    # Deferred: the SDKs are heavy and only a failed request needs their error classes
    import anthropic
    import openai

    return (anthropic.APITimeoutError, openai.APITimeoutError)


def _completion_error(name: str, model: str, error: Exception) -> Exception:
    """
    What a provider's failed completion is raised as. The domain errors
    OpenRouterProvider raises itself are returned as they are. An SDK error
    (OpenAI, Anthropic) of a known kind becomes the domain's error for it, with
    a fixed message that names the provider and the kind and never quotes the
    SDK error's text:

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
    if isinstance(error, LLMProviderError):
        return error
    status = getattr(error, "status_code", None)
    if status in _AUTH_FAILURE_STATUSES:
        return LLMRequestRefusedError(f"The {name} provider rejected its API key")
    if status == 404:
        return LLMRequestRefusedError(f"The {name} provider has no model {model}")
    if status == 429:
        return LLMRateLimitError(f"The {name} provider's rate limit was exceeded")
    if isinstance(status, int) and (status == 408 or status >= 500):
        return LLMProviderError(f"The {name} provider answered with a server error: {status}")
    streamed = _streamed_error_type(error)
    if streamed is not None:
        return LLMProviderError(
            f"The {name} provider failed part-way through its answer: {streamed}"
        )
    if isinstance(error, _timeout_errors()):
        return LLMProviderError(f"The {name} provider did not answer in time")
    if isinstance(error, _connection_errors()):
        return LLMProviderError(f"The {name} provider could not be reached")
    return error


# The error types a provider reports for a failure of its own, whatever the
# HTTP status the error came with
_SERVER_ERROR_TYPES = ("overloaded_error", "api_error")
_ERROR_TYPE = re.compile(r"^[a-z_]{1,40}$")


def _streamed_error_type(error: Exception) -> str | None:
    """
    The error type of a provider failure that came as an Anthropic error event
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


# Errors meaning "the provider could not be reached or did not answer in time":
# the SDKs' connection errors (their timeout errors subclass them) and httpx's
# transport errors (connect errors and timeouts), which the OpenRouter chat
# adapter wraps in a ChatModelError raised from the original.
def _connection_errors() -> tuple[type[BaseException], ...]:
    """The error classes meaning "the provider could not be reached or did not answer"."""
    # Deferred: the SDKs are heavy and only a failed request needs their error classes
    import anthropic
    import openai

    return (anthropic.APIConnectionError, openai.APIConnectionError, httpx.TransportError)


def _is_connection_failure(error: BaseException | None) -> bool:
    """Return True if the error, or an error it was raised from, is a connection failure."""
    while error is not None:
        if isinstance(error, _connection_errors()):
            return True
        error = error.__cause__
    return False


class _ProviderChatModel(Protocol):
    """What the router asks of one provider's chat adapter (the router decides supports_model)."""

    def list_models(self) -> list[str]: ...

    def stream_chat(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        model: str,
        max_tokens: int = 16000,
    ) -> AsyncIterator[ModelEvent]: ...


class LLMProviderRouter:
    """
    Routes LLM requests to appropriate providers based on model.

    Manages multiple LLM providers and routes completion requests to the correct
    provider based on which models are available. Initialization errors are logged
    and tolerated as long as at least one configured provider succeeds. A ValueError
    is raised if all configured providers fail to initialize.

    Providers are tried in registration order (openai, anthropic, openrouter). If a
    provider rejects its API key, the router logs a warning, stops using that
    provider, and tries the next provider that supports the model. A completion's
    other errors are raised as _completion_error gives them.

    `stream_chat` implements the ChatModel port for tool-calling chat with the same
    provider order and auth fallback, over the providers that have a streaming chat
    adapter (Anthropic and OpenRouter). Chat also falls through when a provider
    can't be reached (connection error or timeout), without rejecting it, since
    that may be transient.
    """

    def __init__(
        self,
        openai_api_key: str = "",
        anthropic_api_key: str = "",
        openrouter_api_key: str = "",
    ) -> None:
        """
        Initialize the LLM provider router with API keys.

        Args:
            openai_api_key: OpenAI API key (optional)
            anthropic_api_key: Anthropic API key (optional)
            openrouter_api_key: OpenRouter API key (optional)

        Raises:
            ValueError: If keys are provided but every configured provider fails to initialize.
                With no keys at all the router is built with no providers.
        """
        self._providers: dict[str, LLMProvider] = {}
        # Streaming tool-calling chat models, keyed by the same provider names.
        # OpenAI has none, so chat routes to Anthropic or OpenRouter only.
        self._chat_models: dict[str, _ProviderChatModel] = {}
        self._rejected_providers: set[str] = set()
        init_errors: dict[str, Exception] = {}

        self._no_key_configured = (
            not openai_api_key and not anthropic_api_key and not openrouter_api_key
        )
        if self._no_key_configured:
            # Many workflows need no model: the app runs, and every call that
            # needs one raises LLMNotConfiguredError
            logger.warning(LLM_NOT_CONFIGURED_MESSAGE)

        if openai_api_key:
            try:
                self._providers["openai"] = OpenAIProvider(openai_api_key)
                logger.info("OpenAI provider initialized")
            except Exception as e:
                init_errors["openai"] = e
                logger.error(
                    f"Failed to initialize OpenAI provider: {type(e).__name__}: {e}",
                    exc_info=True,
                )

        if anthropic_api_key:
            try:
                self._providers["anthropic"] = AnthropicProvider(anthropic_api_key)
                self._chat_models["anthropic"] = AnthropicChatModel(anthropic_api_key)
                logger.info("Anthropic provider initialized")
            except Exception as e:
                init_errors["anthropic"] = e
                logger.error(
                    f"Failed to initialize Anthropic provider: {type(e).__name__}: {e}",
                    exc_info=True,
                )

        if openrouter_api_key:
            try:
                self._providers["openrouter"] = OpenRouterProvider(openrouter_api_key)
                self._chat_models["openrouter"] = OpenRouterChatModel(openrouter_api_key)
                logger.info("OpenRouter provider initialized")
            except Exception as e:
                init_errors["openrouter"] = e
                logger.error(
                    f"Failed to initialize OpenRouter provider: {type(e).__name__}: {e}",
                    exc_info=True,
                )

        if init_errors and not self._providers:
            error_details = "; ".join(
                f"{name}: {type(e).__name__}: {e}" for name, e in init_errors.items()
            )
            raise ValueError(f"No LLM providers could be initialized. Errors: {error_details}")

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
        Request a completion from an LLM provider.

        Routes to the appropriate provider based on the model identifier.

        Args:
            system_prompt: System context for the model
            user_prompt: The user's prompt
            model: Model identifier (e.g., 'gpt-4o', 'claude-opus-4-6')
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens in response
            response_format: Optional response format specification
            timeout: Request timeout in seconds (provider-specific behavior)
            seed: Optional random seed for reproducible generation
            effort: How much the model thinks ("low" to "max"); passed on only
                when given, and only the Anthropic provider sends it

        Returns:
            LLMResponse with the completion

        Raises:
            ValueError: If no configured provider supports the requested model
            LLMRequestRefusedError: If every supporting provider rejected its key,
                now or in an earlier call, or the provider has no such model
            LLMRateLimitError: If the provider's rate limit turned the request away
            LLMProviderError: If the provider failed to answer in another known
                way (a server error, a timeout, no connection)
            Exception: The provider's own error for any other failure
        """
        auth_error: Exception | None = None
        for name, provider in self._completion_providers(model):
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
                if not _is_auth_failure(e):
                    failure = _completion_error(name, model, e)
                    if failure is e:
                        raise
                    raise failure from e
                self._reject_provider(name, e)
                auth_error = e
        # Every supporting provider rejected its API key
        assert auth_error is not None
        raise _completion_error(name, model, auth_error) from auth_error

    def supports_model(self, model: str) -> bool:
        """Whether a chat-capable provider that hasn't rejected its key serves the model."""
        return any(
            name in self._chat_models
            and name not in self._rejected_providers
            and provider.is_model_available(model)
            for name, provider in self._providers.items()
        )

    def list_models(self) -> list[str]:
        """Known model ids of the chat providers that haven't rejected their key, deduplicated."""
        models: list[str] = []
        for name, chat_model in self._chat_models.items():
            if name not in self._rejected_providers:
                models.extend(m for m in chat_model.list_models() if m not in models)
        return models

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
        Stream one tool-calling chat turn from the first provider that supports the model.

        Implements the ChatModel port. Providers are tried in the same order as
        `complete`. A provider that rejects its API key, or can't be reached
        (connection error or timeout), falls through to the next one, but only
        before the first event is yielded: once output has streamed, a retry
        elsewhere would duplicate it, so later errors propagate. Only a rejected
        key stops the provider being used again.

        Raises:
            ValueError: If no chat-capable provider supports the model
            Exception: The provider's own error for other failures or failures
                after streaming started, or the last fall-through error if every
                supporting provider failed
        """
        if self._no_key_configured:
            raise LLMNotConfiguredError()
        last_error: Exception | None = None
        candidates = [
            (name, self._chat_models[name])
            for name, _ in self._providers_for(model)
            if name in self._chat_models
        ]
        if not candidates:
            raise ValueError(
                f"No chat-capable provider available for model: {model}"
                " (chat runs through Anthropic or OpenRouter)"
            )
        for name, chat_model in candidates:
            started = False
            try:
                async for event in chat_model.stream_chat(
                    system=system,
                    messages=messages,
                    tools=tools,
                    model=model,
                    max_tokens=max_tokens,
                ):
                    started = True
                    yield event
                return
            except Exception as e:
                if started:
                    raise
                if _is_auth_failure(e):
                    self._reject_provider(name, e)
                elif _is_connection_failure(e):
                    logger.warning(
                        f"LLM provider '{name}' could not be reached for chat"
                        f" ({type(e).__name__}: {e}); trying the next provider that"
                        " supports the model, if any."
                    )
                else:
                    raise
                last_error = e
        # Every supporting provider rejected its key or could not be reached
        assert last_error is not None
        raise last_error

    def _providers_for(self, model: str) -> list[tuple[str, LLMProvider]]:
        """
        List the usable providers that support a model, in registration order.

        Providers that have rejected their API key are excluded.

        Args:
            model: Model identifier to route

        Returns:
            Non-empty list of (provider name, provider) pairs

        Raises:
            ValueError: If no usable provider supports the model
        """
        candidates = [
            (name, provider)
            for name, provider in self._providers.items()
            if name not in self._rejected_providers and provider.is_model_available(model)
        ]
        if not candidates:
            message = f"No provider available for model: {model}"
            if self._rejected_providers:
                rejected = ", ".join(sorted(self._rejected_providers))
                message += f" (providers that rejected their API key: {rejected})"
            raise ValueError(message)
        return candidates

    def _completion_providers(self, model: str) -> list[tuple[str, LLMProvider]]:
        """
        The providers to try for a completion: those _providers_for lists.

        Raises:
            LLMRequestRefusedError: If no provider key is configured, or the model
                has no usable provider because every provider that supports it
                rejected its API key, which every later completion for the model
                will meet too
            ValueError: If no configured provider supports the model
        """
        if self._no_key_configured:
            raise LLMNotConfiguredError()
        try:
            return self._providers_for(model)
        except ValueError as error:
            if any(
                name in self._rejected_providers and provider.is_model_available(model)
                for name, provider in self._providers.items()
            ):
                raise LLMRequestRefusedError(str(error)) from error
            raise

    def _reject_provider(self, name: str, error: Exception) -> None:
        """Stop routing to a provider that rejected its API key, with a warning."""
        self._rejected_providers.add(name)
        logger.warning(
            f"LLM provider '{name}' rejected its API key"
            f" (HTTP {getattr(error, 'status_code', '?')}: {type(error).__name__});"
            " skipping it for the rest of this session and trying the next provider"
            " that supports the model, if any."
        )

    def forget(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        response_format: Literal["json", "text"] | None = None,
    ) -> None:
        """Drop the response any provider keeps for this request."""
        for provider in self._providers.values():
            provider.forget(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
            )

    def is_model_available(self, model: str) -> bool:
        """
        Check if a model is available from any provider.

        Args:
            model: Model identifier to check

        Returns:
            True if any configured provider supports the model, False otherwise
        """
        return any(p.is_model_available(model) for p in self._providers.values())

    def list_available_models(self) -> list[str]:
        """
        List all available models from configured providers.

        Returns the union of models from all configured providers.

        Returns:
            List of available model identifiers
        """
        models = []
        for provider in self._providers.values():
            models.extend(provider.list_available_models())
        return models

    def list_available_providers(self) -> list[str]:
        """
        List all configured LLM provider names.

        Returns:
            List of provider names (e.g., ['openai', 'anthropic'])
        """
        return list(self._providers.keys())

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
        """
        Request a completion from an LLM provider (async version).

        Routes to the appropriate provider based on the model identifier.

        Args:
            system_prompt: System context for the model
            user_prompt: The user's prompt
            model: Model identifier (e.g., 'gpt-4o', 'claude-opus-4-6')
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens in response
            response_format: Optional response format specification
            timeout: Request timeout in seconds (provider-specific behavior)
            seed: Optional random seed for reproducible generation

        Returns:
            LLMResponse with the completion

        Raises:
            ValueError: If no configured provider supports the requested model
            LLMRequestRefusedError: If every supporting provider rejected its key,
                now or in an earlier call, or the provider has no such model
            LLMRateLimitError: If the provider's rate limit turned the request away
            LLMProviderError: If the provider failed to answer in another known
                way (a server error, a timeout, no connection)
            Exception: The provider's own error for any other failure
        """
        auth_error: Exception | None = None
        for name, provider in self._completion_providers(model):
            try:
                # Use the provider's async method if it has one, otherwise run the
                # sync method in an executor
                if hasattr(provider, "complete_async"):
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
                return await run_sync_in_executor(
                    provider.complete,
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
                if not _is_auth_failure(e):
                    failure = _completion_error(name, model, e)
                    if failure is e:
                        raise
                    raise failure from e
                self._reject_provider(name, e)
                auth_error = e
        # Every supporting provider rejected its API key
        assert auth_error is not None
        raise _completion_error(name, model, auth_error) from auth_error
