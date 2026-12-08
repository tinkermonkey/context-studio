"""
Advocate tools for the chat assistant and the MCP server (#1781).

An advocate speaks for one constituent of a taxonomy; a taxonomy's panel is
the advocates it seats. `list_advocates` reads them, `ask_advocates` starts an
advocate_review run on a proposal (followed with `get_run`), and
`get_opinions` reads what they said, stale opinions marked. Opinions are
advice: asking changes nothing in the proposal or the taxonomy, so it is
allowed on a mirrored taxonomy too. Defining advocates and setting panels
stay in the app.

`PanelSummary` gives get_proposal its one line per operation.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Optional, Sequence

from adapters.chat.proposal_tools import proposal_ref
from adapters.chat.run_tools import run_payload
from adapters.chat.tools import (
    ToolArgumentError,
    ToolBase,
    _outcome,
    dumps,
    error_outcome,
    optional_str,
    required_str,
)
from adapters.factories.orchestrator_factory import build_run_specific_data
from adapters.pipelines.run_executor import BackgroundRunExecutor
from domain.advocacy.entities import Advocate, HitRate
from domain.advocacy.exceptions import AdvocacyError, OperationNotInProposalError
from domain.advocacy.opinions import AssessedOpinion, OpinionService, Stance
from domain.advocacy.services import AdvocateService
from domain.chat.value_objects import ToolOutcome
from domain.ontology.exceptions import EntityNotFoundError
from domain.pipelines.advocate_review.orchestrator import operations_asked
from domain.pipelines.entities import PipelineType
from domain.pipelines.exceptions import PipelineInputError, PipelineSelectionError
from domain.pipelines.requested_via import REQUESTED_VIA, RequestedVia
from domain.versioning.exceptions import ChangeProposalNotFoundError
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import ChangeProposal

# Stances in the order a summary names them
_STANCE_ORDER = (Stance.SUPPORT, Stance.CONCERN, Stance.OPPOSE, Stance.NO_VIEW)
_STANCE_WORDS = {
    Stance.SUPPORT: "support",
    Stance.CONCERN: "concern",
    Stance.OPPOSE: "oppose",
    Stance.NO_VIEW: "no view",
}

OPINIONS_ARE_ADVICE = (
    "Opinions are advice to weigh when amending a proposal, not decisions: a person"
    " still decides each operation."
)


def _not_found(proposal_id: Any) -> ToolOutcome:
    return error_outcome(f"No proposal found with id {proposal_id!r}.", "Proposal not found")


def _str_list(args: dict[str, Any], name: str) -> Optional[list[str]]:
    value = args.get(name)
    if value is None:
        return None
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v for v in value):
        raise ToolArgumentError(f"'{name}' must be a non-empty list of ids")
    return value


def _int_list(args: dict[str, Any], name: str) -> Optional[list[int]]:
    value = args.get(name)
    if value is None:
        return None
    if (
        not isinstance(value, list)
        or not value
        or not all(isinstance(v, int) and not isinstance(v, bool) for v in value)
    ):
        raise ToolArgumentError(f"'{name}' must be a non-empty list of operation seqs")
    return value


def hit_rate_view(hit_rate: HitRate) -> dict[str, Any]:
    """Judged claims by validity, and the rate (real_defect / judged, null until one is judged)."""
    return {
        "judged": hit_rate.judged,
        "real_defect": hit_rate.real_defect,
        "works_as_designed": hit_rate.works_as_designed,
        "judgment_call": hit_rate.judgment_call,
        "out_of_scope": hit_rate.out_of_scope,
        "rate": hit_rate.rate,
    }


def advocate_view(
    advocate: Advocate, hit_rates: Optional[dict[int, HitRate]] = None
) -> dict[str, Any]:
    """
    An advocate as the tools give it, with its hit rate over all its versions
    and per persona version (those with a judged claim); empty values left out.
    """
    by_version = hit_rates or {}
    view: dict[str, Any] = {
        "id": advocate.id,
        "name": advocate.name,
        "constituent": advocate.constituent,
        "perspective": advocate.perspective,
        "stated_bar": advocate.stated_bar,
        "configuration_ref": advocate.configuration_ref,
        "version": advocate.version,
        "digest": advocate.digest,
        "retired_at": advocate.retired_at,
        "hit_rate": hit_rate_view(sum(by_version.values(), HitRate())),
        "version_hit_rates": (
            [{"version": v, **hit_rate_view(rate)} for v, rate in sorted(by_version.items())]
            or None
        ),
    }
    return {k: v for k, v in view.items() if v is not None}


def _latest_per_advocate(assessed: Sequence[AssessedOpinion]) -> list[AssessedOpinion]:
    """Each advocate's latest opinion (the list is oldest first)."""
    latest: dict[str, AssessedOpinion] = {}
    for item in assessed:
        latest[item.opinion.advocate_id] = item
    return list(latest.values())


def panel_line(assessed: Sequence[AssessedOpinion]) -> Optional[str]:
    """
    One line on what the advocates think: each advocate's latest opinion by
    stance, and how many of those are stale, e.g. "2 support, 1 concern (1
    stale)". None when there is no opinion.
    """
    latest = _latest_per_advocate(assessed)
    if not latest:
        return None
    stances = Counter(item.opinion.stance for item in latest)
    line = ", ".join(f"{stances[s]} {_STANCE_WORDS[s]}" for s in _STANCE_ORDER if stances[s])
    stale = sum(1 for item in latest if item.stale)
    return f"{line} ({stale} stale)" if stale else line


def _by_seq(assessed: Sequence[AssessedOpinion]) -> dict[Optional[int], list[AssessedOpinion]]:
    grouped: dict[Optional[int], list[AssessedOpinion]] = {}
    for item in assessed:
        grouped.setdefault(item.opinion.seq, []).append(item)
    return grouped


class PanelSummary:
    """A proposal's panel line per operation (seq), and for the whole proposal (None)."""

    def __init__(self, opinions: OpinionService) -> None:
        self._opinions = opinions

    def __call__(self, proposal_id: str) -> dict[Optional[int], str]:
        lines = {
            seq: panel_line(items)
            for seq, items in _by_seq(self._opinions.opinions(proposal_id)).items()
        }
        return {seq: line for seq, line in lines.items() if line}


class ListAdvocatesTool(ToolBase):
    """The advocates, or a taxonomy's panel."""

    name = "list_advocates"
    description = (
        "List the advocates: reusable personas that each speak for one constituent of a"
        " taxonomy (name, constituent, perspective: what it cares about and would object"
        " to, and stated_bar when it has one: when it opposes and when a doubt is only a"
        " concern), with their version (bumped by every edit of the persona). Pass taxonomy_id"
        " for that taxonomy's panel, the advocates ask_advocates asks by default."
        " include_retired lists retired advocates too (not with taxonomy_id: a panel"
        " seats none). Each advocate carries its hit_rate: of the claims its oppose and"
        " concern opinions became that a person has judged, how many were real_defect,"
        " works_as_designed, judgment_call or out_of_scope, judged in all, and rate"
        " (real_defect / judged; null until one is judged), over all its versions and in"
        " version_hit_rates per persona version. Advocates and panels are set in the"
        " app, not here."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "Only this taxonomy's panel"},
            "include_retired": {"type": "boolean", "description": "Retired advocates too"},
        },
    }

    def __init__(self, advocates: AdvocateService) -> None:
        self._advocates = advocates

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = optional_str(args, "taxonomy_id")
        include_retired = args.get("include_retired", False)
        if not isinstance(include_retired, bool):
            raise ToolArgumentError("'include_retired' must be true or false")
        if taxonomy_id is not None:
            try:
                advocates = self._advocates.get_panel(taxonomy_id)
            except EntityNotFoundError:
                return error_outcome(
                    f"No taxonomy found with id {taxonomy_id!r}.", "Taxonomy not found"
                )
            payload: dict[str, Any] = {"taxonomy_id": taxonomy_id}
            summary = f"Panel of {len(advocates)} advocates"
        else:
            advocates = self._advocates.list_advocates(include_retired)
            payload = {}
            summary = f"{len(advocates)} advocates"
        hit_rates = self._advocates.hit_rates()
        payload["advocates"] = [advocate_view(a, hit_rates.get(a.id)) for a in advocates]
        payload["total"] = len(advocates)
        return _outcome(payload, "advocates", summary, [])


class AskAdvocatesTool(ToolBase):
    """Start an advocate review of a proposal and return its run id."""

    name = "ask_advocates"
    description = (
        "Ask advocates for their opinions on a change proposal: starts an advocate review"
        " run in the background and returns its run_id at once; follow it with get_run,"
        " then read the opinions with get_opinions. Asks the proposal's taxonomy's panel"
        " unless advocate_ids names advocates (list_advocates), about its pending"
        " operations unless seqs names operations (decided ones may be named, withdrawn"
        " ones may not). Each advocate gives an opinion per operation (support, concern,"
        " oppose or no view, with a rationale and maybe a suggested change) and may give"
        " one on the whole proposal. Asking changes nothing in the proposal or the"
        " taxonomy, so it is allowed on any taxonomy, a mirrored one too. Pass claims split"
        " to end the run by taking the advocates' oppose and concern opinions into claims"
        " (an agent's notes, their advocate and persona version named), or triage to triage"
        " them too. " + OPINIONS_ARE_ADVICE
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "The proposal to ask about"},
            "advocate_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Advocates to ask; the taxonomy's panel when omitted",
            },
            "seqs": {
                "type": "array",
                "items": {"type": "integer"},
                "description": "Operations to ask about; the pending ones when omitted",
            },
            "claims": {
                "type": "string",
                "enum": ["split", "triage"],
                "description": (
                    "End the run by splitting the opinions into claims, or also"
                    " triaging them; no claims when omitted"
                ),
            },
        },
        "required": ["proposal_id"],
    }

    def __init__(
        self,
        executor: BackgroundRunExecutor,
        proposals: ProposalService,
        advocates: AdvocateService,
        requested_via: RequestedVia,
    ) -> None:
        self._executor = executor
        self._proposals = proposals
        self._advocates = advocates
        self._requested_via = requested_via

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        advocate_ids = _str_list(args, "advocate_ids")
        seqs = _int_list(args, "seqs")
        try:
            proposal = self._proposals.get(proposal_id)
        except ChangeProposalNotFoundError:
            return _not_found(proposal_id)
        # The run checks these again; checked here so a mistake is told now
        try:
            asked = self._advocates.advocates_to_ask(proposal.taxonomy_id, advocate_ids)
            operations = operations_asked(proposal, seqs)
        except (AdvocacyError, EntityNotFoundError, PipelineInputError) as e:
            return error_outcome(str(e), "Advocates not asked")
        input_data: dict[str, Any] = {
            "proposal_id": proposal.id,
            "taxonomy_id": proposal.taxonomy_id,
            REQUESTED_VIA: self._requested_via.value,
        }
        if advocate_ids is not None:
            input_data["advocate_ids"] = advocate_ids
        if seqs is not None:
            input_data["seqs"] = seqs
        claims = optional_str(args, "claims")
        if claims is not None:
            if claims not in ("split", "triage"):
                raise ToolArgumentError("'claims' must be split or triage")
            input_data["claims"] = claims
        try:
            run = self._executor.submit(
                PipelineType.ADVOCATE_REVIEW,
                None,
                None,
                input_data,
                specific_data=build_run_specific_data(PipelineType.ADVOCATE_REVIEW, input_data),
            )
        except PipelineSelectionError as e:
            return error_outcome(str(e), "Pipeline not found")
        payload = {
            **run_payload(run),
            "advocates": [{"id": a.id, "name": a.name} for a in asked],
            "seqs": [o.seq for o in operations],
        }
        return ToolOutcome(
            content=dumps(payload),
            summary=f"Asked {len(asked)} advocates about {proposal.title}",
            entities=(proposal_ref(proposal),),
        )


class GetOpinionsTool(ToolBase):
    """A proposal's opinions per operation, stale ones marked."""

    name = "get_opinions"
    description = (
        "Get the advocates' opinions on a change proposal, grouped by operation (seq;"
        " null for opinions on the whole proposal), oldest first, each with its advocate"
        " (and the version of its persona that gave it), stance (support, concern,"
        " oppose or no_view), rationale, cited_ids, suggested_change, lookups (the taxonomy"
        " lookups the advocate made, one line each) and run_id. Each"
        " group has panel: one line on each advocate's latest opinion. A stale opinion"
        " no longer speaks to what is there, and stale_reasons says why:"
        " operation_amended, operation_withdrawn, proposal_changed (an opinion on the"
        " whole proposal whose operations changed) or advocate_edited; ask again with"
        " ask_advocates for a current one. Decisions never make an opinion stale. Pass"
        " seq for one operation's. " + OPINIONS_ARE_ADVICE
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "The proposal"},
            "seq": {"type": "integer", "minimum": 1, "description": "Only this operation's"},
        },
        "required": ["proposal_id"],
    }

    def __init__(
        self, opinions: OpinionService, advocates: AdvocateService, proposals: ProposalService
    ) -> None:
        self._opinions = opinions
        self._advocates = advocates
        self._proposals = proposals

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        seq = args.get("seq")
        if seq is not None and (not isinstance(seq, int) or isinstance(seq, bool)):
            raise ToolArgumentError("'seq' must be an operation's seq")
        try:
            proposal = self._proposals.get(proposal_id)
            assessed = self._opinions.opinions(proposal_id, seq)
        except ChangeProposalNotFoundError:
            return _not_found(proposal_id)
        except OperationNotInProposalError as e:
            return error_outcome(str(e), "Operation not found")
        names: dict[str, str] = {}
        for item in assessed:
            advocate_id = item.opinion.advocate_id
            if advocate_id not in names:
                advocate = self._advocates.get(advocate_id)
                names[advocate_id] = advocate.name if advocate else advocate_id
        grouped = _by_seq(assessed)
        order = sorted(grouped, key=lambda s: -1 if s is None else s)
        operations = [
            {
                "seq": s,
                "panel": panel_line(grouped[s]),
                "opinions": [_opinion_view(item, names) for item in grouped[s]],
            }
            for s in order
        ]
        stale = sum(1 for item in assessed if item.stale)
        payload = {
            "proposal_id": proposal.id,
            "title": proposal.title,
            "taxonomy_id": proposal.taxonomy_id,
            "total": len(assessed),
            "stale": stale,
            "operations": operations,
        }
        summary = f"{len(assessed)} opinions on {proposal.title}" + (
            f" ({stale} stale)" if stale else ""
        )
        return _outcome(payload, "operations", summary, [proposal_ref(proposal)])


def _opinion_view(item: AssessedOpinion, names: dict[str, str]) -> dict[str, Any]:
    opinion = item.opinion
    view: dict[str, Any] = {
        "id": opinion.id,
        "advocate_id": opinion.advocate_id,
        "advocate": names.get(opinion.advocate_id, opinion.advocate_id),
        "advocate_version": opinion.advocate_version,
        "stance": opinion.stance.value,
        "rationale": opinion.rationale,
        "suggested_change": opinion.suggested_change,
        "cited_ids": opinion.cited_ids or None,
        "lookups": [f"{c.name}: {c.summary}" for c in opinion.tool_calls] or None,
        "run_id": opinion.run_id,
        "created_at": opinion.created_at,
        "stale": item.stale,
        "stale_reasons": [r.value for r in item.stale_reasons] or None,
    }
    return {k: v for k, v in view.items() if v is not None}


def build_advocate_read_tools(
    advocates: AdvocateService, opinions: OpinionService, proposals: ProposalService
) -> list[ToolBase]:
    """list_advocates and get_opinions: read-only, served wherever the read tools are."""
    return [ListAdvocatesTool(advocates), GetOpinionsTool(opinions, advocates, proposals)]
