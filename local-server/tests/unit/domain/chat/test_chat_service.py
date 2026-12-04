"""
Unit tests for ChatService (the agent loop), using in-memory fakes for every port.
"""

import asyncio
import copy
import json
import logging
from contextlib import aclosing

import pytest

from domain.chat.entities import ChatMessage
from domain.chat.exceptions import ChatModelError, ConversationNotFoundError
from domain.chat.services import LIMIT_NOTE, NEW_CONVERSATION_TITLE, SYSTEM_PROMPT, ChatService
from domain.chat.value_objects import (
    LINK_KINDS,
    ChatFailed,
    ChatRole,
    ContextBlock,
    EntityRef,
    ModelTurnEnded,
    PageContext,
    ReasoningBlock,
    StopReason,
    TextBlock,
    TextDelta,
    ToolCallRequested,
    ToolFinished,
    ToolOutcome,
    ToolResultBlock,
    ToolSpec,
    ToolStarted,
    ToolUseBlock,
    TurnCompleted,
)

OPERATION = EntityRef(id="cls-1", kind="class", title="Operation")


# ============================================================================
# Fakes
# ============================================================================


class ScriptedModel:
    """Chat model that replays scripted turns and records each request."""

    def __init__(self, *turns, supported=("claude-sonnet-5-5",)):
        self._turns = list(turns)
        self._supported = supported
        self.requests: list[dict] = []

    def supports_model(self, model):
        return model in self._supported

    def list_models(self):
        return list(self._supported)

    async def stream_chat(self, *, system, messages, tools, model, max_tokens=16000):
        self.requests.append(
            {
                "system": system,
                "messages": copy.deepcopy(list(messages)),
                "tools": list(tools),
                "model": model,
            }
        )
        turn = self._turns.pop(0)
        for event in turn:
            if isinstance(event, Exception):
                raise event
            yield event


def answer(text, *, stop=StopReason.END_TURN, extra_blocks=()):
    return [
        TextDelta(text),
        ModelTurnEnded(
            stop_reason=stop, tokens_in=10, tokens_out=5, blocks=(*extra_blocks, TextBlock(text))
        ),
    ]


def tool_call(*uses, stop=StopReason.TOOL_USE):
    return [
        *(ToolCallRequested(u) for u in uses),
        ModelTurnEnded(stop_reason=stop, tokens_in=20, tokens_out=8, blocks=tuple(uses)),
    ]


class FakeTool:
    def __init__(self, name="search_entities", outcome=None, error=None):
        self.name = name
        self.calls: list[dict] = []
        self._outcome = outcome or ToolOutcome(
            content=json.dumps([{"id": OPERATION.id, "kind": "class", "title": "Operation"}]),
            summary="Found 1",
            entities=(OPERATION,),
        )
        self._error = error

    @property
    def spec(self):
        return ToolSpec(name=self.name, description="d", input_schema={"type": "object"})

    async def execute(self, args):
        self.calls.append(dict(args))
        if self._error:
            raise self._error
        return self._outcome


class InMemoryRepository:
    def __init__(self):
        self.conversations = {}
        self.messages = {}

    async def save_conversation(self, conversation):
        self.conversations[conversation.id] = copy.copy(conversation)

    async def get_conversation(self, conversation_id):
        c = self.conversations.get(conversation_id)
        return copy.copy(c) if c else None

    async def list_conversations(self, limit):
        ordered = sorted(self.conversations.values(), key=lambda c: c.updated_at, reverse=True)
        return ordered[:limit]

    async def delete_conversation(self, conversation_id):
        self.messages.pop(conversation_id, None)
        return self.conversations.pop(conversation_id, None) is not None

    async def add_message(self, message):
        self.messages.setdefault(message.conversation_id, []).append(message)

    async def list_messages(self, conversation_id):
        return list(self.messages.get(conversation_id, []))


class FakeSettings:
    def __init__(self, model="claude-sonnet-5-5", rounds=8):
        self._model = model
        self._rounds = rounds

    def model(self):
        return self._model

    def max_tool_rounds(self):
        return self._rounds


class FakeWorkspace:
    async def summarize(self):
        return "Workspace contents: 1 taxonomy."

    async def describe_page(self, page_context):
        if page_context.entity_id:
            return f"The user is viewing the {page_context.entity_kind} {page_context.entity_id}."
        return None


def make_service(model, tools=None, rounds=8):
    repository = InMemoryRepository()
    service = ChatService(
        model=model,
        tools=tools if tools is not None else [FakeTool()],
        repository=repository,
        settings=FakeSettings(rounds=rounds),
        workspace=FakeWorkspace(),
    )
    return service, repository


async def run(service, conversation_id, text="Is there an Operation class?", page=None):
    return [e async for e in service.send(conversation_id, text, page)]


def use(tool_id="tu-1", name="search_entities", **args):
    return ToolUseBlock(id=tool_id, name=name, input=args or {"query": "Operation"})


# ============================================================================
# Tests
# ============================================================================


class TestSimpleAnswer:
    async def test_streams_text_and_completes(self):
        model = ScriptedModel(answer("Hello."))
        service, repository = make_service(model)
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        assert events == [TextDelta("Hello."), TurnCompleted(StopReason.END_TURN, 10, 5)]
        user, assistant = repository.messages[conversation.id]
        assert user.role == ChatRole.USER and user.seq == 0
        assert user.blocks == (
            ContextBlock("Workspace contents: 1 taxonomy."),
            TextBlock("Is there an Operation class?"),
        )
        assert assistant.role == ChatRole.ASSISTANT and assistant.seq == 1
        assert assistant.blocks == (TextBlock("Hello."),)
        assert (assistant.tokens_in, assistant.tokens_out) == (10, 5)

    async def test_sets_title_from_first_message_only(self):
        model = ScriptedModel(answer("a"), answer("b"))
        service, repository = make_service(model)
        conversation = await service.create_conversation()
        assert conversation.title == NEW_CONVERSATION_TITLE

        await run(service, conversation.id, text="  What   classes are in the API layer?  ")
        await run(service, conversation.id, text="And the business layer?")

        stored = repository.conversations[conversation.id]
        assert stored.title == "What classes are in the API layer?"

    async def test_long_title_is_cut(self):
        service, repository = make_service(ScriptedModel(answer("a")))
        conversation = await service.create_conversation()

        await run(service, conversation.id, text="word " * 40)

        title = repository.conversations[conversation.id].title
        assert len(title) == 60 and title.endswith("…")

    async def test_system_prompt_requires_links_and_proposing(self):
        model = ScriptedModel(answer("a"))
        service, _ = make_service(model)
        conversation = await service.create_conversation()

        await run(service, conversation.id)

        assert model.requests[0]["system"] == SYSTEM_PROMPT
        assert "[Title](entity:<kind>/<id>)" in SYSTEM_PROMPT
        assert "read-only" not in SYSTEM_PROMPT
        assert "You propose; a person reviews." in SYSTEM_PROMPT
        assert "propose_changes" in SYSTEM_PROMPT
        assert "Never say a pending change has been made." in SYSTEM_PROMPT
        for kind in LINK_KINDS:
            assert kind in SYSTEM_PROMPT

    async def test_reasoning_blocks_are_stored_for_replay(self):
        thinking = ReasoningBlock(provider="anthropic", data={"type": "thinking", "signature": "s"})
        model = ScriptedModel(answer("a", extra_blocks=(thinking,)), answer("b"))
        service, _ = make_service(model)
        conversation = await service.create_conversation()

        await run(service, conversation.id)
        await run(service, conversation.id, text="more")

        replayed = model.requests[1]["messages"][1]
        assert replayed.blocks[0] == thinking


class TestContext:
    async def test_summary_only_on_first_message_and_page_context_each_time(self):
        model = ScriptedModel(answer("a"), answer("b"))
        service, repository = make_service(model)
        conversation = await service.create_conversation()
        page = PageContext(
            route="/app/schema/classes/cls-1", entity_kind="class", entity_id="cls-1"
        )

        await run(service, conversation.id, page=page)
        await run(service, conversation.id, text="And its individuals?", page=page)

        first, _, second, _ = repository.messages[conversation.id]
        assert first.blocks[0] == ContextBlock("Workspace contents: 1 taxonomy.")
        assert first.blocks[1] == ContextBlock("The user is viewing the class cls-1.")
        assert second.blocks == (
            ContextBlock("The user is viewing the class cls-1."),
            TextBlock("And its individuals?"),
        )
        assert second.page_context == page

    async def test_history_is_append_only_across_turns(self):
        """Each request starts with exactly the previous request's messages."""
        model = ScriptedModel(tool_call(use()), answer("a"), answer("b"))
        service, _ = make_service(model)
        conversation = await service.create_conversation()

        await run(service, conversation.id)
        await run(service, conversation.id, text="next")

        requests = model.requests
        for earlier, later in zip(requests, requests[1:]):
            assert later["messages"][: len(earlier["messages"])] == earlier["messages"]
            assert later["system"] == earlier["system"]
            assert later["tools"] == earlier["tools"]


class TestToolRounds:
    async def test_runs_tools_and_reports_entities(self):
        model = ScriptedModel(
            tool_call(use()),
            answer("Yes: [Operation](entity:class/cls-1)."),
        )
        tool = FakeTool()
        service, repository = make_service(model, tools=[tool])
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        assert events[0] == ToolStarted("tu-1", "search_entities", {"query": "Operation"})
        assert events[1] == ToolFinished("tu-1", "search_entities", "Found 1", (OPERATION,), False)
        assert events[-1] == TurnCompleted(StopReason.END_TURN, 30, 13)
        assert tool.calls == [{"query": "Operation"}]

        stored = repository.messages[conversation.id]
        assert [m.role for m in stored] == [
            ChatRole.USER,
            ChatRole.ASSISTANT,
            ChatRole.USER,
            ChatRole.ASSISTANT,
        ]
        result = stored[2].blocks[0]
        assert isinstance(result, ToolResultBlock)
        assert result.tool_use_id == "tu-1"
        assert result.entities == (OPERATION,)
        assert result.summary == "Found 1"
        # The second request carries the tool result
        assert model.requests[1]["messages"][-1].blocks == (result,)

    async def test_results_are_stored_before_tool_finished_is_yielded(self):
        model = ScriptedModel(tool_call(use("a"), use("b")), answer("done"))
        service, repository = make_service(model)
        conversation = await service.create_conversation()

        turn = service.send(conversation.id, "q")
        seen = []
        async with aclosing(turn):
            async for event in turn:
                seen.append(event)
                if isinstance(event, ToolFinished):
                    break  # the consumer fails on the first tool_end

        assert [type(e) for e in seen] == [ToolStarted, ToolStarted, ToolFinished]
        stored = repository.messages[conversation.id]
        assert [m.role for m in stored] == [ChatRole.USER, ChatRole.ASSISTANT, ChatRole.USER]
        assert [(r.tool_use_id, r.is_error) for r in stored[2].blocks] == [
            ("a", False),
            ("b", False),
        ]

    async def test_consumer_stopping_mid_round_leaves_no_unanswered_tool_call(self):
        model = ScriptedModel(tool_call(use("a"), use("b")), answer("done"))
        tool = FakeTool()
        service, repository = make_service(model, tools=[tool])
        conversation = await service.create_conversation()

        turn = service.send(conversation.id, "q")
        async with aclosing(turn):
            async for event in turn:
                if isinstance(event, ToolStarted) and event.tool_use_id == "b":
                    break  # the stream closes after "a" ran, before "b" runs

        assert tool.calls == [{"query": "Operation"}]
        stored = repository.messages[conversation.id]
        assert [m.role for m in stored] == [ChatRole.USER, ChatRole.ASSISTANT, ChatRole.USER]
        ran, unrun = stored[2].blocks
        assert (ran.tool_use_id, ran.is_error, ran.entities) == ("a", False, (OPERATION,))
        assert (unrun.tool_use_id, unrun.is_error, unrun.summary) == ("b", True, "Not run")

        # The next message continues from a valid history and runs nothing again
        follow_up = ScriptedModel(answer("ok"))
        service._model = follow_up
        await run(service, conversation.id, "and?")
        assert follow_up.requests[0]["messages"][2].blocks == (ran, unrun)
        assert tool.calls == [{"query": "Operation"}]

    async def test_cancelled_mid_tool_marks_the_running_tool_as_possibly_done(self):
        """A client disconnect cancels the turn while a tool's write may still commit."""
        started = asyncio.Event()

        class BlockingTool(FakeTool):
            async def execute(self, args):
                self.calls.append(dict(args))
                started.set()
                await asyncio.Event().wait()  # cancelled here

        model = ScriptedModel(tool_call(use("a"), use("b")), answer("done"))
        tool = BlockingTool()
        service, repository = make_service(model, tools=[tool])
        conversation = await service.create_conversation()

        async def consume():
            async with aclosing(service.send(conversation.id, "q")) as turn:
                async for _ in turn:
                    pass

        task = asyncio.create_task(consume())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        stored = repository.messages[conversation.id]
        assert [m.role for m in stored] == [ChatRole.USER, ChatRole.ASSISTANT, ChatRole.USER]
        running, unrun = stored[2].blocks
        assert (running.tool_use_id, running.is_error, running.summary) == (
            "a",
            True,
            "Interrupted",
        )
        assert "may have completed" in json.loads(running.content)["error"]
        assert (unrun.tool_use_id, unrun.summary) == ("b", "Not run")
        assert "Not run" in json.loads(unrun.content)["error"]

    async def test_a_stored_dangling_tool_call_is_answered_before_the_next_message(self):
        """If even the interrupted-round write was lost, the next send repairs it."""
        model = ScriptedModel(answer("ok"))
        service, repository = make_service(model)
        conversation = await service.create_conversation()
        dangling = ChatMessage(
            id="m1",
            conversation_id=conversation.id,
            seq=1,
            role=ChatRole.ASSISTANT,
            blocks=(use("a"), use("b")),
        )
        repository.messages[conversation.id] = [
            ChatMessage(
                id="m0",
                conversation_id=conversation.id,
                seq=0,
                role=ChatRole.USER,
                blocks=(TextBlock("q"),),
            ),
            dangling,
        ]

        events = await run(service, conversation.id, "and?")

        assert events[-1] == TurnCompleted(StopReason.END_TURN, 10, 5)
        stored = repository.messages[conversation.id]
        assert [(m.seq, m.role) for m in stored] == [
            (0, ChatRole.USER),
            (1, ChatRole.ASSISTANT),
            (2, ChatRole.USER),
            (3, ChatRole.USER),
            (4, ChatRole.ASSISTANT),
        ]
        repair = stored[2].blocks
        assert [(r.tool_use_id, r.is_error, r.summary) for r in repair] == [
            ("a", True, "Interrupted"),
            ("b", True, "Interrupted"),
        ]
        assert "may have run" in json.loads(repair[0].content)["error"]
        assert stored[3].blocks[-1] == TextBlock("and?")
        # The model sees every tool call answered
        assert model.requests[0]["messages"][2].blocks == repair

    async def test_a_cancelled_write_that_committed_is_not_replaced_by_a_duplicate_error(
        self, caplog
    ):
        """The results write commits, then its await is cancelled: finally's retry clashes."""

        class CommitThenCancel(InMemoryRepository):
            async def add_message(self, message):
                seqs = {m.seq for m in self.messages.get(message.conversation_id, [])}
                if message.seq in seqs:
                    raise ValueError(f"duplicate seq {message.seq}")
                await super().add_message(message)
                if any(isinstance(b, ToolResultBlock) for b in message.blocks):
                    raise asyncio.CancelledError

        model = ScriptedModel(tool_call(use("a")), answer("done"))
        service = ChatService(
            model=model,
            tools=[FakeTool()],
            repository=(repository := CommitThenCancel()),
            settings=FakeSettings(),
            workspace=FakeWorkspace(),
        )
        conversation = await service.create_conversation()

        with caplog.at_level(logging.WARNING), pytest.raises(asyncio.CancelledError):
            await run(service, conversation.id)

        stored = repository.messages[conversation.id]
        assert [m.seq for m in stored] == [0, 1, 2]
        assert stored[2].blocks[0].is_error is False  # the real result, written once
        assert "Could not store the interrupted tool round" in caplog.text

    async def test_parallel_tool_calls_answered_in_one_message(self):
        model = ScriptedModel(tool_call(use("a"), use("b")), answer("done"))
        service, repository = make_service(model)
        conversation = await service.create_conversation()

        await run(service, conversation.id)

        results = repository.messages[conversation.id][2].blocks
        assert [r.tool_use_id for r in results] == ["a", "b"]

    async def test_unknown_tool_and_tool_crash_become_error_results(self):
        model = ScriptedModel(
            tool_call(use("a", name="drop_table"), use("b", name="broken")), answer("sorry")
        )
        service, repository = make_service(
            model, tools=[FakeTool(), FakeTool(name="broken", error=RuntimeError("boom"))]
        )
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        finished = [e for e in events if isinstance(e, ToolFinished)]
        assert [f.is_error for f in finished] == [True, True]
        unknown, crashed = repository.messages[conversation.id][2].blocks
        assert "Unknown tool 'drop_table'" in unknown.content
        assert "RuntimeError: boom" in crashed.content
        assert isinstance(events[-1], TurnCompleted)

    async def test_tool_round_limit_adds_note_then_fails(self):
        model = ScriptedModel(tool_call(use("a")), tool_call(use("b")))
        tool = FakeTool()
        service, repository = make_service(model, tools=[tool], rounds=1)
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        assert len(tool.calls) == 1  # round 2's call is not run
        assert isinstance(events[-1], ChatFailed)
        assert "1 tool rounds" in events[-1].message
        stored = repository.messages[conversation.id]
        assert stored[2].blocks[-1] == ContextBlock(LIMIT_NOTE)
        unrun = stored[4].blocks[0]
        assert unrun.tool_use_id == "b" and unrun.is_error
        assert "limit" in unrun.content

    async def test_cut_off_tool_call_is_answered_but_not_run(self):
        model = ScriptedModel(tool_call(use("a"), stop=StopReason.MAX_TOKENS))
        tool = FakeTool()
        service, repository = make_service(model, tools=[tool])
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        assert tool.calls == []
        assert events[-1] == TurnCompleted(StopReason.MAX_TOKENS, 20, 8)
        unrun = repository.messages[conversation.id][2].blocks[0]
        assert unrun.tool_use_id == "a" and unrun.is_error


class TestFailures:
    async def test_missing_conversation_raises_before_events(self):
        service, _ = make_service(ScriptedModel())

        with pytest.raises(ConversationNotFoundError):
            await run(service, "nope")

    @pytest.mark.parametrize(
        "error, expected",
        [
            (ChatModelError("bad", status_code=401), "rejected its API key"),
            (ChatModelError("slow", status_code=429), "rate limiting"),
            (ValueError("No provider available for model: x"), "No provider available"),
            (RuntimeError("boom"), "RuntimeError"),
        ],
    )
    async def test_model_error_yields_chat_failed(self, error, expected):
        model = ScriptedModel([TextDelta("partial"), error])
        service, repository = make_service(model)
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        assert events[0] == TextDelta("partial")
        assert isinstance(events[-1], ChatFailed)
        assert expected in events[-1].message
        # The user message is kept; no partial assistant message is stored
        assert [m.role for m in repository.messages[conversation.id]] == [ChatRole.USER]

    async def test_stream_without_turn_end_fails(self):
        service, _ = make_service(ScriptedModel([TextDelta("x")]))
        conversation = await service.create_conversation()

        events = await run(service, conversation.id)

        assert isinstance(events[-1], ChatFailed)

    async def test_model_error_is_logged_with_exception_info(self, caplog):
        error = RuntimeError("connection reset")
        service, _ = make_service(ScriptedModel([error]))
        conversation = await service.create_conversation()

        with caplog.at_level(logging.ERROR, logger="domain.chat.tool_loop"):
            await run(service, conversation.id)

        [record] = [r for r in caplog.records if r.name == "domain.chat.tool_loop"]
        assert record.levelno == logging.ERROR
        assert conversation.id in record.getMessage()
        assert "RuntimeError: connection reset" in record.getMessage()
        assert record.exc_info is not None and record.exc_info[1] is error

    async def test_stream_without_turn_end_is_logged(self, caplog):
        service, _ = make_service(ScriptedModel([TextDelta("x")]))
        conversation = await service.create_conversation()

        with caplog.at_level(logging.ERROR, logger="domain.chat.tool_loop"):
            await run(service, conversation.id)

        assert any(
            "ended without finishing" in r.getMessage()
            for r in caplog.records
            if r.name == "domain.chat.tool_loop"
        )


class TestConversations:
    async def test_status_reports_model_availability(self):
        service, _ = make_service(ScriptedModel())
        status = service.status()
        assert (status.model, status.available, status.max_tool_rounds) == (
            "claude-sonnet-5-5",
            True,
            8,
        )
        assert status.available_models == ("claude-sonnet-5-5",)

        unsupported, _ = make_service(ScriptedModel(supported=()))
        assert unsupported.status().available is False

    async def test_list_latest_first_and_delete(self):
        model = ScriptedModel(answer("a"))
        service, repository = make_service(model)
        older = await service.create_conversation()
        newer = await service.create_conversation()
        await run(service, older.id)  # updating makes it the latest

        listed = await service.list_conversations()
        assert [c.id for c in listed] == [older.id, newer.id]

        await service.delete_conversation(older.id)
        assert older.id not in repository.conversations
        with pytest.raises(ConversationNotFoundError):
            await service.delete_conversation(older.id)
        with pytest.raises(ConversationNotFoundError):
            await service.list_messages(older.id)
