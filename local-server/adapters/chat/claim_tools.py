"""
Claim tools for MCP clients (#1518): submit the claims a client split from its
notes, and list a taxonomy's claims with their triage and verdicts. Claims
change nothing in the taxonomy; changes still arrive as proposals.
"""

from __future__ import annotations

from typing import Any, Sequence

from pydantic import ValidationError

from adapters.chat.tools import (
    ToolArgumentError,
    ToolBase,
    dumps,
    error_outcome,
    int_arg,
    optional_str,
    required_str,
)
from adapters.web.schemas.claims import ClaimInput, ClaimResponse, ClaimVerdictRequest
from domain.chat.value_objects import ToolOutcome
from domain.ontology.exceptions import EntityNotFoundError
from domain.versioning.claims import (
    ClaimFilter,
    ClaimService,
    ClaimStateFilter,
    NoteSource,
    Validity,
)

_CLAIM_SCHEMA = {
    "type": "object",
    "properties": {
        "key": {"type": "string", "description": '"<note_ref>#<n>", unique in the taxonomy'},
        "text": {"type": "string", "description": "The claim, in a sentence or two"},
        "note_ref": {"type": "string", "description": "The note it came from"},
        "note_source": {"type": "string", "enum": [s.value for s in NoteSource]},
        "note_agent": {
            "type": "string",
            "description": (
                "Who you are (your client's name, e.g. Claude Code); required when"
                " note_source is agent, and only then"
            ),
        },
        "note_text": {"type": "string", "description": "The note's full text"},
        "subject_id": {"type": "string", "description": "The entity the note was about"},
        "category_hint": {"type": "string"},
        "affected_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Entity ids the claim names; unknown ids move to unresolved_refs",
        },
        "unresolved_refs": {"type": "array", "items": {"type": "string"}},
        "proposed_change": {"type": "string"},
    },
    "required": ["key", "text", "note_ref", "note_source"],
}


def _claim_payload(claim: Any) -> dict[str, Any]:
    return ClaimResponse.from_domain(claim).model_dump(mode="json", exclude_none=True)


class SubmitClaimsTool(ToolBase):
    """Add or replace a taxonomy's claims by key."""

    name = "submit_claims"
    description = (
        "Submit atomic claims split from maintainer or reviewer notes on a taxonomy, so"
        " they can be triaged and judged. Your own observations are claims too, with"
        " note_source agent and note_agent your name: they stay apart from people's. A claim whose key the taxonomy already has is"
        " replaced (its triage and verdict survive only if its text is unchanged; if it"
        " changed, a claim that was triaged or judged is kept as superseded and the new"
        " text is a new claim)."
        " affected_ids that match no entity move to unresolved_refs. Claims change"
        " nothing in the taxonomy: propose changes with propose_changes."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "The taxonomy the claims are about"},
            "claims": {"type": "array", "items": _CLAIM_SCHEMA, "minItems": 1, "maxItems": 1000},
        },
        "required": ["taxonomy_id", "claims"],
    }

    def __init__(self, service: ClaimService) -> None:
        self._service = service

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = required_str(args, "taxonomy_id")
        raw = args.get("claims")
        if not isinstance(raw, list) or not raw:
            raise ToolArgumentError("'claims' must be a non-empty array")
        try:
            claims = [ClaimInput.model_validate(c).to_domain(taxonomy_id) for c in raw]
            stored = self._service.submit(taxonomy_id, claims)
        except ValidationError as exc:
            raise ToolArgumentError(str(exc)) from None
        except EntityNotFoundError as exc:
            return error_outcome(str(exc), "Not found")
        except ValueError as exc:
            raise ToolArgumentError(str(exc)) from None
        unresolved = sum(1 for c in stored if c.unresolved_refs)
        return ToolOutcome(
            content=dumps(
                {
                    "claims": [
                        {
                            "id": c.id,
                            "key": c.key,
                            "affected_ids": c.affected_ids,
                            "unresolved_refs": c.unresolved_refs,
                        }
                        for c in stored
                    ]
                }
            ),
            summary=f"Stored {len(stored)} claims ({unresolved} with unresolved references)",
        )


class ListClaimsTool(ToolBase):
    """A taxonomy's claims, with their triage and verdicts."""

    name = "list_claims"
    description = (
        "List a taxonomy's claims, oldest first, with each one's triage (a decision"
        " model's validity, category, severity and fix scope) and verdict (a person's"
        " judgment, with verdict_history of the earlier ones) when it has them, and its"
        " state: open (untriaged), triaged, judged (a person's verdict: a real defect),"
        " resolved (an applied proposal operation named it in resolves_claim_ids;"
        " resolved_by_proposal_id says which), not_a_defect (a person judged it something"
        " other than a real defect) or superseded (a re-split of its note no longer produced"
        " it). By default only the claims still needing attention are listed (open, triaged"
        " and judged); pass state for one state, or all. Filter by subject_id, note_ref,"
        " proposal_id (claims split from a proposal's notes, decision reasons and advocates'"
        " opinions), note_source (maintainer, reviewer or agent), triaged, has_verdict or"
        " validity. A claim split from an advocate's opinion carries note_advocate_id and"
        " note_advocate_version."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string"},
            "subject_id": {"type": "string"},
            "note_ref": {"type": "string"},
            "proposal_id": {"type": "string"},
            "note_source": {"type": "string", "enum": [s.value for s in NoteSource]},
            "triaged": {"type": "boolean"},
            "has_verdict": {"type": "boolean"},
            "validity": {"type": "string", "enum": [v.value for v in Validity]},
            "state": {
                "type": "string",
                "enum": [s.value for s in ClaimStateFilter],
                "default": ClaimStateFilter.NEEDS_ATTENTION.value,
            },
            "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 50},
            "offset": {"type": "integer", "minimum": 0, "default": 0},
        },
        "required": ["taxonomy_id"],
    }

    def __init__(self, service: ClaimService) -> None:
        self._service = service

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        validity = optional_str(args, "validity")
        note_source = optional_str(args, "note_source")
        state = optional_str(args, "state") or ClaimStateFilter.NEEDS_ATTENTION.value
        for name in ("triaged", "has_verdict"):
            if args.get(name) is not None and not isinstance(args[name], bool):
                raise ToolArgumentError(f"'{name}' must be true or false")
        try:
            filters = ClaimFilter(
                taxonomy_id=required_str(args, "taxonomy_id"),
                subject_id=optional_str(args, "subject_id"),
                note_ref=optional_str(args, "note_ref"),
                proposal_id=optional_str(args, "proposal_id"),
                note_sources=(NoteSource(note_source),) if note_source else None,
                triaged=args.get("triaged"),
                has_verdict=args.get("has_verdict"),
                validity=Validity(validity) if validity else None,
                states=ClaimStateFilter(state).states(),
            )
        except ValueError as exc:
            raise ToolArgumentError(str(exc)) from None
        limit = int_arg(args, "limit", 50, 1, 500)
        offset = int_arg(args, "offset", 0, 0, 1_000_000)
        try:
            claims = self._service.list_claims(filters, limit, offset)
            total = self._service.count_claims(filters)
        except EntityNotFoundError as exc:
            return error_outcome(str(exc), "Taxonomy not found")
        return ToolOutcome(
            content=dumps({"claims": [_claim_payload(c) for c in claims], "total": total}),
            summary=f"{len(claims)} of {total} claims",
        )


class JudgeClaimTool(ToolBase):
    """Record or clear the verdict a person gave on a claim."""

    name = "judge_claim"
    description = (
        "Record a person's verdict on a claim, or clear it. A verdict is a judgment a"
        " person gave, never your own: adjudicated_by is that person's name and is"
        " required (the tool refuses without it); never put your own name or a"
        " model's there. Use it when the person says whether a claim is a real"
        " defect, works as designed (validity works_as_designed), a judgment call or"
        " out of scope. Look the claim up with list_claims first, so the verdict lands"
        " on the existing claim. A verdict replaces any earlier one, which stays in the"
        " claim's verdict_history; set clear to true to remove it (adjudicated_by then names"
        " who cleared it, and the cleared verdict stays in the history too). Your own"
        " observations are not verdicts."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "claim_id": {"type": "string", "description": "The claim's id, from list_claims"},
            "adjudicated_by": {
                "type": "string",
                "description": "The name of the person who gave this judgment",
            },
            "validity": {"type": "string", "enum": [v.value for v in Validity]},
            "rationale": {"type": "string", "description": "Why, in the person's words"},
            "category": {"type": "string"},
            "severity": {"type": "integer", "minimum": 0, "maximum": 3},
            "fix_scope": {"type": "integer", "minimum": 0, "maximum": 3},
            "clear": {"type": "boolean", "description": "Remove the claim's verdict instead"},
        },
        "required": ["claim_id", "adjudicated_by"],
    }

    def __init__(self, service: ClaimService) -> None:
        self._service = service

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        claim_id = required_str(args, "claim_id")
        person = required_str(args, "adjudicated_by")
        clear = args.get("clear", False)
        if not isinstance(clear, bool):
            raise ToolArgumentError("'clear' must be true or false")
        try:
            if clear:
                claim = self._service.clear_verdict(claim_id, person)
            else:
                fields = {k: v for k, v in args.items() if k in ClaimVerdictRequest.model_fields}
                if "validity" not in fields:
                    raise ToolArgumentError("'validity' is required unless 'clear' is true")
                verdict = ClaimVerdictRequest.model_validate(fields).to_domain(person)
                claim = self._service.set_verdict(claim_id, verdict)
        except ValidationError as exc:
            raise ToolArgumentError(str(exc)) from None
        except EntityNotFoundError as exc:
            return error_outcome(str(exc), "Not found")
        except ValueError as exc:
            raise ToolArgumentError(str(exc)) from None
        return ToolOutcome(
            content=dumps(_claim_payload(claim)),
            summary=(
                f"Cleared the verdict on {claim.key}"
                if clear
                else f"Recorded {person}'s verdict on {claim.key}"
            ),
        )


def build_claim_tools(service: ClaimService) -> Sequence[ToolBase]:
    """The claim tools, for MCP clients."""
    return [SubmitClaimsTool(service), ListClaimsTool(service), JudgeClaimTool(service)]
