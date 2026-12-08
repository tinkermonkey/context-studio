"""
Round-trip tools for a client mirroring a taxonomy (DR today), MCP only: submit
changes as a change proposal, then fetch what was decided.

- `submit_proposal_document`: a `context-studio-proposal` document becomes a
  proposal on the taxonomy it names, as `scripts/import_proposal_document.py`
  makes it (`domain/versioning/proposal_document.py`).
- `get_proposal_document`: any proposal as that document, each operation with
  its decision, as `GET /api/proposals/{id}/document` serves it.

And in the formats DR's scripts read today, until DR moves to the document:

- `submit_reflection_plan`: a `dr-reflection-plan/1` plan becomes a proposal,
  as `scripts/import_dr_reflection_plan.py` makes it
  (`adapters/interchange/dr_reflection_plan.py`).
- `get_spec_changes`: a proposal's applied spec changes as
  `cs-dr-spec-changes/1`, as `scripts/export_dr_spec_changes.py` writes them.
- `get_decisions`: a proposal's decisions, as
  `GET /api/proposals/{id}/decisions` serves them.

Decisions are a person's, in Context Studio's review queue; these tools only
propose and read. A result longer than MAX_PROPOSAL_CHARS pages its entries
(pass the offset its truncated note gives); entries are never cut, since the
client writes them into its source.
"""

from __future__ import annotations

import logging
from typing import Any, Mapping

from adapters.chat.proposal_tools import (
    MAX_PROPOSAL_CHARS,
    _capped,
    _dry_run,
    _stored,
    _view,
    proposal_ref,
)
from adapters.chat.tools import (
    ToolArgumentError,
    ToolBase,
    dumps,
    error_outcome,
    int_arg,
    required_str,
)
from adapters.interchange.dr_decisions import decisions_for
from adapters.interchange.dr_reflection_plan import PLAN_FORMAT, PlanError, import_reflection_plan
from adapters.interchange.dr_relationships import DR_TAXONOMY_IDENTIFIER
from adapters.interchange.dr_spec_changes import SPEC_CHANGES_FORMAT, spec_changes_for
from domain.chat.value_objects import ToolOutcome
from domain.mapping.ports import MappingRepository
from domain.ontology.entities import Taxonomy
from domain.ontology.ports import OntologyRepository
from domain.pipelines.exceptions import PipelineInputError
from domain.pipelines.requested_via import REQUESTED_VIA, ensure_may_propose_to
from domain.versioning.exceptions import ChangeProposalNotFoundError, ProposalValidationError
from domain.versioning.proposal_document import (
    PROPOSAL_DOCUMENT_FORMAT,
    ProposalDocumentError,
    check_document_header,
    export_document,
    find_taxonomy,
    import_document,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import ChangeProposal, ProposalSource

_logger = logging.getLogger(__name__)

# The lists of a cs-dr-spec-changes/1 document, in the order get_spec_changes pages them.
SPEC_CHANGE_LISTS = (
    "changes",
    "node_changes",
    "attribute_changes",
    "predicate_changes",
    "skipped",
    "records",
)
_REVIEW = (
    "A person decides each operation in Context Studio's review queue; these tools never decide."
)


class SubmitReflectionPlanTool(ToolBase):
    """Propose a DR reflection plan as one change proposal on the dr_spec taxonomy."""

    name = "submit_reflection_plan"
    description = (
        f"Submit a DR reflection plan (format {PLAN_FORMAT}, the JSON object DR's"
        " spec-enrich proposal-export.ts writes) as one change proposal on the dr_spec"
        " taxonomy, exactly as scripts/import_dr_reflection_plan.py proposes it. Each plan"
        " operation (kind property: create, update or delete of a relationship type, by DR"
        " relationship id) keeps its seq, the key get_decisions joins back on; the plan's"
        " predicate_retirements become predicate deletes after them, and its"
        " source_revision is recorded. The whole plan is checked first: if any operation"
        " doesn't resolve against the workspace (an unknown relationship id or spec node)"
        " or is invalid, nothing is stored and the result lists every problem (stored"
        " false), so fix the plan and submit it whole again. With dry_run true nothing is"
        " stored: you get each operation's scope, stale flag, blockers and auto_apply. A"
        " stored proposal waits as pending: " + _REVIEW + " Follow it with get_proposal;"
        " once decided, get_decisions and get_spec_changes return what to write into the"
        " spec."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {
                "type": "string",
                "description": "The dr_spec taxonomy: its id or identifier (dr_spec)",
            },
            "plan": {
                "type": "object",
                "description": (
                    f"The {PLAN_FORMAT} plan: format, layer, title, rationale (markdown),"
                    " source_revision, operations, predicate_retirements"
                ),
            },
            "dry_run": {
                "type": "boolean",
                "description": "Validate and preview only; store and apply nothing",
            },
        },
        "required": ["taxonomy_id", "plan"],
    }

    def __init__(
        self, service: ProposalService, repo: OntologyRepository, source: ProposalSource
    ) -> None:
        self._service = service
        self._repo = repo
        self._source = source

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = required_str(args, "taxonomy_id")
        plan = args.get("plan")
        if not isinstance(plan, dict):
            raise ToolArgumentError(f"'plan' must be a {PLAN_FORMAT} JSON object")
        dry_run = args.get("dry_run", False)
        if not isinstance(dry_run, bool):
            raise ToolArgumentError("'dry_run' must be true or false")
        taxonomy = self._repo.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            # By identifier too, as a plan names it ("dr_spec")
            found = self._repo.get_by_identifier(taxonomy_id)
            taxonomy = found if isinstance(found, Taxonomy) else None
        if taxonomy is None:
            return error_outcome(
                f"No taxonomy found with id {taxonomy_id!r}.", "Taxonomy not found"
            )
        if taxonomy.identifier != DR_TAXONOMY_IDENTIFIER:
            return error_outcome(
                f"A {PLAN_FORMAT} plan changes DR's spec, the '{DR_TAXONOMY_IDENTIFIER}'"
                f" taxonomy; {taxonomy.title} ({taxonomy_id}) is not it.",
                "Not the DR spec taxonomy",
            )
        try:
            # Only a mirrored taxonomy's client, over MCP, proposes changes to it.
            ensure_may_propose_to(taxonomy, {REQUESTED_VIA: self._source.value})
        except PipelineInputError as exc:
            return error_outcome(str(exc), "Plan not proposed")

        try:
            proposal = import_reflection_plan(
                plan, self._service, self._repo, source=self._source, dry_run=dry_run
            )
        except PlanError as exc:
            return _not_stored(exc.problems)
        except ProposalValidationError as exc:
            return _not_stored(_validation_problems(exc))
        except Exception:  # noqa: BLE001 - the agent gets an answer, the log the detail
            _logger.exception("submit_reflection_plan could not propose a plan")
            return error_outcome(
                f"The plan could not be {'checked' if dry_run else 'proposed'} because of a"
                " server error.",
                "Plan not checked" if dry_run else "Plan not proposed",
            )
        try:
            view = _view(self._service, proposal, dry_run=dry_run)
        except Exception:  # noqa: BLE001 - stored already: never invite a duplicate
            _logger.exception("submit_reflection_plan could not describe proposal %s", proposal.id)
            if dry_run:
                return error_outcome(
                    "The dry run passed validation, but its details could not be read"
                    " because of a server error.",
                    "Dry run details unavailable",
                )
            return _stored(proposal, None)
        return _dry_run(view, self.name) if dry_run else _stored(proposal, view)


def _validation_problems(exc: ProposalValidationError) -> list[dict[str, Any]]:
    return [
        (
            {"seq": e.seq, "code": e.code, "message": e.message}
            if e.seq is not None
            else {"code": e.code, "message": e.message}
        )
        for e in exc.errors
    ]


def _not_stored(problems: list[Any], tool: str = "submit_reflection_plan") -> ToolOutcome:
    """A plan or document that can't be proposed: every problem, nothing stored."""
    what = "Document" if tool == "submit_proposal_document" else "Plan"
    payload: dict[str, Any] = {
        "stored": False,
        "id": None,
        "problems": problems,
        "next": (
            "Nothing was stored. Fix these problems, then call"
            f" {tool} again with the whole of it."
        ),
    }
    content, _ = _capped(payload, "problems", lambda _: "fix these and resend to see the rest")
    return ToolOutcome(content=content, summary=f"{what} not proposed: {len(problems)} problems")


class SubmitProposalDocumentTool(ToolBase):
    """Propose a proposal document's operations as one change proposal."""

    name = "submit_proposal_document"
    description = (
        f"Submit a proposal document (format {PROPOSAL_DOCUMENT_FORMAT}, version 1) as one"
        " change proposal on the taxonomy it names, exactly as"
        " scripts/import_proposal_document.py proposes it. The document names everything"
        " by identifier, in the bundle's vocabulary: taxonomy (its identifier), title,"
        " rationale (markdown: the review page renders it), base_revision ({repo,"
        " commit, spec_version} of your source), and"
        " operations, each {seq, op: create|update|move|delete, kind: scheme|class|"
        "attribute|property|predicate, target (the identifier; an attribute is"
        " owner.attribute), fields (a class's scheme/parent, a property's predicate/"
        "domain/range/cardinality, an attribute's class or property/datatype/required/"
        "default, a class's distinguish_from as [{class: identifier, when}], and"
        " identifier, title, description...), replacement (a delete's"
        " replacement, by identifier), rationale, evidence, probability}. Something"
        " created earlier in the document is named by its identifier too; an update's"
        " target may name a class created earlier only to set its distinguish_from, so"
        " two new classes can name each other (create, create naming the first, update"
        " the first). kind mapping and"
        " mapping_rule change the taxonomy's mappings: a rule is named mapping/identifier"
        " (or mapping/kind#n), its params name entities as the bundle's mappings do"
        " (target side as target_taxonomy:identifier). The whole"
        " document is checked first: if anything doesn't resolve or is invalid, nothing is"
        " stored and the result lists every problem (stored false). With dry_run true"
        " nothing is stored. A stored proposal waits as pending: " + _REVIEW + " Follow it"
        " with get_proposal; once decided, get_proposal_document returns the same document"
        " with each operation's decision."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "document": {
                "type": "object",
                "description": f"The {PROPOSAL_DOCUMENT_FORMAT} document",
            },
            "dry_run": {
                "type": "boolean",
                "description": "Validate and preview only; store and apply nothing",
            },
        },
        "required": ["document"],
    }

    def __init__(
        self,
        service: ProposalService,
        repo: OntologyRepository,
        source: ProposalSource,
        mappings: MappingRepository | None = None,
    ) -> None:
        self._service = service
        self._repo = repo
        self._source = source
        self._mappings = mappings

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        document = args.get("document")
        dry_run = args.get("dry_run", False)
        if not isinstance(dry_run, bool):
            raise ToolArgumentError("'dry_run' must be true or false")
        try:
            check_document_header(document)
        except ProposalDocumentError as exc:
            return _not_stored(exc.problems, self.name)
        assert isinstance(document, dict)
        taxonomy = find_taxonomy(self._repo, document["taxonomy"])
        if taxonomy is None:
            return error_outcome(
                f"No taxonomy found with identifier {document['taxonomy']!r}.",
                "Taxonomy not found",
            )
        try:
            # Only a mirrored taxonomy's client, over MCP, proposes changes to it.
            ensure_may_propose_to(taxonomy, {REQUESTED_VIA: self._source.value})
        except PipelineInputError as exc:
            return error_outcome(str(exc), "Document not proposed")
        try:
            proposal = import_document(
                document,
                self._service,
                self._repo,
                self._source,
                dry_run=dry_run,
                mappings=self._mappings,
            )
        except ProposalDocumentError as exc:
            return _not_stored(exc.problems, self.name)
        except ProposalValidationError as exc:
            return _not_stored(_validation_problems(exc), self.name)
        except Exception:  # noqa: BLE001 - the agent gets an answer, the log the detail
            _logger.exception("submit_proposal_document could not propose a document")
            return error_outcome(
                f"The document could not be {'checked' if dry_run else 'proposed'} because of"
                " a server error.",
                "Document not checked" if dry_run else "Document not proposed",
            )
        try:
            view = _view(self._service, proposal, dry_run=dry_run)
        except Exception:  # noqa: BLE001 - stored already: never invite a duplicate
            _logger.exception(
                "submit_proposal_document could not describe proposal %s", proposal.id
            )
            if dry_run:
                return error_outcome(
                    "The dry run passed validation, but its details could not be read"
                    " because of a server error.",
                    "Dry run details unavailable",
                )
            return _stored(proposal, None)
        return _dry_run(view, self.name) if dry_run else _stored(proposal, view)


class _ProposalReadTool(ToolBase):
    """Base for the tools that read one proposal's outcome in a client's format."""

    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "Proposal id"},
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Entries to skip, for a result too large for one page",
            },
        },
        "required": ["proposal_id"],
    }

    def __init__(self, service: ProposalService) -> None:
        self._service = service

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        try:
            proposal = self._service.get(proposal_id)
        except ChangeProposalNotFoundError:
            return error_outcome(
                f"No proposal found with id {proposal_id!r}.", "Proposal not found"
            )
        try:
            header, lists = self._document(proposal)
        except ValueError as exc:  # reverted, or an applied change DR can't express
            return error_outcome(str(exc), f"{self.name}: not available")
        total = sum(len(entries) for entries in lists.values())
        offset = int_arg(args, "offset", 0, 0, total)
        return ToolOutcome(
            content=_page(header, lists, offset),
            summary=f"{self.name}: {total} entries for “{proposal.title}”",
            entities=(proposal_ref(proposal),),
        )

    def _document(self, proposal: ChangeProposal) -> tuple[dict[str, Any], dict[str, list[Any]]]:
        """The result's header and its lists of entries, in paging order."""
        raise NotImplementedError


class GetSpecChangesTool(_ProposalReadTool):
    """A decided proposal's applied DR spec changes, as cs-dr-spec-changes/1."""

    name = "get_spec_changes"
    description = (
        f"Get a proposal's applied changes to DR's spec as {SPEC_CHANGES_FORMAT}, the same"
        " JSON scripts/export_dr_spec_changes.py writes, for DR's cs-decisions-to-spec.ts to"
        " write into spec/schemas: changes (relationship types), node_changes (node types),"
        " attribute_changes, predicate_changes, skipped (operations not exported, and why;"
        " one with blocks_landing true is a change DR's spec needs that is missing until"
        " fixed, e.g. an entity without its DR reference: give it one and export again."
        " A proposal with a blocking skip isn't fully landable)"
        " and records (DR change-record actions), with the source_revision the proposal was"
        " drafted against and landed once you marked it landed. Works for any proposal on"
        " the DR spec, reflection plan or not; only applied operations export, so read it"
        " once the proposal is decided (" + _REVIEW + "). A reverted proposal is refused."
        " A large document pages: each page has the header and a slice of the entries, the"
        f" lists in the order {', '.join(SPEC_CHANGE_LISTS)}; pass the offset its truncated"
        " note gives and append each list's entries to the previous page's. Land the"
        " changes in the spec, then mark_proposal_landed."
    )

    def __init__(self, service: ProposalService, repo: OntologyRepository) -> None:
        super().__init__(service)
        self._repo = repo

    def _document(self, proposal: ChangeProposal) -> tuple[dict[str, Any], dict[str, list[Any]]]:
        document = spec_changes_for(proposal, self._repo, self._service.decisions_of(proposal.id))
        lists = {key: document.pop(key) for key in SPEC_CHANGE_LISTS}
        return document, lists


class GetDecisionsTool(_ProposalReadTool):
    """The decisions on a proposal, joined to the client's plan by seq."""

    name = "get_decisions"
    description = (
        "Get the decisions on a proposal, as GET /api/proposals/{id}/decisions serves them"
        " (the JSON scripts/export_dr_decisions.py writes for DR's proposal-import.ts"
        " --decisions): decisions holds one {seq, op_id, status, fields?, resolution?,"
        " reason, result_entity_id, decided_at, decided_by} per operation, joined to the"
        " reflection plan by seq. status is pending, applied, rejected or failed; fields"
        " (the applied triple in DR's vocabulary) appears when a reviewer edited the"
        " operation before applying it, resolution when a delete moved or deleted the"
        " relationships using the type. " + _REVIEW + " Pending operations await that"
        " decision. A reverted proposal is refused. A large result pages: pass the offset"
        " its truncated note gives."
    )

    def _document(self, proposal: ChangeProposal) -> tuple[dict[str, Any], dict[str, list[Any]]]:
        decisions = decisions_for(proposal, self._service.decisions_of(proposal.id))
        return {"proposal_id": proposal.id}, {"decisions": decisions}


class GetProposalDocumentTool(_ProposalReadTool):
    """Any proposal as a proposal document, each operation with its decision."""

    name = "get_proposal_document"
    description = (
        f"Get a proposal as a {PROPOSAL_DOCUMENT_FORMAT} document, the JSON"
        " GET /api/proposals/{id}/document serves and scripts/export_proposal_document.py"
        " writes: the taxonomy, title, base_revision, landed, and operations by identifier"
        " (the same shape submit_proposal_document takes), each with its scope and a"
        " decision {status: pending|applied|rejected|failed|withdrawn, reason, reason_code,"
        " edits (the fields a reviewer applied instead, or null), result (what an applied"
        " create made), resolution, decided_at, decided_by}. Operations of a kind the"
        " document doesn't carry are listed in skipped. " + _REVIEW + " A large document"
        " pages: each page has the header and a slice of operations then skipped; pass the"
        " offset its truncated note gives and append each list's entries to the previous"
        " page's."
    )

    def __init__(
        self,
        service: ProposalService,
        repo: OntologyRepository,
        mappings: MappingRepository | None = None,
    ) -> None:
        super().__init__(service)
        self._repo = repo
        self._mappings = mappings

    def _document(self, proposal: ChangeProposal) -> tuple[dict[str, Any], dict[str, list[Any]]]:
        try:
            document = export_document(
                proposal, self._repo, self._service.decisions_of(proposal.id), self._mappings
            )
        except ProposalDocumentError as exc:
            raise ValueError(str(exc)) from exc
        lists = {key: document.pop(key) for key in ("operations", "skipped")}
        return document, lists


def _page(header: Mapping[str, Any], lists: Mapping[str, list[Any]], offset: int) -> str:
    """
    The header and the entries from offset on, within MAX_PROPOSAL_CHARS.

    Entries count across the lists in order. Whole entries are dropped from the
    end, never the first, so paging always advances; an entry is never cut.
    The result is the whole document, unchanged, when it fits from offset 0.
    """
    flat = [(key, entry) for key, entries in lists.items() for entry in entries]
    total = len(flat)
    count = total - offset

    def build(count: int) -> dict[str, Any]:
        shown = flat[offset : offset + count]
        payload: dict[str, Any] = {
            **header,
            **{key: [entry for k, entry in shown if k == key] for key in lists},
        }
        if offset or count < total:
            payload["offset"] = offset
            payload["total"] = total
        if offset + count < total:
            payload["truncated"] = (
                f"showing entries {offset + 1}-{offset + count} of {total}; pass offset"
                f" {offset + count} for the rest"
            )
        return payload

    content = dumps(build(count))
    while count > 1 and len(content) > MAX_PROPOSAL_CHARS:
        count = max(count * 3 // 4, 1)
        content = dumps(build(count))
    return content


def build_interchange_tools(
    service: ProposalService,
    repo: OntologyRepository,
    source: ProposalSource,
    mappings: MappingRepository | None = None,
) -> list[ToolBase]:
    """
    The round-trip tools, MCP only: submit a proposal document or a reflection plan,
    then read what was decided.

    Args:
        service: Makes and reads proposals
        repo: Resolves plans and spec changes against the DR spec taxonomy
        source: Recorded on the proposals a submitted plan makes
        mappings: Reads the taxonomies' mappings, for a document's mapping operations
    """
    return [
        SubmitProposalDocumentTool(service, repo, source, mappings),
        GetProposalDocumentTool(service, repo, mappings),
        SubmitReflectionPlanTool(service, repo, source),
        GetDecisionsTool(service),
        GetSpecChangesTool(service, repo),
    ]
