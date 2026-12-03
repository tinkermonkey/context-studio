"""
The tool loop: a model answers with tools it may call, round by round.

One turn runs model -> tools -> model until the model answers without calling
tools or the turn uses up its rounds. The loop stores nothing itself: every
message goes to a Transcript as it completes, so the chat assistant keeps its
conversations (ConversationTranscript in services.py) and a caller that needs
no history, such as an advocate looking up its taxonomy, keeps the messages in
memory (InMemoryTranscript). The system prompt and tool list never change
within a turn, so the history sent to the model is append-only: earlier
requests are never edited, which models that replay reasoning blocks require.
"""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator, Optional, Protocol, Sequence
from uuid import uuid4

from domain.chat.entities import ChatMessage
from domain.chat.ports import ChatModel, ChatTool
from domain.chat.value_objects import (
    ChatEvent,
    ChatFailed,
    ChatRole,
    ContentBlock,
    ContextBlock,
    ModelTurnEnded,
    StopReason,
    TextBlock,
    TextDelta,
    ToolFinished,
    ToolOutcome,
    ToolResultBlock,
    ToolStarted,
    ToolUseBlock,
    TurnCompleted,
)

logger = logging.getLogger(__name__)

NOT_RUN_LIMIT = "Not run: the tool-call limit for this turn was reached."
NOT_RUN_CUT_OFF = "Not run: the response was cut off before the tool call finished."
NOT_RUN_INTERRUPTED = "Not run: the turn was interrupted before this tool call ran."
INTERRUPTED_RUNNING = (
    "Interrupted while running: it may have completed. Check before running it again"
    " (for propose_changes, look for the proposal with list_proposals)."
)


class Transcript(Protocol):
    """Where a turn's messages go as they complete, and the history sent to the model."""

    @property
    def messages(self) -> Sequence[ChatMessage]:
        """The messages so far, in order."""
        ...

    async def append(
        self,
        role: ChatRole,
        blocks: tuple[ContentBlock, ...],
        *,
        tokens_in: int = 0,
        tokens_out: int = 0,
    ) -> None:
        """Add a message at the end."""
        ...


class InMemoryTranscript:
    """A transcript kept in memory only, for a turn whose history nobody keeps."""

    def __init__(self) -> None:
        self._id = str(uuid4())
        self._messages: list[ChatMessage] = []

    @property
    def messages(self) -> Sequence[ChatMessage]:
        return self._messages

    async def append(
        self,
        role: ChatRole,
        blocks: tuple[ContentBlock, ...],
        *,
        tokens_in: int = 0,
        tokens_out: int = 0,
    ) -> None:
        self._messages.append(
            ChatMessage(
                id=str(uuid4()),
                conversation_id=self._id,
                seq=len(self._messages),
                role=role,
                blocks=blocks,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
            )
        )

    def answer_text(self) -> str:
        """The text of the last assistant message ('' when there is none)."""
        for message in reversed(self._messages):
            if message.role is ChatRole.ASSISTANT:
                return "".join(b.text for b in message.blocks if isinstance(b, TextBlock))
        return ""


class ToolLoop:
    """Runs one turn of a tool-calling model over a fixed set of tools."""

    def __init__(self, model: ChatModel, tools: Sequence[ChatTool]) -> None:
        """
        Args:
            model: Streaming tool-calling chat model
            tools: Tools offered to the model on every request of the turn
        """
        self._model = model
        self._tools = {tool.spec.name: tool for tool in tools}
        self._tool_specs = [tool.spec for tool in tools]

    async def run(
        self,
        transcript: Transcript,
        *,
        system: str,
        model: str,
        max_rounds: int,
        max_tokens: int = 16000,
        limit_note: str,
        exhausted_message: str,
        label: str,
    ) -> AsyncGenerator[ChatEvent, None]:
        """
        Answer the transcript's last message, streaming events as the turn runs.

        Yields TextDelta, ToolStarted and ToolFinished while the turn runs, then
        exactly one TurnCompleted or ChatFailed. Failures are yielded, not
        raised. Every tool call the model makes is answered in the transcript,
        even one that doesn't run, so the history stays valid.

        Args:
            transcript: The history; the turn's messages are appended to it
            system: The system prompt
            model: The model to ask
            max_rounds: Model-to-tools round trips allowed; a model still
                calling tools after them fails the turn
            max_tokens: Output token limit per model request
            limit_note: Told to the model with the last round's results
            exhausted_message: The ChatFailed message when the rounds run out
            label: Names the turn in log lines (e.g. "conversation <id>")
        """
        tokens_in = tokens_out = 0
        for round_index in range(max_rounds + 1):
            ended: Optional[ModelTurnEnded] = None
            try:
                async for event in self._model.stream_chat(
                    system=system,
                    messages=transcript.messages,
                    tools=self._tool_specs,
                    model=model,
                    max_tokens=max_tokens,
                ):
                    if isinstance(event, TextDelta):
                        yield event
                    elif isinstance(event, ModelTurnEnded):
                        ended = event
            except Exception as e:  # noqa: BLE001 - any model failure ends the turn
                logger.error(
                    "Tool loop failed in %s (model %s, round %d): %s: %s",
                    label,
                    model,
                    round_index,
                    type(e).__name__,
                    e,
                    exc_info=True,
                )
                yield ChatFailed(message=failure_message(e))
                return
            if ended is None:
                logger.error(
                    "Tool loop failed in %s (model %s, round %d):"
                    " the model stream ended without finishing the turn",
                    label,
                    model,
                    round_index,
                )
                yield ChatFailed(message="The model stream ended before the answer finished.")
                return

            tokens_in += ended.tokens_in
            tokens_out += ended.tokens_out
            await transcript.append(
                ChatRole.ASSISTANT,
                ended.blocks,
                tokens_in=ended.tokens_in,
                tokens_out=ended.tokens_out,
            )

            tool_uses = [b for b in ended.blocks if isinstance(b, ToolUseBlock)]
            if not tool_uses:
                yield TurnCompleted(ended.stop_reason, tokens_in, tokens_out)
                return

            if ended.stop_reason != StopReason.TOOL_USE:
                # Cut off (max_tokens, refusal) mid tool call: the input may be partial.
                await transcript.append(ChatRole.USER, unrun(tool_uses, NOT_RUN_CUT_OFF))
                yield TurnCompleted(ended.stop_reason, tokens_in, tokens_out)
                return
            if round_index == max_rounds:
                await transcript.append(ChatRole.USER, unrun(tool_uses, NOT_RUN_LIMIT))
                logger.warning(
                    "%s used all %d tool rounds without an answer (%d+%d tokens)",
                    label,
                    max_rounds,
                    tokens_in,
                    tokens_out,
                )
                yield ChatFailed(message=exhausted_message)
                return

            # The results are stored before any ToolFinished is yielded, and the
            # finally block answers whatever is left if the turn stops (a failed
            # event, a closed stream, a client disconnect cancelling it) while
            # tools run: tools that finished keep their results, the one that
            # was running is marked as possibly done (its write may still
            # commit in the thread pool), and the rest as not run.
            results: list[ToolResultBlock] = []
            running: Optional[ToolUseBlock] = None
            stored = False
            try:
                for tool_use in tool_uses:
                    yield ToolStarted(tool_use.id, tool_use.name, tool_use.input)
                    running = tool_use
                    outcome = await self._run_tool(tool_use)
                    running = None
                    results.append(
                        ToolResultBlock(
                            tool_use_id=tool_use.id,
                            content=outcome.content,
                            is_error=outcome.is_error,
                            summary=outcome.summary,
                            entities=outcome.entities,
                        )
                    )
                note = (ContextBlock(limit_note),) if round_index == max_rounds - 1 else ()
                await transcript.append(ChatRole.USER, (*results, *note))
                stored = True
            finally:
                if not stored:
                    await _store_interrupted_round(transcript, tool_uses, results, running, label)
            names = {t.id: t.name for t in tool_uses}
            for result in results:
                yield ToolFinished(
                    result.tool_use_id,
                    names[result.tool_use_id],
                    result.summary,
                    result.entities,
                    result.is_error,
                )

    async def _run_tool(self, tool_use: ToolUseBlock) -> ToolOutcome:
        tool = self._tools.get(tool_use.name)
        if tool is None:
            logger.warning("Model called unknown tool %r", tool_use.name)
            known = ", ".join(sorted(self._tools))
            return ToolOutcome(
                content=json.dumps({"error": f"Unknown tool {tool_use.name!r}. Tools: {known}"}),
                summary=f"Unknown tool {tool_use.name}",
                is_error=True,
            )
        try:
            return await tool.execute(tool_use.input)
        except Exception as e:  # noqa: BLE001 - a tool bug must not end the turn
            logger.exception("Tool %s failed", tool_use.name)
            return ToolOutcome(
                content=json.dumps({"error": f"{type(e).__name__}: {e}"}),
                summary=f"{tool_use.name} failed",
                is_error=True,
            )


async def _store_interrupted_round(
    transcript: Transcript,
    tool_uses: list[ToolUseBlock],
    results: list[ToolResultBlock],
    running: Optional[ToolUseBlock],
    label: str,
) -> None:
    """
    Answer every tool call of a round the turn stopped in: finished ones with
    their results, the running one as possibly done, the rest as not run.
    Called from a finally block, so a failed write is logged rather than
    raised over the exception that stopped the turn.
    """
    answered = {r.tool_use_id for r in results}
    if running is not None:
        answered.add(running.id)
    blocks = (
        *results,
        *unrun([running] if running else [], INTERRUPTED_RUNNING, "Interrupted"),
        *unrun([t for t in tool_uses if t.id not in answered], NOT_RUN_INTERRUPTED),
    )
    try:
        await transcript.append(ChatRole.USER, blocks)
    except Exception:  # noqa: BLE001 - e.g. the try path's write did commit (same seq)
        logger.warning("Could not store the interrupted tool round of %s", label, exc_info=True)


def unrun(
    tool_uses: list[ToolUseBlock], reason: str, summary: str = "Not run"
) -> tuple[ToolResultBlock, ...]:
    """Answers for tool calls that did not run, saying why."""
    return tuple(
        ToolResultBlock(
            tool_use_id=t.id,
            content=json.dumps({"error": reason}),
            is_error=True,
            summary=summary,
        )
        for t in tool_uses
    )


def failure_message(error: Exception) -> str:
    """What a failed model request is reported as."""
    status = getattr(error, "status_code", None)
    if status in (401, 403):
        return "The chat model provider rejected its API key. Check the API keys in Settings."
    if status == 429:
        return "The chat model provider is rate limiting requests. Try again shortly."
    if isinstance(error, ValueError):
        return str(error)
    return f"The chat model request failed ({type(error).__name__})."
