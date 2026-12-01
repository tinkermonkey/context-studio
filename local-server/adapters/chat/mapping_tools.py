"""
Read tools over mappings between taxonomies (#1754), shared by the in-app chat
and the MCP server: list_mappings and get_mapping. They return what REST's
GET /api/mappings and GET /api/mappings/{id} return
(`adapters.serialization.mapping_views`). Mappings change through
propose_changes (kinds mapping and mapping_rule).
"""

from __future__ import annotations

from typing import Any

from adapters.chat.tools import (
    ToolArgumentError,
    ToolBase,
    _outcome,
    error_outcome,
    int_arg,
    optional_str,
    required_str,
)
from adapters.serialization.mapping_views import mapping_summary, mapping_view
from adapters.web.schemas.mappings import MappingCheckResponse
from domain.chat.value_objects import ToolOutcome
from domain.mapping.services import MappingService
from domain.mapping.value_objects import RuleKind

_KINDS = [kind.value for kind in RuleKind]


class _MappingTool(ToolBase):
    def __init__(self, mappings: MappingService) -> None:
        self._mappings = mappings


class ListMappingsTool(_MappingTool):
    """The mappings between taxonomies."""

    name = "list_mappings"
    description = (
        "List the mappings between taxonomies: each reads models of its source taxonomy"
        " as its target taxonomy (e.g. a DR model as C4 diagrams), with its rule count."
        " Pass taxonomy_id for those from or to one taxonomy. get_mapping shows one"
        " with its rules; propose_changes (kinds mapping and mapping_rule) changes them."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "Only mappings from or to it"}
        },
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = optional_str(args, "taxonomy_id")
        items = [
            mapping_summary(self._mappings, m) for m in self._mappings.list_mappings(taxonomy_id)
        ]
        return _outcome(
            {"items": items, "total": len(items)}, "items", f"{len(items)} mappings", []
        )


class GetMappingTool(_MappingTool):
    """One mapping with its settings and rules."""

    name = "get_mapping"
    description = (
        "Show a mapping: its source and target taxonomies, settings and rules in the order"
        " they apply (by kind, then position: element rules first match wins). Each rule"
        " lists the entities its params name with side, id, identifier and title; found is"
        " false for one that no longer exists. Pass kind for one kind's rules, and offset"
        " to page through a long list."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "mapping_id": {"type": "string", "description": "The mapping"},
            "kind": {"type": "string", "enum": _KINDS, "description": "Only these rules"},
            "offset": {"type": "integer", "minimum": 0, "description": "Rules to skip"},
        },
        "required": ["mapping_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        mapping_id = required_str(args, "mapping_id")
        kind = optional_str(args, "kind")
        if kind is not None and kind not in _KINDS:
            raise ToolArgumentError(f"'kind' must be one of {', '.join(_KINDS)}")
        offset = int_arg(args, "offset", 0, 0, 1_000_000)
        mapping = self._mappings.get_mapping(mapping_id)
        if mapping is None:
            return error_outcome(f"No mapping found with id {mapping_id!r}.", "Mapping not found")
        view = mapping_view(self._mappings, mapping, kind)
        rules = view["rules"]
        view = {**view, "rules": rules[offset:], "rules_total": len(rules), "offset": offset}
        return _outcome(view, "rules", f"{mapping.title}: {len(rules)} rules", [])


class CheckMappingTool(_MappingTool):
    """What is wrong with a mapping that proposals didn't catch."""

    name = "check_mapping"
    description = (
        "Check a mapping for what proposals didn't catch (a first import, a direct write):"
        " broken_reference (a rule names an entity that is gone, of another kind or in the"
        " wrong taxonomy), guard_value_not_allowed (a guard's attribute no longer allows a"
        " value it tests) and unreachable_rule (an earlier unguarded element rule for the"
        " same class matches first, so this one never applies). Each problem names its"
        " rule. Fix them with propose_changes (kind mapping_rule, on the mapping's source"
        " taxonomy). Whether a rule ever fires on real models is not checked here."
    )
    input_schema = {
        "type": "object",
        "properties": {"mapping_id": {"type": "string", "description": "The mapping"}},
        "required": ["mapping_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        mapping_id = required_str(args, "mapping_id")
        mapping = self._mappings.get_mapping(mapping_id)
        if mapping is None:
            return error_outcome(f"No mapping found with id {mapping_id!r}.", "Mapping not found")
        report = MappingCheckResponse.from_domain(self._mappings.check_mapping(mapping_id))
        summary = (
            f"{mapping.title}: {len(report.problems)} problem(s) in {report.rules_checked} rules"
            if report.problems
            else f"{mapping.title}: no problems in {report.rules_checked} rules"
        )
        return _outcome(report.model_dump(mode="json"), "problems", summary, [])


def build_mapping_tools(mappings: MappingService) -> list[ToolBase]:
    """The mapping read tools, offered after the ontology read tools."""
    return [ListMappingsTool(mappings), GetMappingTool(mappings), CheckMappingTool(mappings)]
