"""
Advocate review: a taxonomy's advocates give their opinion on a change proposal.

The run builds one briefing on the operations asked about (briefing.py, no
LLM), then asks each advocate for its opinions with one JSON call
(advice.advise), side by side up to the configuration's concurrency. Each
advocate is one item of the run, so progress reads as N of M advocates.

Every opinion kept is recorded through OpinionService with the run's id and
the advocate's version; the entities it cites are resolved to ids in the
taxonomy, and a name that resolves to none is left out with a warning. An
advocate whose call fails records nothing and is listed in the run's output
with why; the run fails only when every advocate failed. An opinion that
can't be saved is a warning on its advocate, whose other opinions and tokens
stand. Opinions are stamped with the advocate's persona and the operations as
the run briefed them, so an edit or an amendment made while it ran reads as
stale. Opinions are advice:
the run changes nothing in the proposal or the taxonomy, so it may run on a
mirrored taxonomy's proposal too.

Asked to (the input's `claims`), a run ends by taking the opinions into claims:
"split" runs notes_to_claims on the proposal, so each oppose and concern opinion
becomes claims of an agent's note, and "triage" runs claim_triage on the
proposal's untriaged claims after it. Each runs as a step of the run, under the
run's id, with its pipeline's default configuration; a step that fails is a
warning and the opinions stand.

An advocate that names a configuration (configuration_ref) is asked with that
configuration's model, temperature and output limit; one that names none with
the run's.

With a chat model and lookup tools (wired from app.py) and a configuration
whose lookup_rounds is above 0, each advocate may look the proposal's taxonomy
up before it answers (advice.advise_with_lookups), up to lookup_rounds rounds;
every lookup is recorded on its opinions. Without them, or for a model no chat
provider serves, it is asked with one call and no tools (advice.advise).
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional, Protocol, cast

from domain.advocacy.entities import Advocate
from domain.advocacy.exceptions import AdvocacyError
from domain.advocacy.opinions import OpinionService
from domain.advocacy.services import AdvocateService
from domain.chat.ports import ChatModel, ChatTool
from domain.ontology.evidence import ContextPolicy
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.ports import OntologyRepository
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.pipelines.exceptions import PipelineExecutionError, PipelineInputError
from domain.pipelines.orchestration.base import (
    PipelineOrchestrator,
    PipelineState,
    implementation_settings,
    llm_parameters,
)
from domain.pipelines.ports import LLMProvider, PipelineRunStatusWriter
from domain.pipelines.requested_via import REQUESTED_VIA
from domain.versioning.claim_refs import EntityRefResolver
from domain.versioning.exceptions import ChangeProposalNotFoundError
from domain.versioning.proposals import ChangeProposal, OperationStatus, ProposedOperation

from .advice import MAX_OUTPUT_TOKENS, Advice, advise, advise_with_lookups
from .briefing import Briefing, BriefingBuilder
from .configurations.default import get_default_config

_logger = logging.getLogger(__name__)

ANSWERED = "answered"
FAILED = "failed"
# How far a run takes the opinions into claims (the input's `claims`)
SPLIT = "split"
TRIAGE = "triage"
CLAIMS_STEPS = (SPLIT, TRIAGE)

# A configuration's run parameters (model, temperature, max_tokens), by its reference
AdvocateParameters = Callable[[str], Mapping[str, Any]]
# (taxonomy id, ids) -> the ids an opinion on the taxonomy may cite
InTaxonomy = Callable[[str, set[str]], set[str]]
# Taxonomy id -> read-only lookup tools on that taxonomy
LookupTools = Callable[[str], Sequence[ChatTool]]


class ClaimStep(Protocol):
    """Runs a claims pipeline (notes_to_claims, claim_triage) to its end, as a step of this run."""

    async def __call__(
        self, pipeline_type: PipelineType, input_data: Mapping[str, Any], run_id: str
    ) -> Mapping[str, Any]:
        """
        Returns:
            What the pipeline reports (its result)

        Raises:
            Exception: If the pipeline failed
        """
        ...


class ProposalReader(Protocol):
    """Reads a proposal (ProposalService)."""

    def get(self, proposal_id: str) -> ChangeProposal:
        """
        Raises:
            ChangeProposalNotFoundError: If there is no such proposal
        """
        ...


@dataclass
class AdvocateReviewState(PipelineState):
    """State for an advocate review run (the input names the proposal)."""


class AdvocateReviewOrchestrator(PipelineOrchestrator):
    """Asks each advocate for its opinions on a proposal and records them."""

    def __init__(
        self,
        llm_provider: LLMProvider,
        ontology_repo: OntologyRepository,
        proposal_service: ProposalReader,
        advocate_service: AdvocateService,
        opinion_service: OpinionService,
        advocate_parameters: Optional[AdvocateParameters] = None,
        in_taxonomy: Optional[InTaxonomy] = None,
        predicate_catalog: Optional[Callable[[str], Any]] = None,
        chat_model: Optional[ChatModel] = None,
        lookup_tools: Optional[LookupTools] = None,
        claim_step: Optional[ClaimStep] = None,
        config: Optional[dict[str, Any]] = None,
        run_id: Optional[str] = None,
        status_writer: Optional[PipelineRunStatusWriter] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """
        Args:
            llm_provider: The LLM the advocates are asked through
            ontology_repo: The ontology the proposal changes
            proposal_service: Reads the proposal
            advocate_service: Reads the advocates and the taxonomy's panel
            opinion_service: Records the opinions
            advocate_parameters: An advocate's configuration_ref -> that
                configuration's run parameters; without it, an advocate that
                names a configuration fails
            in_taxonomy: Which cited ids belong to the taxonomy; without it any
                id an advocate names that exists is kept
            predicate_catalog: Taxonomy id -> predicate catalog for the evidence packs
            chat_model, lookup_tools: The tool-calling model and the taxonomy's
                lookups an advocate may use before answering; without both,
                advocates are asked without tools
            claim_step: Runs the claims pipelines a run asked to end with
                (`claims` in its input); without it such a run is refused
            config: concurrency, max_operations, context_policy and
                lookup_rounds (see the default configuration)
            run_id, status_writer: Where the run's status and progress go
            sleep: Waits before an advocate's call is retried
        """
        super().__init__(llm_provider, run_id, status_writer)
        self._repo = ontology_repo
        self._proposals = proposal_service
        self._advocates = advocate_service
        self._opinions = opinion_service
        self._advocate_parameters = advocate_parameters
        self._in_taxonomy = in_taxonomy
        self._chat_model = chat_model
        self._lookup_tools = lookup_tools
        self._claim_step = claim_step
        self._briefings = BriefingBuilder(ontology_repo, predicate_catalog)
        # The model is the run's (llm_parameters), never a default here
        self._config = {**implementation_settings(get_default_config()), **(config or {})}
        self._sleep = sleep

    async def execute(self, state: PipelineState) -> PipelineState:
        self._write_running_status()
        started = time.monotonic()
        proposal = self._proposal(state.input_data)
        operations = self._operations(proposal, state.input_data.get("seqs"))
        advocates = self._advocates_asked(proposal, state.input_data.get("advocate_ids"))
        claims_to = self._claims_to(state.input_data.get("claims"))
        run_llm = llm_parameters(state.input_data, self._config, MAX_OUTPUT_TOKENS)
        try:
            policy = ContextPolicy(self._config.get("context_policy") or "summary")
        except ValueError as exc:
            raise PipelineInputError(f"Unknown context_policy: {exc}") from exc
        try:
            briefing = self._briefings.build(proposal, operations, policy)
        except EntityNotFoundError as exc:
            raise PipelineInputError(str(exc)) from exc
        resolver = EntityRefResolver(self._repo, self._cites_filter(proposal.taxonomy_id))
        lookups = self._lookups(proposal.taxonomy_id)
        gate = asyncio.Semaphore(max(1, int(self._config.get("concurrency") or 1)))
        total = len(advocates)
        done = 0
        self._report_progress(0, total)

        async def ask(advocate: Advocate) -> dict[str, Any]:
            nonlocal done
            try:
                async with gate:
                    return await self._ask(
                        advocate, proposal, briefing, run_llm, resolver, state.run_id, lookups
                    )
            finally:
                done += 1
                self._report_progress(done, total)

        outcomes = await asyncio.gather(*(ask(a) for a in advocates), return_exceptions=True)
        reports: list[dict[str, Any]] = []
        for advocate, outcome in zip(advocates, outcomes):
            if isinstance(outcome, asyncio.CancelledError):
                raise outcome
            if isinstance(outcome, BaseException) and not isinstance(outcome, Exception):
                raise outcome
            if isinstance(outcome, BaseException):
                # A failure before the call (a configuration that can't be
                # resolved): the advocate failed and recorded nothing, the
                # others stand
                _logger.error(
                    "Advocate %s failed on proposal %s", advocate.id, proposal.id, exc_info=outcome
                )
                outcome = _report(advocate, None, None, FAILED, str(outcome) or repr(outcome))
            reports.append(outcome)
        failed = [r for r in reports if r["status"] == FAILED]
        llm_metadata = _llm_metadata(reports, run_llm["model"], started)
        if not any(r["status"] == ANSWERED for r in reports):
            first = failed[0]
            raise PipelineExecutionError(
                f"No advocate could give an opinion; {first['name']}: {first['failure_reason']}",
                llm_metadata=llm_metadata,
            )
        warnings = [
            {"stage": "advise", "advocate_id": r["advocate_id"], "warning": w}
            for r in reports
            for w in r["warnings"]
        ]
        claims, claim_warnings = await self._claims(proposal, claims_to, reports, state)
        warnings += claim_warnings
        result = {
            "status": "completed_with_warnings" if failed or warnings else "completed",
            "proposal_id": proposal.id,
            "taxonomy_id": proposal.taxonomy_id,
            "seqs": list(briefing.seqs),
            "advocates": reports,
            "opinions": sum(r["opinions"] for r in reports),
            "claims": claims,
            "tool_calls": sum(r["tool_calls"] for r in reports),
            "dropped": sum(r["dropped"] for r in reports),
            "failed": [
                {k: r[k] for k in ("advocate_id", "name", "failure_reason")} for r in failed
            ],
            "tokens_in": llm_metadata["tokens_in"],
            "tokens_out": llm_metadata["tokens_out"],
            "wall_ms": llm_metadata["wall_ms"],
        }
        return replace(
            cast(AdvocateReviewState, state),
            current_status=PipelineRunStatus.COMPLETED,
            result=result,
            llm_metadata=llm_metadata,
            parse_warnings=[*state.parse_warnings, *warnings],
        )

    def _claims_to(self, claims: Any) -> Optional[str]:
        """How far the run takes the opinions into claims: None, SPLIT or TRIAGE."""
        if claims is None:
            return None
        if claims not in CLAIMS_STEPS:
            raise PipelineInputError(f"claims must be {SPLIT} or {TRIAGE}, not {claims!r}")
        if self._claim_step is None:
            raise PipelineInputError("This run can't take opinions into claims")
        return cast(str, claims)

    async def _claims(
        self,
        proposal: ChangeProposal,
        claims_to: Optional[str],
        reports: list[dict[str, Any]],
        state: PipelineState,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """
        The run's last steps, when asked: split the proposal's notes (the new
        opinions among them) into claims, then triage them. Returns what each
        step reported and the warnings of those that failed.
        """
        steps: dict[str, Any] = {}
        warnings: list[dict[str, Any]] = []
        if claims_to is None or not any(r["opinions"] for r in reports):
            return steps, warnings
        scope: dict[str, Any] = {"proposal_id": proposal.id}
        plan = [(SPLIT, PipelineType.NOTES_TO_CLAIMS, scope)]
        if claims_to == TRIAGE:
            plan.append((TRIAGE, PipelineType.CLAIM_TRIAGE, {**scope, "untriaged": True}))
        for name, pipeline_type, step_scope in plan:
            input_data = {
                "taxonomy_id": proposal.taxonomy_id,
                "scope": step_scope,
                # The entry point that started this run is the one asking
                REQUESTED_VIA: state.input_data.get(REQUESTED_VIA),
            }
            try:
                steps[name] = dict(
                    await cast(ClaimStep, self._claim_step)(pipeline_type, input_data, state.run_id)
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                # The opinions are recorded and stand; a later step needs this one
                _logger.exception("Claims step %s failed on proposal %s", name, proposal.id)
                warnings.append(
                    {
                        "stage": name,
                        "warning": f"Could not {name}: {str(exc) or type(exc).__name__}",
                    }
                )
                break
        return steps, warnings

    async def _ask(
        self,
        advocate: Advocate,
        proposal: ChangeProposal,
        briefing: Briefing,
        run_llm: Mapping[str, Any],
        resolver: EntityRefResolver,
        run_id: str,
        lookups: Sequence[ChatTool] = (),
    ) -> dict[str, Any]:
        """One advocate's call and the opinions it records: its report for the run."""
        parameters = self._parameters(advocate, run_llm)
        unserved = None
        if lookups and self._chat_model is not None:
            if self._chat_model.supports_model(parameters["model"]):
                advice = await advise_with_lookups(
                    self._chat_model,
                    lookups,
                    advocate,
                    briefing,
                    model=parameters["model"],
                    max_tokens=parameters["max_tokens"],
                    max_rounds=self._lookup_rounds(),
                )
                return self._record(
                    advocate, proposal, briefing, resolver, run_id, advice, parameters
                )
            unserved = f"Asked without lookups: no chat provider serves {parameters['model']}"
        advice = await asyncio.to_thread(
            advise,
            cast(LLMProvider, self._llm_provider),
            advocate,
            briefing,
            model=parameters["model"],
            temperature=parameters["temperature"],
            max_tokens=parameters["max_tokens"],
            sleep=self._sleep,
        )
        if unserved:
            advice.warnings.insert(0, unserved)
        return self._record(advocate, proposal, briefing, resolver, run_id, advice, parameters)

    def _record(
        self,
        advocate: Advocate,
        proposal: ChangeProposal,
        briefing: Briefing,
        resolver: EntityRefResolver,
        run_id: str,
        advice: Advice,
        parameters: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Record an advocate's opinions: its report for the run."""
        if advice.failed:
            return _report(advocate, advice, parameters, FAILED, advice.failure_reason)
        opinion_ids: list[str] = []
        stances: Counter[str] = Counter()
        for item in advice.opinions:
            on = "the whole proposal" if item.seq is None else f"operation {item.seq}"
            try:
                cited = [(ref, resolver.resolve(ref)) for ref in item.cites]
                unresolved = [ref for ref, entity_id in cited if entity_id is None]
                if unresolved:
                    advice.warnings.append(
                        f"Left out cited names that match nothing in the taxonomy:"
                        f" {', '.join(unresolved)}"
                    )
                # Stamped with the persona and the operations as briefed, so
                # an edit or an amendment made while the run went on reads as
                # stale
                opinion = self._opinions.record(
                    briefing.proposal_id,
                    advocate.id,
                    run_id,
                    item.stance,
                    item.rationale,
                    seq=item.seq,
                    cited_ids=[entity_id for _, entity_id in cited if entity_id],
                    suggested_change=item.suggested_change,
                    tool_calls=advice.tool_calls,
                    advocate_as_asked=advocate,
                    proposal_as_asked=proposal,
                )
            except (AdvocacyError, ChangeProposalNotFoundError, ValueError) as exc:
                # The proposal or the operation changed under the run
                advice.warnings.append(f"Could not record the opinion on {on}: {exc}")
                continue
            except Exception:
                # The answer was paid for and some opinions may be recorded:
                # keep them and the tokens, and say which one was lost
                _logger.exception(
                    "Could not record advocate %s's opinion on %s of proposal %s",
                    advocate.id,
                    on,
                    briefing.proposal_id,
                )
                advice.warnings.append(
                    f"Could not record the opinion on {on}: saving it failed (see the server log)"
                )
                continue
            opinion_ids.append(opinion.id)
            stances[opinion.stance.value] += 1
        report = _report(advocate, advice, parameters, ANSWERED, None)
        report["opinion_ids"] = opinion_ids
        report["opinions"] = len(opinion_ids)
        report["stances"] = dict(stances)
        _logger.info(
            "Advocate %s (%s v%d) on proposal %s: %d opinions, %d dropped, %d lookups,"
            " model %s, %d+%d tokens, %d ms",
            advocate.id,
            advocate.name,
            advocate.version,
            briefing.proposal_id,
            len(opinion_ids),
            advice.dropped,
            len(advice.tool_calls),
            report["model"],
            report["tokens_in"],
            report["tokens_out"],
            report["duration_ms"],
        )
        return report

    def _parameters(self, advocate: Advocate, run_llm: Mapping[str, Any]) -> dict[str, Any]:
        """The model, temperature and output limit the advocate is asked with."""
        if not advocate.configuration_ref:
            return dict(run_llm)
        if self._advocate_parameters is None:
            raise PipelineExecutionError(
                f"{advocate.name} names the configuration {advocate.configuration_ref!r},"
                " and this run can't look configurations up"
            )
        named = self._advocate_parameters(advocate.configuration_ref)
        return llm_parameters(named, None, run_llm.get("max_tokens"))

    def _lookup_rounds(self) -> int:
        return max(0, int(self._config.get("lookup_rounds") or 0))

    def _lookups(self, taxonomy_id: str) -> Sequence[ChatTool]:
        """The lookups advocates get on the taxonomy; none when they are off."""
        if self._chat_model is None or self._lookup_tools is None or not self._lookup_rounds():
            return ()
        return self._lookup_tools(taxonomy_id)

    def _cites_filter(self, taxonomy_id: str) -> Callable[[set[str]], set[str]]:
        if self._in_taxonomy is None:
            return lambda ids: ids
        in_taxonomy = self._in_taxonomy
        return lambda ids: in_taxonomy(taxonomy_id, ids)

    # ----------------------------------------------------------------- input

    def _proposal(self, input_data: Mapping[str, Any]) -> ChangeProposal:
        proposal_id = input_data.get("proposal_id")
        if not isinstance(proposal_id, str) or not proposal_id:
            raise PipelineInputError("proposal_id is required")
        try:
            proposal = self._proposals.get(proposal_id)
        except ChangeProposalNotFoundError as exc:
            raise PipelineInputError(f"No proposal {proposal_id}") from exc
        taxonomy_id = input_data.get("taxonomy_id")
        if taxonomy_id and taxonomy_id != proposal.taxonomy_id:
            raise PipelineInputError(f"Proposal {proposal_id} is about another taxonomy")
        return proposal

    def _operations(self, proposal: ChangeProposal, seqs: Any) -> list[ProposedOperation]:
        return operations_asked(proposal, seqs, int(self._config.get("max_operations") or 0))

    def _advocates_asked(self, proposal: ChangeProposal, advocate_ids: Any) -> list[Advocate]:
        """The advocates named, or the taxonomy's panel."""
        if advocate_ids is not None and (
            not isinstance(advocate_ids, list)
            or not advocate_ids
            or not all(isinstance(a, str) and a for a in advocate_ids)
        ):
            raise PipelineInputError("advocate_ids must be a list of advocate ids")
        try:
            return self._advocates.advocates_to_ask(proposal.taxonomy_id, advocate_ids)
        except (AdvocacyError, EntityNotFoundError) as exc:
            raise PipelineInputError(str(exc)) from exc


def operations_asked(
    proposal: ChangeProposal, seqs: Any, limit: int = 0
) -> list[ProposedOperation]:
    """
    The operations a run asks about: those named by seq, or the pending ones.
    Checked before a run is started too (ask_advocates), so a mistake is told
    at once rather than as a failed run.

    Args:
        proposal: The proposal asked about
        seqs: The seqs named, or None for its pending operations
        limit: The most operations one briefing covers; 0 for no limit

    Raises:
        PipelineInputError: if a seq is unknown or withdrawn, none is pending,
            or there are more than the limit
    """
    if seqs is None:
        operations = [o for o in proposal.operations if o.status is OperationStatus.PENDING]
        if not operations:
            raise PipelineInputError(
                f"Proposal {proposal.id} has no pending operation; name seqs to ask"
                " about decided ones"
            )
    else:
        if not isinstance(seqs, list) or not seqs or not all(_is_int(s) for s in seqs):
            raise PipelineInputError("seqs must be a list of operation numbers")
        by_seq = {o.seq: o for o in proposal.operations}
        unknown = [s for s in seqs if s not in by_seq]
        if unknown:
            raise PipelineInputError(
                f"Proposal {proposal.id} has no operation {', '.join(map(str, unknown))}"
            )
        withdrawn = [s for s in seqs if by_seq[s].status is OperationStatus.WITHDRAWN]
        if withdrawn:
            raise PipelineInputError(
                f"Operation {', '.join(map(str, withdrawn))} was withdrawn by its proposer"
            )
        operations = [by_seq[s] for s in dict.fromkeys(seqs)]
    if limit and len(operations) > limit:
        raise PipelineInputError(
            f"{len(operations)} operations are more than one briefing covers ({limit});"
            " name the seqs to ask about"
        )
    return operations


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _report(
    advocate: Advocate,
    advice: Optional[Advice],
    parameters: Optional[Mapping[str, Any]],
    status: str,
    failure_reason: Optional[str],
) -> dict[str, Any]:
    """What the run's output says about one advocate."""
    metadata = advice.metadata if advice else {}
    return {
        "advocate_id": advocate.id,
        "name": advocate.name,
        "version": advocate.version,
        "configuration_ref": advocate.configuration_ref,
        "model": metadata.get("model") or (parameters or {}).get("model"),
        "status": status,
        "opinions": 0,
        "opinion_ids": [],
        "stances": {},
        "dropped": advice.dropped if advice else 0,
        "tool_calls": len(advice.tool_calls) if advice else 0,
        "warnings": list(advice.warnings) if advice else [],
        "tokens_in": metadata.get("tokens_in", 0),
        "tokens_out": metadata.get("tokens_out", 0),
        "duration_ms": metadata.get("duration_ms", 0),
        "failure_reason": failure_reason,
    }


def _llm_metadata(reports: list[dict[str, Any]], model: str, started: float) -> dict[str, Any]:
    """Model, tokens and latency of the run, in all and per advocate."""
    return {
        "model": model,
        "requests": len(reports),
        "failed_requests": sum(1 for r in reports if r["status"] == FAILED),
        "tokens_in": sum(r["tokens_in"] for r in reports),
        "tokens_out": sum(r["tokens_out"] for r in reports),
        "latency_ms_total": sum(r["duration_ms"] for r in reports),
        "wall_ms": round((time.monotonic() - started) * 1000, 1),
        "advocates": [
            {
                k: r[k]
                for k in (
                    "advocate_id",
                    "model",
                    "tokens_in",
                    "tokens_out",
                    "duration_ms",
                    "tool_calls",
                )
            }
            for r in reports
        ],
    }
