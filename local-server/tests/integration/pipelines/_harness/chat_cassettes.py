"""Recording and replay of a tool-calling chat model (the ChatModel port).

A chat cassette is the ordered list of one test's model requests, each with the
model turn that answered it. Requests carry entity ids and timestamps that are
new on every run, so both are written as placeholders: an id becomes <id:N> by
the order it first appears in the test's requests and answers, a timestamp
<time>. On replay each request, normalised the same way, must equal the
recorded one, or the cassette is stale; the answer's placeholders are turned
back into this run's ids, so a recorded lookup by id finds this run's entity.

Requests are matched in order, so a test that records one should make them in
a fixed order (one advocate, or concurrency 1).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, AsyncIterator, Sequence

from adapters.persistence.sqlite.chat_repo import block_from_dict, block_to_dict
from domain.chat.entities import ChatMessage
from domain.chat.value_objects import (
    ModelEvent,
    ModelTurnEnded,
    StopReason,
    TextBlock,
    TextDelta,
    ToolSpec,
)

_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?(\+00:00|Z)?")
_TOKEN = re.compile(r"<id:(\d+)>")


class ChatCassetteStaleError(AssertionError):
    """A request differs from the recorded one: record the cassette again."""


class _Ids:
    """This run's ids and their placeholders, numbered by first appearance."""

    def __init__(self) -> None:
        self.tokens: dict[str, str] = {}
        self.ids: dict[str, str] = {}

    def normalise(self, text: str) -> str:
        def token(match: re.Match[str]) -> str:
            value = match.group(0)
            if value not in self.tokens:
                self.tokens[value] = f"<id:{len(self.tokens)}>"
                self.ids[self.tokens[value]] = value
            return self.tokens[value]

        return _TIME.sub("<time>", _UUID.sub(token, text))

    def restore(self, text: str) -> str:
        return _TOKEN.sub(lambda m: self.ids.get(m.group(0), m.group(0)), text)


def _request(
    ids: _Ids, system: str, messages: Sequence[ChatMessage], tools: Sequence[ToolSpec], model: str
) -> dict[str, Any]:
    payload = {
        "system": system,
        "model": model,
        "tools": [t.name for t in tools],
        "messages": [
            {"role": m.role.value, "blocks": [block_to_dict(b) for b in m.blocks]} for m in messages
        ],
    }
    return json.loads(ids.normalise(json.dumps(payload, ensure_ascii=False, default=str)))


def _turn(ids: _Ids, ended: ModelTurnEnded) -> dict[str, Any]:
    payload = {
        "stop_reason": ended.stop_reason.value,
        "tokens_in": ended.tokens_in,
        "tokens_out": ended.tokens_out,
        "blocks": [block_to_dict(b) for b in ended.blocks],
    }
    return json.loads(ids.normalise(json.dumps(payload, ensure_ascii=False, default=str)))


class RecordingChatModel:
    """Asks a real chat model and writes every request and answer to the cassette."""

    def __init__(self, model: Any, path: Path) -> None:
        self._model = model
        self._path = path
        self._ids = _Ids()
        self.interactions: list[dict[str, Any]] = []

    def supports_model(self, model: str) -> bool:
        return self._model.supports_model(model)

    def list_models(self) -> list[str]:
        return self._model.list_models()

    async def stream_chat(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        model: str,
        max_tokens: int = 16000,
    ) -> AsyncIterator[ModelEvent]:
        request = _request(self._ids, system, messages, tools, model)
        async for event in self._model.stream_chat(
            system=system, messages=messages, tools=tools, model=model, max_tokens=max_tokens
        ):
            if isinstance(event, ModelTurnEnded):
                self.interactions.append({"request": request, "turn": _turn(self._ids, event)})
            yield event

    def flush(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(self.interactions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


class CassetteChatModel:
    """Answers each request with the recorded turn, after checking it is the recorded request."""

    def __init__(self, path: Path) -> None:
        self._interactions = json.loads(path.read_text(encoding="utf-8"))
        self._next = 0
        self._ids = _Ids()

    @property
    def unused(self) -> int:
        return len(self._interactions) - self._next

    def supports_model(self, model: str) -> bool:
        return True

    def list_models(self) -> list[str]:
        return []

    def flush(self) -> None:
        pass

    async def stream_chat(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        model: str,
        max_tokens: int = 16000,
    ) -> AsyncIterator[ModelEvent]:
        request = _request(self._ids, system, messages, tools, model)
        if self._next >= len(self._interactions):
            raise ChatCassetteStaleError(
                "More chat requests than recorded; record again with --refresh-cassettes"
            )
        recorded = self._interactions[self._next]
        self._next += 1
        if request != recorded["request"]:
            raise ChatCassetteStaleError(
                f"Chat request {self._next} differs from the recorded one; record again with"
                " --refresh-cassettes"
            )
        turn = json.loads(self._ids.restore(json.dumps(recorded["turn"], ensure_ascii=False)))
        blocks = tuple(block_from_dict(b) for b in turn["blocks"])
        for block in blocks:
            if isinstance(block, TextBlock):
                yield TextDelta(block.text)
        yield ModelTurnEnded(
            stop_reason=StopReason(turn["stop_reason"]),
            tokens_in=turn["tokens_in"],
            tokens_out=turn["tokens_out"],
            blocks=blocks,
        )
