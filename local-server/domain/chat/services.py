"""
ChatService: the assistant's conversations. The assistant reads the workspace
and proposes changes to it; a person reviews every proposal.

One user turn is one run of the tool loop (tool_loop.ToolLoop) over the
conversation, up to `max_tool_rounds`. Every message is stored in the
conversation as it completes (ConversationTranscript).
"""

from __future__ import annotations

import logging
from contextlib import aclosing
from datetime import datetime, timezone
from typing import AsyncIterator, Optional, Sequence
from uuid import uuid4

from domain.chat.entities import ChatMessage, Conversation
from domain.chat.exceptions import ConversationNotFoundError
from domain.chat.ports import (
    ChatModel,
    ChatSettings,
    ChatTool,
    ConversationRepository,
    WorkspaceContext,
)
from domain.chat.tool_loop import ToolLoop, unrun
from domain.chat.value_objects import (
    ChatEvent,
    ChatRole,
    ChatStatus,
    ContentBlock,
    ContextBlock,
    PageContext,
    TextBlock,
    ToolUseBlock,
)

logger = logging.getLogger(__name__)

NEW_CONVERSATION_TITLE = "New chat"
_TITLE_LENGTH = 60

SYSTEM_PROMPT = """\
You are the Context Studio assistant. You answer questions about the user's \
knowledge graph workspace: taxonomies, concept schemes and classes (the schema), \
individuals (the data), and the typed relationships between them. You also \
propose changes to it.

Use the tools to look up workspace contents, even when you feel confident; do \
not answer from general knowledge about what the workspace holds.

You propose; a person reviews. You cannot create, change or delete anything \
directly. When the user asks for a change, look up everything it touches, read \
the taxonomy's vision (get_entity on the taxonomy) and judge the change against \
it, then send it as one proposal with propose_changes. The user reviews the \
proposal in Context Studio and accepts or rejects each operation; the \
taxonomy's approval policy may apply some at once. If the result says nothing \
was stored, fix the invalid operations and propose again with all of them. Then \
say what you proposed, which operations are pending and which were applied, and \
link the proposal. Never say a pending change has been made.

A taxonomy may seat a panel of advocates, each speaking for one of its \
constituents (list_advocates). ask_advocates asks them about a proposal and \
get_opinions reads their opinions. Opinions are advice to weigh when amending \
a proposal, not decisions: the user still decides each operation.

Links: every time you mention a workspace entity or a proposal, write it as a \
Markdown link [Title](entity:<kind>/<id>), with the kind and id exactly as a \
tool returned them. The kinds are taxonomy, scheme, class, individual, property \
and proposal (a change proposal; the link opens its review page). Only link ids \
that came from a tool result, or from a note about the page the user is \
viewing, in this conversation; never guess or construct an id. To mention an \
entity you have not looked up, look it up first. For example: the \
[Operation](entity:class/6f1c2a9e-...) class.

Keep answers short and concrete. Use a list when you name several entities.\
"""

LIMIT_NOTE = (
    "Tool-call limit for this message reached. Answer now with what you have found,"
    " without calling more tools, and say what you could not check."
)

_UNANSWERED = (
    "Interrupted: the turn ended before this tool call's result was stored; it may have"
    " run. Check before running it again (for propose_changes, use list_proposals)."
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ChatService:
    """Runs conversations with the tool-calling assistant."""

    def __init__(
        self,
        model: ChatModel,
        tools: Sequence[ChatTool],
        repository: ConversationRepository,
        settings: ChatSettings,
        workspace: WorkspaceContext,
        max_tokens: int = 16000,
    ) -> None:
        """
        Initialize the service.

        Args:
            model: Streaming tool-calling chat model
            tools: Tools offered to the model on every request (read the
                workspace, propose changes)
            repository: Conversation storage
            settings: Chat configuration, read on every turn
            workspace: Describes the workspace and the viewed page to the model
            max_tokens: Output token limit per model request
        """
        self._model = model
        self._tools = list(tools)
        self._repository = repository
        self._settings = settings
        self._workspace = workspace
        self._max_tokens = max_tokens

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------

    def status(self) -> ChatStatus:
        """Report the configured model and whether a provider can serve it."""
        model = self._settings.model()
        return ChatStatus(
            model=model,
            available=self._model.supports_model(model),
            max_tool_rounds=self._settings.max_tool_rounds(),
            available_models=tuple(self._model.list_models()),
        )

    async def create_conversation(self) -> Conversation:
        """Start an empty conversation."""
        conversation = Conversation(
            id=str(uuid4()), title=NEW_CONVERSATION_TITLE, model=self._settings.model()
        )
        await self._repository.save_conversation(conversation)
        return conversation

    async def get_conversation(self, conversation_id: str) -> Conversation:
        """
        Return a conversation.

        Raises:
            ConversationNotFoundError: If it does not exist
        """
        conversation = await self._repository.get_conversation(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return conversation

    async def list_conversations(self, limit: int = 20) -> list[Conversation]:
        """Return conversations, most recently updated first."""
        return await self._repository.list_conversations(limit)

    async def list_messages(self, conversation_id: str) -> list[ChatMessage]:
        """
        Return a conversation's messages in order.

        Raises:
            ConversationNotFoundError: If the conversation does not exist
        """
        await self.get_conversation(conversation_id)
        return await self._repository.list_messages(conversation_id)

    async def delete_conversation(self, conversation_id: str) -> None:
        """
        Delete a conversation and its messages.

        Raises:
            ConversationNotFoundError: If it does not exist
        """
        if not await self._repository.delete_conversation(conversation_id):
            raise ConversationNotFoundError(conversation_id)

    # ------------------------------------------------------------------
    # The agent loop
    # ------------------------------------------------------------------

    async def send(
        self,
        conversation_id: str,
        text: str,
        page_context: Optional[PageContext] = None,
    ) -> AsyncIterator[ChatEvent]:
        """
        Answer a user message, streaming events as the turn runs.

        Yields TextDelta, ToolStarted and ToolFinished while the turn runs, then
        exactly one TurnCompleted or ChatFailed. Failures are yielded, not
        raised, except a missing conversation, which is raised on the first
        iteration, before anything is yielded.

        Raises:
            ConversationNotFoundError: If the conversation does not exist
        """
        conversation = await self.get_conversation(conversation_id)
        history = await self._repository.list_messages(conversation_id)
        transcript = ConversationTranscript(self._repository, conversation, history)
        await _answer_dangling_tool_calls(transcript)
        model = self._settings.model()
        max_rounds = self._settings.max_tool_rounds()

        context = await self._context_blocks(first_message=not history, page=page_context)
        await transcript.append(
            ChatRole.USER, (*context, TextBlock(text)), page_context=page_context
        )
        if conversation.title == NEW_CONVERSATION_TITLE:
            conversation.title = _title_from(text)
        conversation.model = model
        await transcript.touch()

        turn = ToolLoop(self._model, self._tools).run(
            transcript,
            system=SYSTEM_PROMPT,
            model=model,
            max_rounds=max_rounds,
            max_tokens=self._max_tokens,
            limit_note=LIMIT_NOTE,
            exhausted_message=(
                f"The assistant used all {max_rounds} tool rounds for this message"
                " without finishing its answer. Try a narrower question."
            ),
            label=f"conversation {conversation.id}",
        )
        # Closed with this generator, so a turn stopped mid-round answers its tool calls
        async with aclosing(turn):
            async for event in turn:
                yield event

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    async def _context_blocks(
        self, first_message: bool, page: Optional[PageContext]
    ) -> tuple[ContextBlock, ...]:
        blocks: list[ContextBlock] = []
        if first_message:
            blocks.append(ContextBlock(await self._workspace.summarize()))
        if page is not None:
            description = await self._workspace.describe_page(page)
            if description:
                blocks.append(ContextBlock(description))
        return tuple(blocks)


class ConversationTranscript:
    """A conversation's messages: each is stored as it is appended."""

    def __init__(
        self,
        repository: ConversationRepository,
        conversation: Conversation,
        history: list[ChatMessage],
    ) -> None:
        self._repository = repository
        self.conversation = conversation
        self._history = history

    @property
    def messages(self) -> Sequence[ChatMessage]:
        return self._history

    async def append(
        self,
        role: ChatRole,
        blocks: tuple[ContentBlock, ...],
        *,
        tokens_in: int = 0,
        tokens_out: int = 0,
        page_context: Optional[PageContext] = None,
    ) -> None:
        """Store a message; an assistant message also marks the conversation updated."""
        message = ChatMessage(
            id=str(uuid4()),
            conversation_id=self.conversation.id,
            seq=len(self._history),
            role=role,
            blocks=blocks,
            page_context=page_context,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
        )
        await self._repository.add_message(message)
        self._history.append(message)
        if role is ChatRole.ASSISTANT:
            await self.touch()

    async def touch(self) -> None:
        """Save the conversation, marked updated now."""
        self.conversation.updated_at = _now()
        await self._repository.save_conversation(self.conversation)


async def _answer_dangling_tool_calls(transcript: ConversationTranscript) -> None:
    """
    Answer tool calls a previous turn left unanswered (its process was killed,
    or its interrupted-round write was lost), so the history sent to the model
    stays valid.
    """
    history = transcript.messages
    if not history or history[-1].role is not ChatRole.ASSISTANT:
        return
    dangling = [b for b in history[-1].blocks if isinstance(b, ToolUseBlock)]
    if not dangling:
        return
    logger.warning(
        "Conversation %s ended on %d unanswered tool calls; answering them as interrupted",
        transcript.conversation.id,
        len(dangling),
    )
    await transcript.append(ChatRole.USER, unrun(dangling, _UNANSWERED, "Interrupted"))


def _title_from(text: str) -> str:
    title = " ".join(text.split())
    if not title:
        return NEW_CONVERSATION_TITLE
    if len(title) <= _TITLE_LENGTH:
        return title
    return title[: _TITLE_LENGTH - 1].rstrip() + "…"
