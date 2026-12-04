"""
Read tools over litmus tests (#1993), shared by the in-app chat and the MCP
server: list_litmus_tests and get_litmus_test. They return what REST's
GET /api/litmus-tests and GET /api/litmus-tests/{id} return
(`adapters.serialization.litmus_views`). Tests change through propose_changes
(kinds litmus_test, litmus_attachment and litmus_example).
"""

from __future__ import annotations

from typing import Any

from adapters.chat.tools import ToolBase, _outcome, error_outcome, optional_str, required_str
from adapters.serialization.litmus_views import litmus_test_view
from domain.chat.value_objects import ToolOutcome
from domain.litmus.services import LitmusService


class _LitmusTool(ToolBase):
    def __init__(self, litmus: LitmusService) -> None:
        self._litmus = litmus


class ListLitmusTestsTool(_LitmusTool):
    """A taxonomy's litmus tests, or those on one entity."""

    name = "list_litmus_tests"
    description = (
        "List litmus tests: yes/no questions that separate near-neighbours (sibling classes,"
        " look-alike individuals), each attached with a polarity (toward: a yes pulls toward"
        " the node; away: a yes pushes away) to classes, predicates, individuals or"
        " relationships of its taxonomy. Pass taxonomy_id for a taxonomy's library, or"
        " entity_id for the tests on one node. Each comes with its state (draft, kept,"
        " retired), measured agreement, attachments and example count; get_litmus_test"
        " shows its examples. propose_changes (kinds litmus_test, litmus_attachment,"
        " litmus_example) changes them."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "Only this taxonomy's tests"},
            "entity_id": {"type": "string", "description": "Only the tests attached to it"},
        },
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = optional_str(args, "taxonomy_id")
        entity_id = optional_str(args, "entity_id")
        items = [
            litmus_test_view(self._litmus, t, with_examples=False)
            for t in self._litmus.list_tests(taxonomy_id, entity_id)
        ]
        return _outcome(
            {"items": items, "total": len(items)}, "items", f"{len(items)} litmus tests", []
        )


class GetLitmusTestTool(_LitmusTool):
    """One litmus test with its attachments and examples."""

    name = "get_litmus_test"
    description = (
        "Show a litmus test: its question, state, measured agreement, the nodes it is attached"
        " to (each with its kind, title and polarity; found is false for one that no longer"
        " exists) and its examples (a snippet, the expected answer, a one-line reason and"
        " where it came from: gold, reviewer or draft)."
    )
    input_schema = {
        "type": "object",
        "properties": {"test_id": {"type": "string", "description": "The litmus test"}},
        "required": ["test_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        test_id = required_str(args, "test_id")
        test = self._litmus.get_test(test_id)
        if test is None:
            return error_outcome(
                f"No litmus test found with id {test_id!r}.", "Litmus test not found"
            )
        view = litmus_test_view(self._litmus, test)
        return _outcome(view, "examples", f"{test.identifier}: {test.question}", [])


def build_litmus_tools(litmus: LitmusService) -> list[ToolBase]:
    """The litmus read tools, offered after the ontology read tools."""
    return [ListLitmusTestsTool(litmus), GetLitmusTestTool(litmus)]
