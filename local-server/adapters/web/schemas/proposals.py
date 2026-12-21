"""
Pydantic schemas for the change proposal API.

Names carry the ChangeProposal prefix, the domain's name for a proposal.
"""

import logging
from datetime import datetime
from typing import Annotated, Any, Collection, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from adapters.web.schemas.mappings import MappingInUseResponse
from adapters.web.schemas.ontology import SourceRevisionSchema
from domain.mapping.in_use import MappingUse
from domain.litmus.advice import LitmusAdvice, advice_from_evidence
from domain.pipelines.schema_relationship_reflection.drafts import (
    ReflectionView,
    reflection_view,
)
from domain.versioning.approval_policy import ApprovalPolicy
from domain.versioning.gold import DecisionKind, ProposalDecision
from domain.versioning.in_use import DeleteBlockers, PairMatch, ReplacementCheck
from domain.versioning.proposal_service import MAX_REVIEW_MS
from domain.versioning.proposals import (
    RUN_METADATA_KEYS,
    BulkAction,
    BulkDraft,
    ChangeProposal,
    ChangeScope,
    DuplicateMatch,
    Landing,
    OperationCount,
    OperationKind,
    OperationStatus,
    OperationType,
    PossibleDuplicate,
    ProposalOrigin,
    ProposalSource,
    ProposalStatus,
    ProposedOperation,
    RejectionReason,
    ResolutionStrategy,
    count_operations,
)

logger = logging.getLogger(__name__)

# ==================== Requests ====================


EVIDENCE_DESCRIPTION = (
    'Supporting {"quote", "url", "entity_id"} items (text values), or passages in a source: '
    '{"source_id", "page", "start", "end", "quote"}, where start and end are character '
    "offsets into the source's text (integers from 0 to 2147483647, end exclusive and not "
    "before start) and page is such an integer or null. An applied individual, relationship "
    "or class operation records each source passage as the entity's provenance"
)


class AlternativeRequest(BaseModel):
    """A near match an individual create may be instead: an individual already in the dataset."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["existing"] = Field(..., description='Always "existing"')
    entity_id: str = Field(
        ..., min_length=1, description="An individual in the proposal's taxonomy and dataset"
    )
    similarity: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="How alike the two are, 0 to 1"
    )


class ProposedOperationRequest(BaseModel):
    """One operation as proposed."""

    seq: int = Field(..., description="Position in the proposal; operations apply in this order")
    op: OperationType = Field(
        ...,
        description="create, update, move, delete, or merge (individuals only: fold the "
        "individuals in fields.merged_ids into the target)",
    )
    kind: OperationKind = Field(..., description="The kind of entity targeted")
    target_id: Optional[str] = Field(
        default=None,
        description="The existing entity (update, move, delete); for a merge, the individual "
        "that survives; omit for a create",
    )
    ref: Optional[str] = Field(
        default=None,
        description="A name a create gives its new entity; later operations point at it "
        'as "$<ref>"',
    )
    fields: dict[str, Any] = Field(
        default_factory=dict,
        description="For a create, every field; for an update, only the changed ones; "
        "for a move, the new parent, scheme or taxonomy; for a merge, only merged_ids (a list "
        "of existing individual ids of the target's dataset). An update may give description, "
        'vision or standard_reference as anchored edits instead of a whole value: {"edits": [{"after": anchor, '
        '"insert": text} | {"replace": anchor, "with": text} | {"delete": anchor}, ...]}, '
        "applied in order; each anchor must appear exactly once in the current text. An "
        "operation read back has the text they made in fields and the edits in text_edits: "
        "to keep them as edits on amend, send them here again",
    )
    rationale: Optional[str] = Field(default=None, description="Why this change")
    notes: Optional[str] = Field(
        default=None,
        description="Free-text notes kept with the operation (e.g. a maintainer's notes); "
        "never applied to the entity. Blank notes are stored as null",
    )
    evidence: list[dict[str, Any]] = Field(default_factory=list, description=EVIDENCE_DESCRIPTION)
    probability: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="The proposer's confidence, 0 to 1"
    )
    alternatives: list[AlternativeRequest] = Field(
        default_factory=list,
        description="An individual create only: its near matches, individuals already in the "
        'dataset it may be. Applying it with chosen_alternatives {"kind": "existing", '
        '"entity_id"} creates nothing and points its "$ref" uses at that individual',
    )
    scope: Optional[ChangeScope] = Field(
        default=None, description="A claimed scope; it can only make the computed scope stricter"
    )
    replacement: Optional[str] = Field(
        default=None,
        description="A property (relationship type) or class delete only: what replaces it, "
        'by id, identifier or "$<ref>" of an earlier create of the same kind. A relationship '
        "type's domain and range are compared with the deleted type's (see replacement_check); "
        "a class's replacement tells a mirroring client what to migrate its elements to",
    )
    resolves_claim_ids: list[str] = Field(
        default_factory=list,
        description="Ids of the taxonomy's claims this operation resolves: once it applies they read resolved, with the operation and its proposal named. While it is pending, rejected or withdrawn they stay as they were. Each must be a claim of the proposal's taxonomy",
    )


class NewProposedOperationRequest(ProposedOperationRequest):
    """An operation of a new proposal: its seq may be left out."""

    seq: Optional[int] = Field(  # type: ignore[assignment]  # optional on create only
        default=None,
        description=(
            "Position in the proposal; operations apply in this order. Left out, it is the "
            "operation's position in the list, counting from 1"
        ),
    )


class ChangeProposalLandedRequest(BaseModel):
    """Where the client landed a decided proposal in its source."""

    model_config = ConfigDict(extra="forbid")

    repo: Optional[str] = Field(default=None, min_length=1, description="The source repository")
    commit: str = Field(..., min_length=1, description="The commit that holds the change")
    spec_version: Optional[str] = Field(
        default=None, min_length=1, description="The source's version label at that commit"
    )


class LandingResponse(BaseModel):
    """Where and when a decided proposal landed in its taxonomy's source."""

    repo: Optional[str] = None
    commit: str
    spec_version: Optional[str] = None
    landed_at: datetime

    @classmethod
    def from_domain(cls, landing: Optional[Landing]) -> Optional["LandingResponse"]:
        if landing is None:
            return None
        return cls(
            repo=landing.revision.repo,
            commit=landing.revision.commit,  # type: ignore[arg-type]
            spec_version=landing.revision.spec_version,
            landed_at=landing.landed_at,
        )


class BulkFilterRequest(BaseModel):
    """
    Delete or move every individual of a class with one filter (#1468). It matches
    the class's direct members (not those of its subclasses) in the proposal's dataset, and
    is expanded into ordinary individual operations when the proposal is written:
    the set is frozen then, and each operation is reviewed, applied and found stale
    as if it had been written out. The expanded operations count toward the
    500-operation limit; over it, use the bundle import.
    """

    op: BulkAction = Field(
        ...,
        description="delete: delete every individual; move: replace class_id by to_class_id "
        "in each one's class_ids",
    )
    class_id: str = Field(..., description="The class whose direct members match")
    to_class_id: Optional[str] = Field(
        default=None, description="A move only: the class they take instead"
    )
    rationale: Optional[str] = Field(
        default=None,
        description="Why, kept on every operation it expands into; left out, it says what the "
        "filter does",
    )

    def to_domain(self) -> BulkDraft:
        """The filter as ProposalService takes it."""
        return BulkDraft(
            op=self.op,
            class_id=self.class_id,
            to_class_id=self.to_class_id,
            rationale=self.rationale,
        )


class ChangeProposalCreateRequest(BaseModel):
    """A new change proposal, validated as a whole; nothing is stored if any operation fails."""

    taxonomy_id: str = Field(..., description="The taxonomy the changes are about")
    title: str = Field(..., min_length=1, description="A short summary")
    rationale: Optional[str] = Field(
        default=None,
        description="Why these changes, as a whole, in markdown: the review page renders it",
    )
    source: ProposalSource = Field(ProposalSource.USER, description="Who or what proposed them")
    source_detail: Optional[str] = Field(
        default=None, description="More about the source (MCP client, conversation id, bundle file)"
    )
    source_revision: Optional[SourceRevisionSchema] = Field(
        default=None,
        description=(
            "The revision of the taxonomy's external source the proposal was drafted"
            " against; defaults to the revision the taxonomy was last imported at"
        ),
    )
    operations: list[NewProposedOperationRequest] = Field(
        default_factory=list,
        description="The operations; a proposal needs at least one, counting what its bulk "
        "filters expand into",
    )
    bulk: list[BulkFilterRequest] = Field(
        default_factory=list,
        description="Bulk filters: delete or move every individual of a class. Each is "
        "expanded into ordinary operations numbered after the others' seqs; an operation on "
        "an individual a filter covers is refused (conflicting_op)",
    )
    dataset_id: Optional[str] = Field(
        default=None,
        description="The dataset its individual and relationship operations are in; may be "
        "omitted while the taxonomy has at most one dataset",
    )
    client_metadata: Optional[dict[str, Any]] = Field(
        default=None,
        description="Kept on the proposal for the proposing client (JSON values). A source_id "
        "names the source it was extracted from (a source of the taxonomy), and an origin the "
        "pipeline that made it ({pipeline_type, implementation_id, configuration_ref, "
        "configuration_version, digest}); either is checked when given (422 otherwise). The "
        "keys an extraction run records (run_id, pipeline, pages, extraction_id, "
        "extraction_started_at, partial) can't be set here",
    )
    review_only: bool = Field(
        default=False,
        description="Keep the taxonomy's approval policy off it: a person decides every "
        "operation, none auto-applies (e.g. a benchmark gold check)",
    )
    supersedes: list[str] = Field(
        default_factory=list,
        description="Open proposals on the same taxonomy this one replaces: once it is "
        "stored, each is withdrawn (what it applied rolled back) and linked to it",
    )

    @model_validator(mode="after")
    def _number_operations(self) -> "ChangeProposalCreateRequest":
        """An operation with no seq gets its position in the list, counting from 1."""
        for position, operation in enumerate(self.operations, start=1):
            if operation.seq is None:
                operation.seq = position
        return self

    @field_validator("client_metadata")
    @classmethod
    def _no_run_keys(cls, value: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
        """Only an extraction run records what it decides supersession by."""
        owned = sorted(RUN_METADATA_KEYS & set(value or {}))
        if owned:
            raise ValueError(f"client_metadata can't set {owned}: an extraction run records them")
        return value


class InUseResolutionRequest(BaseModel):
    """How to resolve the relationships still using a relationship type a delete removes."""

    strategy: ResolutionStrategy = Field(
        ...,
        description="move: give each relationship the replacement type instead; delete: "
        "delete them too. Either way the type is deleted afterwards",
    )
    replacement_property_id: Optional[str] = Field(
        default=None,
        description="The type they move to (a move only); every relationship must fit its "
        "domain and range (inheritance-aware) and allow its attributes",
    )
    relationship_ids: list[str] = Field(
        ...,
        description="The relationships the reviewer saw using the type (its blockers' "
        "edges); if those using it at apply time differ, the operation fails "
        "(unresolvable) and nothing changes",
    )


class SchemaChangeRequest(BaseModel):
    """
    A reviewer's finding that the schema needs to change for an element (#2131).

    The element is still decided under today's schema; this is recorded as a
    reviewer claim on the taxonomy, linked from the decision.
    """

    model_config = ConfigDict(extra="forbid")

    text: str = Field(
        ..., min_length=1, description="What needs to change, in the reviewer's words"
    )
    affected_ids: list[str] = Field(
        default_factory=list,
        description="The classes, predicates or attributes it names, by id or identifier "
        '("<class identifier>.<attribute identifier>" for an attribute); one that matches '
        "nothing in the taxonomy is kept as unresolved",
    )
    proposed_change: Optional[str] = Field(
        default=None, description="The change it suggests, if it suggests one"
    )
    intended_class: Optional[str] = Field(
        default=None,
        description="How the element would be typed once the change lands: a class by name, "
        "which may not exist yet",
    )


class ReviewAnnotationRequest(BaseModel):
    """What a reviewer notes for gold beside a decision."""

    model_config = ConfigDict(extra="forbid")

    tier: Optional[Literal["core", "supporting"]] = Field(
        default=None, description="How central the element is (the extraction benchmark's tier)"
    )
    also_defensible: Optional[list[str]] = Field(
        default=None, description="Classes of the taxonomy that would also be right for it, by id"
    )
    schema_change: Optional[SchemaChangeRequest] = Field(
        default=None,
        description="The schema needs to change for it (#2131): recorded as a reviewer claim "
        "linked from the decision; the element is still applied or rejected as decided",
    )


class ChangeProposalApplyRequest(BaseModel):
    """Operations to apply, in seq order, under the proposal's run."""

    operation_ids: list[str] = Field(..., min_length=1, description="Operations to apply")
    amended_at: dict[str, Optional[datetime]] = Field(
        default_factory=dict,
        description="Operation id -> the amended_at the reviewer saw (null: as first "
        "proposed); an operation its proposer amended since is refused (409), so nobody "
        "approves a version they never read",
    )
    force_stale: list[str] = Field(
        default_factory=list,
        description="Operations to apply even though their target changed since proposed",
    )
    edits: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Operation id -> the reviewer's corrections, for ops in operation_ids. "
        "A property update/delete's edit is the complete Context Studio fields to apply as a "
        "property-definition update instead of the proposed ones (an edited delete applies as "
        "an update). An individual "
        "create's edit sets only title (non-empty), class_ids (a non-empty list of class "
        "ids of the proposal's taxonomy) and/or data_properties, overriding the proposed values; "
        "the individual is created with the merged fields, recorded as applied_fields. An "
        "individual update's edit sets only data_properties. Edited data_properties (an object "
        "of attribute identifier to value) replace the proposed ones and are checked as "
        "proposed values are (attributes of the individual's classes, own or inherited, with "
        "the edited class_ids on a create; datatype; allowed values; no null on a create): a "
        "misfit fails only that operation as invalid_edit, naming the attribute. A "
        "relationship create's edit sets property_definition_id, source_id and/or target_id. "
        "An individual create "
        'applied as an existing near match (chosen_alternatives {"kind": "existing"}) takes '
        "no edit",
    )
    resolutions: dict[str, InUseResolutionRequest] = Field(
        default_factory=dict,
        description="Operation id -> how to resolve the relationships still using the "
        "relationship type a property delete in operation_ids removes (see the operation's "
        "blockers), or a property update that retargets (gives the type another domain and "
        "range pair) needs while relationships use it. Moved or deleted in one transaction "
        "with the type; a "
        "misfit or any failing step fails only that operation, changing nothing. An edited "
        "delete applies as an update, so with an edit it takes a resolution only when the "
        "edit retargets the type; an update that renames or reverses the type takes none "
        "(a reverse always swaps the ends of its relationships)",
    )
    chosen_alternatives: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Operation id -> the alternative the reviewer chose over the proposal's "
        "pick (e.g. a reflection's answers per question): a non-empty object, for an "
        "operation in operation_ids that edits also has (the edit applies it); recorded in "
        'its decision as chosen_alternative. For an individual create, {"kind": "existing", '
        '"entity_id"} naming one of its alternatives (near matches) needs no edit: the '
        "create is not performed, the operation applies as that existing individual "
        '(result_entity_id), and later operations\' "$ref" to it point there',
    )
    review_ms: dict[str, Annotated[int, Field(ge=0, le=MAX_REVIEW_MS)]] = Field(
        default_factory=dict,
        description="Operation id -> the milliseconds the reviewer spent on it, for ops in "
        "operation_ids; recorded in its decision (gold's review_ms)",
    )
    annotations: dict[str, ReviewAnnotationRequest] = Field(
        default_factory=dict,
        description="Operation id -> what the reviewer notes for gold (tier, also_defensible "
        "classes of the taxonomy), for ops in operation_ids; recorded in its decision",
    )


class ChangeProposalAmendRequest(BaseModel):
    """
    Change an open proposal in place, as its proposer (#1624): replace pending
    or failed operations by seq, add operations, remove pending ones, restate
    its title and rationale (#2077).
    """

    title: Optional[str] = Field(
        None, min_length=1, description="Its new title; left out, the title is kept"
    )
    rationale: Optional[str] = Field(
        None,
        description="Its new rationale as a whole (an empty string clears it); left out, it "
        "is kept. Restating title or rationale sends no operation back for review",
    )
    replace: list[ProposedOperationRequest] = Field(
        default_factory=list,
        description="Whole operations, each replacing the pending or failed operation with "
        "its seq; validated and scoped as on create. The replaced version is kept in the "
        "operation's amendments",
    )
    add: list[ProposedOperationRequest] = Field(
        default_factory=list, description="Operations with seqs the proposal doesn't have"
    )
    remove: list[int] = Field(
        default_factory=list,
        description="Seqs of pending operations to withdraw (not a decision); replace a "
        "failed one instead",
    )
    add_bulk: list[BulkFilterRequest] = Field(
        default_factory=list,
        description="Bulk filters to add, expanded into operations numbered after every seq "
        "the proposal has. The expanded operations count toward the 500-operation limit, and "
        "an operation (new or kept) on an individual a filter covers is refused",
    )


class RuleFixOperationRequest(BaseModel):
    """One suggested rule fix, as a mapping use's suggested_fixes[].operation gives it."""

    op: OperationType = Field(..., description="update or delete")
    kind: OperationKind = Field(..., description="mapping_rule, or mapping for its settings")
    target_id: str = Field(..., description="The rule, or the mapping")
    fields: dict[str, Any] = Field(
        default_factory=dict, description='An update\'s {"params": ...} or {"settings": ...}'
    )
    rationale: Optional[str] = None


class RuleFixesRequest(BaseModel):
    """
    Fixes for mapping rules of another taxonomy that block a change (#1866),
    proposed on the taxonomy that owns them.
    """

    taxonomy_id: str = Field(..., description="The taxonomy that owns the rules")
    operations: list[RuleFixOperationRequest] = Field(
        ..., description="The fixes; each takes the next free seq of the proposal they go to"
    )
    blocked_proposal_id: Optional[str] = Field(
        default=None, description="The proposal (on another taxonomy) the rules block"
    )
    blocked_change: Optional[str] = Field(
        default=None,
        description="For a change not proposed yet: what it is (e.g. 'the delete of class "
        "Person on taxonomy People'), named in the new proposal's rationale",
    )
    into_proposal_id: Optional[str] = Field(
        default=None,
        description="The open proposal on the taxonomy the fixes join. Needed (or "
        "new_proposal) when several are open; with one open they join it, with none a new "
        "proposal is made",
    )
    new_proposal: bool = Field(
        default=False, description="Start a new proposal even though some are open"
    )


class ChangeProposalWithdrawRequest(BaseModel):
    """Withdraw an open proposal, as its proposer (#1624)."""

    superseded_by: Optional[str] = Field(
        default=None, description="The proposal that replaces it; the two are linked (supersedes)"
    )
    note: Optional[str] = Field(default=None, description="Why, kept on the link")


class ChangeProposalRejectRequest(BaseModel):
    """Operations to reject; without operation_ids, every pending or failed one."""

    operation_ids: Optional[list[str]] = Field(default=None, description="Operations to reject")
    note: Optional[str] = Field(default=None, description="Why; stored as each operation's reason")
    reason_code: Optional[RejectionReason] = Field(
        default=None,
        description="Why, as a code, for every operation rejected; stored on each operation "
        "and its decision beside the note",
    )
    review_ms: dict[str, Annotated[int, Field(ge=0, le=MAX_REVIEW_MS)]] = Field(
        default_factory=dict,
        description="Operation id -> the milliseconds the reviewer spent on it, for "
        "operations being rejected; recorded in its decision (gold's review_ms)",
    )
    annotations: dict[str, ReviewAnnotationRequest] = Field(
        default_factory=dict,
        description="Operation id -> what the reviewer notes for gold, for operations being "
        "rejected; recorded in its decision",
    )


class ChangeProposalReopenRequest(BaseModel):
    """Decided operations to reopen, to decide again."""

    operation_ids: list[str] = Field(
        ...,
        min_length=1,
        description="Applied or rejected individual or relationship creates to reopen",
    )


class AddedPassageRequest(BaseModel):
    """Where in the proposal's source the reviewer found the element."""

    source_id: str = Field(..., min_length=1, description="The proposal's source")
    start: int = Field(..., ge=0, description="Offset of the passage's first character")
    end: int = Field(..., ge=0, description="Offset just past its last character")
    quote: str = Field(
        ..., min_length=1, description="The passage: exactly the source's text at [start, end)"
    )


class AddIndividualRequest(BaseModel):
    """An individual the extraction missed, as the reviewer found it in the source."""

    title: str = Field(..., min_length=1, description="The individual's title")
    class_ids: list[str] = Field(
        ..., min_length=1, description="Its classes: classes of the proposal's taxonomy"
    )
    passage: AddedPassageRequest
    review_ms: Optional[int] = Field(
        default=None,
        ge=0,
        le=MAX_REVIEW_MS,
        description="The milliseconds the reviewer spent on it, recorded in its decision",
    )
    annotation: Optional[ReviewAnnotationRequest] = Field(
        default=None,
        description="What the reviewer notes for gold (its tier), recorded in its decision",
    )


class ReviewWhyRequest(BaseModel):
    """A reviewer's why on an extracted individual: what it should have been, and one line."""

    operation_id: str = Field(
        ..., min_length=1, description="The individual create the why is about"
    )
    should_be: Literal["class", "new_entity", "none"] = Field(
        ...,
        description="What it should have been: another class of the taxonomy (class_id), "
        "something the taxonomy has no class for yet, or not an element at all",
    )
    class_id: Optional[str] = Field(
        default=None, description="The class it should have been; only with should_be class"
    )
    reason: str = Field(
        ..., min_length=1, max_length=1000, description="The reviewer's one line on why"
    )


class SplitIndividualRequest(BaseModel):
    """An individual create that names several things, split into one per part."""

    operation_id: str = Field(
        ...,
        min_length=1,
        description="The individual create to split: pending or failed, or decided"
        " (applied or rejected), which is reopened first and its decision superseded",
    )
    parts: list[Annotated[str, Field(min_length=1)]] = Field(
        ...,
        min_length=2,
        description="The parts' titles, each distinct; each part keeps the element's "
        "classes and evidence",
    )
    carry: dict[str, list[int]] = Field(
        default_factory=dict,
        description="Relationship operation id -> the indexes into parts it is carried "
        "to, for the undecided relationship creates naming the element by $ref; one not "
        "named is carried to every part",
    )
    review_ms: Optional[int] = Field(
        default=None,
        ge=0,
        le=MAX_REVIEW_MS,
        description="The milliseconds the reviewer spent on the split, recorded in the "
        "element's rejected decision",
    )


# ==================== Responses ====================


class EdgeEndResponse(BaseModel):
    """One end of a relationship, with the classes it is typed by."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    class_ids: list[str] = Field(
        default_factory=list, description="An individual's classes, or a class end itself"
    )
    class_titles: list[str] = Field(default_factory=list)
    dataset_id: Optional[str] = Field(
        default=None, description="An individual end's dataset (null for a class end)"
    )


class BlockingEdgeResponse(BaseModel):
    """A relationship that uses the relationship type being deleted."""

    model_config = ConfigDict(from_attributes=True)

    relationship_id: str
    source: EdgeEndResponse
    target: EdgeEndResponse
    attributes: dict[str, Any] = Field(default_factory=dict)
    dataset_id: Optional[str] = Field(
        default=None, description="The relationship's dataset: its source individual's"
    )


class ReplacementTypeResponse(BaseModel):
    """A relationship type every blocking relationship fits."""

    model_config = ConfigDict(from_attributes=True)

    property_id: str
    identifier: str
    title: str
    reversed: bool = Field(
        default=False,
        description="Its domain and range are the deleted type's reversed: moving re-creates "
        "each relationship with its source and target swapped",
    )


class DeleteBlockersResponse(BaseModel):
    """What blocks a relationship-type delete: the relationships that still use the type."""

    model_config = ConfigDict(from_attributes=True)

    edges: list[BlockingEdgeResponse]
    replacements: list[ReplacementTypeResponse] = Field(
        default_factory=list,
        description="Types whose domain and range accept both ends of every edge "
        "(inheritance-aware; swapped, for a reversed type) and that allow their attributes; "
        "empty when none does",
    )
    move_unavailable_reason: Optional[str] = Field(
        default=None, description="Why no type fits, when replacements is empty"
    )


class ResolvedEdgeResponse(BaseModel):
    """A relationship a resolved delete moved or deleted."""

    model_config = ConfigDict(from_attributes=True)

    relationship_id: str
    source_id: str
    target_id: str
    source_title: str
    target_title: str
    moved_to_id: Optional[str] = Field(
        default=None,
        description="The relationship of the replacement type made in its place (a move)",
    )


class InUseResolutionResponse(BaseModel):
    """How a relationship-type delete resolved the relationships that still used it."""

    model_config = ConfigDict(from_attributes=True)

    strategy: ResolutionStrategy
    replacement_property_id: Optional[str] = None
    replacement_identifier: Optional[str] = None
    reversed: bool = Field(
        default=False,
        description="A move to a reversed type: each relationship was re-created with its "
        "ends swapped (edges keep the original ends)",
    )
    edges: list[ResolvedEdgeResponse] = Field(
        default_factory=list, description="The relationships moved or deleted"
    )


class ClassEndResponse(BaseModel):
    """A domain or range class (both null: untyped)."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    title: Optional[str] = None


class ChainLinkResponse(BaseModel):
    """One replacement in a chain of deletes."""

    model_config = ConfigDict(from_attributes=True)

    replacement_id: str = Field(..., description='The type: an id or "$<ref>"')
    identifier: Optional[str] = None
    deleted_by_seq: Optional[int] = Field(
        default=None,
        description="The delete of this proposal that removes it; null where the chain ends",
    )


class ReplacementCheckResponse(BaseModel):
    """A relationship-type delete's named replacement, compared with the deleted type."""

    model_config = ConfigDict(from_attributes=True)

    replacement_id: str = Field(..., description='The replacement as proposed: an id or "$<ref>"')
    property_id: Optional[str] = Field(
        default=None,
        description="The replacement type once it exists; null for a $ref whose create isn't "
        "applied yet, or a replacement since deleted",
    )
    identifier: Optional[str] = None
    title: Optional[str] = None
    pair: PairMatch = Field(
        ...,
        description="same: the same domain and range; reversed: the two swapped; different: "
        "a different pair of classes (flagged: it can't take over the deleted type's "
        "relationships as they are); missing: the replacement is gone or its create rejected",
    )
    deleted_domain: ClassEndResponse
    deleted_range: ClassEndResponse
    domain: Optional[ClassEndResponse] = Field(default=None, description="Null when missing")
    range: Optional[ClassEndResponse] = Field(default=None, description="Null when missing")
    replacement_deleted: bool = Field(
        default=False, description="The proposal also deletes the replacement (flagged)"
    )
    chain: list[ChainLinkResponse] = Field(
        default_factory=list,
        description="Empty unless replacement_deleted: each replacement in turn, following "
        "each delete's own replacement, to the type it ends at (the last link, with no "
        "deleted_by_seq) or until it comes back round",
    )
    cycle: bool = Field(
        default=False,
        description="The chain comes back round to a type already in it: every type in it "
        "is deleted, so nothing replaces this one",
    )


class ReflectionTripleResponse(BaseModel):
    """A relationship type as the decision model read it: class labels and predicate."""

    source: str
    predicate: str
    target: str


class ReflectionOptionResponse(BaseModel):
    """One option of a sorting question."""

    option: str = Field(..., description='A class label, a predicate, "reverse:<p>" or "none"')
    probability: float
    class_id: Optional[str] = Field(
        default=None,
        description="The class the option names (source and target questions); null for a "
        "predicate, none, or an operation proposed before class ids were kept",
    )
    current: bool = Field(..., description="The type's current answer")
    plan: bool = Field(..., description="The answer the change plan took")


class ReflectionQuestionResponse(BaseModel):
    """One sorting question and its options, likeliest first."""

    question: str = Field(..., description="source_for, target_for or predicate_for")
    options: list[ReflectionOptionResponse]


class ReflectionResponse(BaseModel):
    """
    A schema relationship reflection operation's plan row, read from its evidence.
    """

    plan_kind: str = Field(
        ...,
        description="remove-duplicate, rename-predicate, reverse, retarget, compound or conflict",
    )
    p: Optional[float] = Field(default=None, description="The minimum probability of the change")
    current: Optional[ReflectionTripleResponse] = Field(
        default=None, description="The type's triple when reflected (null on older proposals)"
    )
    replacement: Optional[str] = Field(
        default=None, description='The plan\'s triple, "source p target"'
    )
    questions: list[ReflectionQuestionResponse]
    evidence_pack: list[str] = Field(
        default_factory=list, description="The evidence pack the decision model read, by block"
    )

    @classmethod
    def from_view(cls, view: ReflectionView) -> "ReflectionResponse":
        current = view.current
        return cls(
            plan_kind=view.plan_kind,
            p=view.p,
            current=(
                ReflectionTripleResponse(
                    source=current.source, predicate=current.predicate, target=current.target
                )
                if current is not None
                else None
            ),
            replacement=view.replacement,
            questions=[
                ReflectionQuestionResponse(
                    question=question,
                    options=[ReflectionOptionResponse(**vars(o)) for o in options],
                )
                for question, options in view.answers.items()
            ],
            evidence_pack=list(view.evidence_pack),
        )


class LitmusAnswerResponse(BaseModel):
    """One litmus test's answer about an extracted individual."""

    test_id: str
    identifier: str = Field(..., description="The test's identifier in its taxonomy")
    question: str = Field(..., description="The test's yes/no question")
    p_yes: Optional[float] = Field(
        default=None, description="The probability of yes; null when the model gave none"
    )
    answer: Optional[bool] = Field(
        default=None, description="Yes when p_yes is 0.5 or more; null without p_yes"
    )
    toward: list[str] = Field(
        default_factory=list,
        description="Classes the answer points toward (its polarity applied: a no points "
        "the other way)",
    )
    away: list[str] = Field(default_factory=list, description="Classes it points away from")


class LitmusAdviceResponse(BaseModel):
    """
    What the kept litmus tests said about an extracted individual (#1997):
    advice for the reviewer; it never changed the individual's class.
    """

    decision_model: str = Field(..., description="The decision-model instance that answered")
    typed_class_id: str = Field(..., description="The class the extraction typed it with")
    suggested_class_id: Optional[str] = Field(
        default=None,
        description="Another class the answers point to, clearly ahead of the typed one; "
        "null when they point to none",
    )
    answers: list[LitmusAnswerResponse]

    @classmethod
    def from_advice(cls, advice: LitmusAdvice) -> "LitmusAdviceResponse":
        return cls(
            decision_model=advice.decision_model,
            typed_class_id=advice.typed_class_id,
            suggested_class_id=advice.suggested_class_id,
            answers=[
                LitmusAnswerResponse(
                    test_id=a.test_id,
                    identifier=a.identifier,
                    question=a.question,
                    p_yes=a.p_yes,
                    answer=a.answer,
                    toward=list(a.toward),
                    away=list(a.away),
                )
                for a in advice.answers
            ],
        )


class AlternativeResponse(BaseModel):
    """A near match of an individual create: an individual already in the dataset."""

    kind: Literal["existing"] = Field(..., description='Always "existing"')
    entity_id: str = Field(..., description="The existing individual")
    similarity: Optional[float] = Field(default=None, description="How alike the two are, 0 to 1")
    title: Optional[str] = Field(
        default=None, description="The individual's current title; null if it no longer exists"
    )


class PossibleDuplicateResponse(BaseModel):
    """An individual already in the dataset that an individual create may duplicate."""

    model_config = ConfigDict(from_attributes=True)

    individual_id: str = Field(..., description="The existing individual")
    title: str = Field(..., description="Its title")
    class_ids: list[str] = Field(..., description="Its classes")
    class_titles: list[str] = Field(..., description="Their titles, in the same order")
    matched_by: DuplicateMatch = Field(
        ...,
        description="Why it was flagged: title (the same title, ignoring case, in any class "
        "of the dataset), key (the same individual_key among the create's classes: "
        "'Mastodon' and 'Mastodon Inc.') or similarity (a title embedding at least as close "
        "as the recognition threshold)",
    )
    similarity: Optional[float] = Field(
        default=None, description="The title similarity, 0 to 1, when matched_by is similarity"
    )
    same_class: bool = Field(
        ...,
        description="It is in one of the create's classes; with matched_by title, applying "
        "the create as proposed fails (duplicate title)",
    )
    offered: bool = Field(
        ...,
        description="It was among the create's alternatives (near matches) when proposed; "
        "false when it is new since",
    )
    created_at: Optional[datetime] = Field(default=None, description="When it was created")
    proposal_id: Optional[str] = Field(
        default=None, description="The proposal whose apply created it, when the history says"
    )
    proposal_title: Optional[str] = Field(default=None, description="That proposal's title")


class BulkFilterResponse(BaseModel):
    """The bulk filter an individual operation was expanded from (#1468)."""

    model_config = ConfigDict(from_attributes=True)

    op: BulkAction
    class_id: str
    class_title: Optional[str] = Field(default=None, description="The class's title now")
    to_class_id: Optional[str] = None
    to_class_title: Optional[str] = Field(default=None, description="A move's class, by title")
    dataset_id: Optional[str] = None


class ProposedOperationResponse(BaseModel):
    """One proposed operation and its outcome."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    seq: int
    op: OperationType
    kind: OperationKind
    target_id: Optional[str] = None
    ref: Optional[str] = None
    fields: dict[str, Any] = Field(default_factory=dict)
    base: dict[str, Any] = Field(
        default_factory=dict,
        description="The touched fields' values when proposed (a delete: the whole entity)",
    )
    rationale: Optional[str] = None
    notes: Optional[str] = Field(
        default=None,
        description="Free-text notes kept with the operation; never applied to the entity",
    )
    evidence: list[dict[str, Any]] = Field(default_factory=list, description=EVIDENCE_DESCRIPTION)
    probability: Optional[float] = None
    alternatives: list[AlternativeResponse] = Field(
        default_factory=list,
        description="An individual create only: its near matches, individuals already in the "
        'dataset it may be. Choose one at apply with chosen_alternatives {"kind": "existing", '
        '"entity_id"}',
    )
    merged_titles: dict[str, str] = Field(
        default_factory=dict,
        description="A merge only: the title of each merged individual by id, from the "
        "individual or, once deleted, from its delete change event",
    )
    bulk: Optional[BulkFilterResponse] = Field(
        default=None,
        description="An individual delete or class_ids update that a bulk filter expanded "
        "into: the filter. Operations with the same filter are one group (the review list's "
        "header names it); an operation an amendment replaced has none. Null otherwise",
    )
    possible_duplicates: list[PossibleDuplicateResponse] = Field(
        default_factory=list,
        description="An individual create that is pending or failed, or was applied by this "
        "call: the individuals already in the dataset, as it is now, that it may duplicate, "
        "strongest first, with how each matched and where it came from. Evidence only: "
        "applying the create still creates it, and nothing merges or rejects it. To use an "
        'existing one instead, apply with chosen_alternatives {"kind": "existing", '
        '"entity_id"} (an individual flagged since the proposal was made is accepted too). '
        "Empty when a read leaves it out (a list) and for a decided create",
    )
    scope: ChangeScope
    status: OperationStatus
    result_entity_id: Optional[str] = Field(
        default=None,
        description="The entity made or changed; for a matched create, the existing individual",
    )
    matched: bool = Field(
        default=False,
        description="Applied as one of its alternatives: the create made nothing, and "
        'result_entity_id is the existing individual its "$ref" uses point at',
    )
    reason: Optional[str] = Field(
        default=None, description='Why it failed ("<code>: <detail>") or was rejected'
    )
    reason_code: Optional[RejectionReason] = Field(
        default=None, description="Why a reviewer rejected it, as a code; null otherwise"
    )
    applied_fields: Optional[dict[str, Any]] = Field(
        default=None,
        description="Set when a reviewer edited the operation: the fields actually applied, "
        "as an update for a property operation (an edited delete applies as an update), or an "
        "individual or relationship create's, or an individual update's, fields merged with "
        "the edit. Null = applied as proposed, or not "
        "applied",
    )
    resolution: Optional[InUseResolutionResponse] = Field(
        default=None,
        description="Set when a relationship-type delete or retarget was applied with a "
        "resolution: what happened to the relationships that used it. Null otherwise",
    )
    stale: bool = Field(
        default=False,
        description="Pending or failed, and its target is gone or a field it touches "
        "changed since proposed; applying it needs force_stale",
    )
    type_usage: Optional[DeleteBlockersResponse] = Field(
        default=None,
        description="A pending or failed relationship-type update that keeps its pair (a "
        "rename or reverse) while relationships use the type: those relationships and the "
        "types they all fit. Applying it as proposed needs nothing, but an edit that "
        "retargets the type needs a resolution of them. Null otherwise",
    )
    blockers: Optional[DeleteBlockersResponse] = Field(
        default=None,
        description="A pending or failed relationship-type delete, or update that retargets "
        "the type, whose type relationships still use: applying it as proposed fails; it "
        "needs a resolution. Null otherwise. "
        "The proposed replacement, when it fits, is listed first",
    )
    domain_range_mismatch: Optional[str] = Field(
        default=None,
        description="A pending or failed relationship create whose source or target doesn't "
        "fit its type's domain or range (inheritance-aware: an individual of a subclass "
        "fits): why, e.g. 'target is Place, not Room'. Applying it fails "
        "(domain_range_mismatch) and the approval policy never auto-applies it. Null "
        "otherwise, and in proposal lists (read the proposal for it)",
    )
    mapping_in_use: Optional[MappingInUseResponse] = Field(
        default=None,
        description="A pending or failed delete of a class (or its attributes), predicate, "
        "relationship type or attribute that a mapping rule (or a mapping's settings) names, "
        "or an attribute update that stops allowing a value a rule's guard tests: the rules "
        "involved, on either taxonomy, and the order to fix them in. Applying it fails "
        "(mapping_in_use) until no rule names it; the approval policy never auto-applies "
        "it. Rules of another taxonomy are fixed by a proposal on that taxonomy first. "
        "Each use nothing fixes yet carries suggested_fixes, each a ready operation. "
        "Null otherwise, and in proposal lists (read the proposal for it)",
    )
    proposed_replacement_id: Optional[str] = Field(
        default=None,
        description="A relationship-type or class delete only: the type the proposer names "
        'as its replacement (an id, or "$<ref>" of a create of the same kind in this '
        "proposal). A class's replacement is informational: it tells a client that mirrors "
        "the taxonomy what to migrate the deleted class's elements to",
    )
    replacement_check: Optional[ReplacementCheckResponse] = Field(
        default=None,
        description="Set when a relationship-type delete's proposed_replacement_id is: how "
        "its pair compares",
    )
    no_passage: bool = Field(
        default=False,
        description="An operation of an extraction from a source that cites no passage in it: "
        "the extraction couldn't place its quote in the text. The approval policy never "
        "auto-applies it, and the review's bulk accept leaves it to be accepted on its own",
    )
    auto_apply: Optional[bool] = Field(
        default=None,
        description="A dry run only: eligible to auto-apply, i.e. the taxonomy's approval "
        "policy would apply it as soon as proposed and no in-use blockers stop it (applying "
        "can still fail). Null otherwise",
    )
    added_by_reviewer: bool = Field(
        default=False,
        description="Added to the proposal by its reviewer (an element the extraction "
        "missed, found in its source), not proposed",
    )
    split_from: Optional[str] = Field(
        default=None,
        description="Made by a reviewer's split: a part's, the individual create it was "
        "split from; a relationship carried over to a part's, the relationship create it "
        "copies. Null otherwise",
    )
    amended_at: Optional[datetime] = Field(
        default=None,
        description="When its proposer last amended it, or added it to the stored proposal; "
        "null if it is as first proposed: a reviewer who read it should read it again",
    )
    amendments: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Its earlier versions, oldest first, each {fields, base, rationale, "
        "probability, evidence, amended_at}: what each amendment replaced",
    )
    resolves_claim_ids: list[str] = Field(
        default_factory=list,
        description="Ids of the taxonomy's claims this operation resolves: once it applies they read resolved, with the operation and its proposal named. While it is pending, rejected or withdrawn they stay as they were",
    )
    text_edits: dict[str, list[dict[str, str]]] = Field(
        default_factory=dict,
        description="An update only: the anchored edits it was proposed with, by field "
        "(description, vision or standard_reference). fields holds the text they make and base the text they "
        "were applied to; applying it applies them again to the text as it is then, and "
        "it is stale only when an anchor no longer matches. Empty otherwise",
    )
    reflection: Optional[ReflectionResponse] = Field(
        default=None,
        description="A schema relationship reflection operation's plan row: kind, p, the "
        "ranked answers to its sorting questions and the evidence pack. Null otherwise",
    )
    litmus: Optional[LitmusAdviceResponse] = Field(
        default=None,
        description="An extracted individual's litmus advice (#1997): each kept test's "
        "answer and the class they point to, read from its evidence. Null otherwise",
    )


class ProposalOriginResponse(BaseModel):
    """The pipeline and version that produced a proposal."""

    pipeline_type: str = Field(..., description="The pipeline type, e.g. individual_extraction")
    implementation_id: str = Field(
        ..., description="The implementation of the pipeline that ran, e.g. find_then_type"
    )
    configuration_ref: str = Field(..., description="The configuration the run was pinned to")
    configuration_version: int = Field(
        ...,
        description="That configuration's version: a stored configuration's goes up with every "
        "edit, its stage prompts' included; a built-in one is version 1",
    )
    digest: str = Field(
        ...,
        description="A short hash of what that configuration version made the run do: its "
        "settings, the stage prompts the implementation resolved (defaults included) and the "
        "model, temperature and output-token limit the run executed with. It does not cover "
        "the implementation's own code, prompts that live in code included",
    )
    model: Optional[str] = Field(
        default=None,
        description="The model the run executed with; null when it named none, and on "
        "proposals made before runs recorded it",
    )

    @classmethod
    def from_domain(cls, origin: Optional[ProposalOrigin]) -> Optional["ProposalOriginResponse"]:
        """The response for an origin; None for none."""
        if origin is None:
            return None
        return cls(**origin.to_json())


class OperationCountResponse(BaseModel):
    """How many of a proposal's operations share one op, kind, status and scope."""

    op: OperationType
    kind: OperationKind
    status: OperationStatus
    scope: ChangeScope
    count: int

    @classmethod
    def from_domain(cls, count: OperationCount) -> "OperationCountResponse":
        return cls(
            op=count.op, kind=count.kind, status=count.status, scope=count.scope, count=count.count
        )


class ProposalLinkResponse(BaseModel):
    """A link between this proposal and another, seen from this one (#1624)."""

    kind: Literal["supersedes", "superseded_by", "reverses", "reversed_by"] = Field(
        ...,
        description="supersedes: this proposal replaces the other, which was withdrawn; "
        "superseded_by: the reverse. reverses / reversed_by: a reversal and the landed "
        "proposal it undoes",
    )
    proposal_id: str = Field(..., description="The other proposal")
    title: Optional[str] = Field(default=None, description="The other proposal's title")
    status: Optional[ProposalStatus] = Field(
        default=None, description="The other proposal's status"
    )
    created_at: datetime
    note: Optional[str] = None
    operations_applied: Optional[int] = Field(
        default=None,
        description="On a reversed_by link: how many of the reversal's operations were applied, "
        "that is how many changes it undid",
    )
    operations_total: Optional[int] = Field(
        default=None, description="On a reversed_by link: how many operations the reversal has"
    )


class ChangeProposalResponse(BaseModel):
    """A change proposal with its operations in seq order."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Also the batch run id its applied changes are tagged with")
    review_url: Optional[str] = Field(
        default=None,
        description=(
            "The proposal's review page; set on the answer to a create (not a dry run), and "
            "left out when server.ui_base_url is null"
        ),
    )
    taxonomy_id: str
    title: str
    rationale: Optional[str] = Field(default=None, description="Why these changes, in markdown")
    source: ProposalSource
    source_detail: Optional[str] = None
    created_at: datetime
    status: ProposalStatus
    source_revision: Optional[SourceRevisionSchema] = Field(
        default=None, description="The source revision the proposal was drafted against"
    )
    landed: Optional[LandingResponse] = Field(
        default=None,
        description=(
            "Set once the client landed the decided proposal in its source; null while unlanded"
        ),
    )
    dry_run: bool = Field(
        default=False,
        description="Validated only: nothing was stored or applied, and the ids are not kept",
    )
    operations: list[ProposedOperationResponse] = Field(
        ...,
        description="Its operations in seq order; empty in a list's summary form (fields=summary)",
    )
    review_only: bool = Field(
        default=False,
        description="Set at create time: the approval policy never applies any of it",
    )
    links: list[ProposalLinkResponse] = Field(
        default_factory=list,
        description="Its links to other proposals (supersedes, superseded_by, reverses, "
        "reversed_by), oldest first; in a list's summary form too, so the list can say a "
        "reversal is open",
    )
    counts: list[OperationCountResponse] = Field(
        ...,
        description="Its operations counted by op, kind, status and scope (in the summary form "
        "too, where operations is empty)",
    )
    dataset_id: Optional[str] = Field(
        default=None, description="The dataset its individual and relationship operations are in"
    )
    client_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="What the proposing client keeps on the proposal for itself; Context "
        "Studio acts on none of it",
    )
    origin: Optional[ProposalOriginResponse] = Field(
        default=None,
        description="The pipeline run configuration that produced it (pipeline type, "
        "implementation, configuration and version). Null for a proposal no pipeline run made, "
        "and for one made before runs recorded their origin. A new whole extraction of a source "
        "supersedes only the open proposals of the same implementation",
    )

    @classmethod
    def from_domain(
        cls,
        proposal: ChangeProposal,
        stale_ids: set[str],
        blockers: Optional[dict[str, DeleteBlockers]] = None,
        replacement_checks: Optional[dict[str, ReplacementCheck]] = None,
        auto_apply_ids: Optional[Collection[str]] = None,
        type_usage: Optional[dict[str, DeleteBlockers]] = None,
        alternative_titles: Optional[dict[str, str]] = None,
        merged_titles: Optional[dict[str, str]] = None,
        bulk_class_titles: Optional[dict[str, str]] = None,
        domain_range_mismatches: Optional[dict[str, str]] = None,
        links: Collection[ProposalLinkResponse] = (),
        mapping_uses: Optional[dict[str, list[MappingUse]]] = None,
        possible_duplicates: Optional[dict[str, list[PossibleDuplicate]]] = None,
    ) -> "ChangeProposalResponse":
        """
        Build the response, flagging the operations in stale_ids, with their blockers.

        Args:
            auto_apply_ids: A dry run's auto-apply verdict (see
                ProposalService.auto_apply_operation_ids); given, the response
                is a dry run and each operation says whether it would auto-apply
            type_usage: See ProposalService.type_usage
            alternative_titles: See ProposalService.alternative_titles
            bulk_class_titles: See ProposalService.bulk_class_titles
            domain_range_mismatches: See ProposalService.domain_range_mismatches
            mapping_uses: See ProposalService.mapping_uses
            possible_duplicates: See ProposalService.possible_duplicates
        """
        blockers = blockers or {}
        checks = replacement_checks or {}
        response = cls(
            id=proposal.id,
            taxonomy_id=proposal.taxonomy_id,
            title=proposal.title,
            rationale=proposal.rationale,
            source=proposal.source,
            source_detail=proposal.source_detail,
            created_at=proposal.created_at,
            status=proposal.status,
            source_revision=SourceRevisionSchema.from_domain(proposal.source_revision),
            landed=LandingResponse.from_domain(proposal.landed),
            client_metadata=proposal.client_metadata,
            origin=ProposalOriginResponse.from_domain(proposal.origin),
            dataset_id=proposal.dataset_id,
            review_only=proposal.review_only,
            links=list(links),
            counts=[
                OperationCountResponse.from_domain(c) for c in count_operations(proposal.operations)
            ],
            operations=[
                _operation(
                    o,
                    o.id in stale_ids,
                    blockers.get(o.id),
                    checks.get(o.id),
                    (type_usage or {}).get(o.id),
                )
                for o in proposal.operations
            ],
        )
        mismatches = domain_range_mismatches or {}
        for operation, source in zip(response.operations, proposal.operations):
            operation.domain_range_mismatch = mismatches.get(operation.id)
            operation.no_passage = proposal.lacks_passage(source)
            found = (mapping_uses or {}).get(operation.id)
            if found:
                operation.mapping_in_use = MappingInUseResponse.from_domain(
                    found, proposal.taxonomy_id
                )
        flags = possible_duplicates or {}
        for operation in response.operations:
            operation.possible_duplicates = [
                PossibleDuplicateResponse.model_validate(d) for d in flags.get(operation.id, [])
            ]
        named = merged_titles or {}
        for operation in response.operations:
            operation.merged_titles = {
                i: named[i] for i in operation.fields.get("merged_ids") or [] if i in named
            }
        class_titles = bulk_class_titles or {}
        for operation in response.operations:
            if operation.bulk is not None:
                operation.bulk.class_title = class_titles.get(operation.bulk.class_id)
                if operation.bulk.to_class_id:
                    operation.bulk.to_class_title = class_titles.get(operation.bulk.to_class_id)
        titles = alternative_titles or {}
        for operation in response.operations:
            for alternative in operation.alternatives:
                alternative.title = titles.get(alternative.entity_id)
        if auto_apply_ids is not None:
            auto = set(auto_apply_ids)
            response.dry_run = True
            for operation in response.operations:
                operation.auto_apply = operation.id in auto
        return response


def proposal_summary(
    proposal: ChangeProposal,
    counts: list[OperationCount],
    links: Collection[ProposalLinkResponse] = (),
) -> ChangeProposalResponse:
    """
    A list's summary form of a proposal: everything but its operations, with their
    counts and its links to other proposals.
    """
    return ChangeProposalResponse(
        id=proposal.id,
        taxonomy_id=proposal.taxonomy_id,
        title=proposal.title,
        rationale=proposal.rationale,
        source=proposal.source,
        source_detail=proposal.source_detail,
        created_at=proposal.created_at,
        status=proposal.status,
        source_revision=SourceRevisionSchema.from_domain(proposal.source_revision),
        landed=LandingResponse.from_domain(proposal.landed),
        client_metadata=proposal.client_metadata,
        origin=ProposalOriginResponse.from_domain(proposal.origin),
        dataset_id=proposal.dataset_id,
        review_only=proposal.review_only,
        operations=[],
        counts=[OperationCountResponse.from_domain(c) for c in counts],
        links=list(links),
    )


def _operation(
    operation: ProposedOperation,
    stale: bool,
    blockers: Optional[DeleteBlockers],
    check: Optional[ReplacementCheck],
    usage: Optional[DeleteBlockers] = None,
) -> ProposedOperationResponse:
    response = ProposedOperationResponse.model_validate(operation)
    response.stale = stale
    if blockers is not None:
        response.blockers = DeleteBlockersResponse.model_validate(blockers)
    if check is not None:
        response.replacement_check = ReplacementCheckResponse.model_validate(check)
    if usage is not None:
        response.type_usage = DeleteBlockersResponse.model_validate(usage)
    response.reflection = _reflection(operation)
    advice = advice_from_evidence(operation.evidence)
    response.litmus = LitmusAdviceResponse.from_advice(advice) if advice is not None else None
    return response


def _reflection(operation: ProposedOperation) -> Optional[ReflectionResponse]:
    """The operation's reflection plan row; None (logged) when its evidence won't read."""
    try:
        view = reflection_view(operation.evidence)
        return ReflectionResponse.from_view(view) if view is not None else None
    except Exception:  # evidence is free-form JSON: never fail the proposal over it
        logger.warning(
            "Unreadable reflection evidence on operation %s", operation.id, exc_info=True
        )
        return None


class EntitySourceResponse(BaseModel):
    """One source passage behind an entity (provenance), written when a proposal applied."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    entity_id: str = Field(..., description="The individual, relationship or class")
    entity_kind: str = Field(..., description="individual, relationship or class")
    source_id: str = Field(
        ..., description="The source the passage is in (kept when the source is removed)"
    )
    proposal_id: str = Field(..., description="The proposal whose operation recorded it")
    op_seq: int = Field(..., description="That operation's seq")
    page: Optional[int] = Field(
        default=None, description="The passage's page, if the source has pages"
    )
    start: int = Field(..., description="The passage's start offset in the source's text")
    end: int = Field(..., description="The passage's end offset (exclusive)")
    quote: Optional[str] = Field(default=None, description="The passage's text")
    created_at: datetime


class OperationErrorResponse(BaseModel):
    """Why one proposed operation is invalid."""

    seq: Optional[int] = Field(
        default=None, description="The operation, or null for the whole proposal"
    )
    code: str = Field(
        ..., description="Stable code, e.g. target_not_found, unknown_ref, missing_field"
    )
    message: str = Field(..., description="What is wrong and how to fix it")


class ChangeProposalValidationDetail(BaseModel):
    """Every problem found with a proposal; nothing was stored."""

    message: str
    errors: list[OperationErrorResponse]


class ChangeProposalValidationErrorResponse(BaseModel):
    """422 body of POST /api/proposals."""

    detail: ChangeProposalValidationDetail


class RevertBlocker(BaseModel):
    """An entity outside the proposal that depends on one the proposal created."""

    kind: str = Field(..., description="What depends (e.g. relationship, individual)")
    dependent_id: str
    referenced_id: str = Field(..., description="The entity the proposal created")


class ChangeProposalRevertConflictDetail(BaseModel):
    """Why what a proposal applied can't be undone; nothing was changed."""

    message: str
    blocking: list[RevertBlocker] = Field(default_factory=list)


class ChangeProposalRevertConflictResponse(BaseModel):
    """409 body of withdrawing a proposal or reopening its operations."""

    detail: ChangeProposalRevertConflictDetail


# ==================== Gold ====================


class GoldDecisionResponse(BaseModel):
    """
    One reviewer or policy decision on a proposal operation: gold.

    A revert supersedes the proposal's applied decisions (superseded_at,
    superseded_by) rather than deleting them; its rejections still stand.
    """

    id: str
    operation_id: str
    proposal_id: str
    taxonomy_id: str
    seq: int
    kind: OperationKind
    op: OperationType
    decision: DecisionKind = Field(..., description="applied, rejected or applied_with_edits")
    decided_at: datetime
    decided_by: str = Field(
        ...,
        description="user, policy, an agent source, or unknown (decided before decisions "
        "were recorded)",
    )
    proposed: dict[str, Any] = Field(
        ...,
        description="The operation as proposed: seq, op, kind, target_id, ref, fields, base, "
        "rationale, notes, evidence, probability, scope, proposed_replacement_id",
    )
    applied_fields: Optional[dict[str, Any]] = Field(
        default=None,
        description="The fields finally applied (the edit, if edited); null when rejected",
    )
    result_entity_id: Optional[str] = None
    reason: Optional[str] = Field(default=None, description="Why (a reject note)")
    reason_code: Optional[RejectionReason] = Field(
        default=None, description="Why a reviewer rejected it, as a code; null otherwise"
    )
    review_ms: Optional[int] = Field(
        default=None,
        description="Milliseconds the reviewer spent on it, when the client measured it",
    )
    resolution: Optional[dict[str, Any]] = Field(
        default=None,
        description="An applied relationship-type delete's or retarget's in-use resolution",
    )
    chosen_alternative: Optional[dict[str, Any]] = Field(
        default=None, description="The alternative the reviewer chose, when there is one"
    )
    probability: Optional[float] = None
    model: Optional[str] = Field(
        default=None, description="The decision model that produced the probability, if one did"
    )
    origin: Optional[dict[str, Any]] = Field(
        default=None,
        description="The pipeline that made the proposal, as {pipeline_type, implementation_id, "
        "configuration_ref, configuration_version, digest, model}: which pipeline, which version "
        "of it and which model produced the operation this decides. Null for a proposal no "
        "pipeline run made and for decisions recorded before origins were kept",
    )
    superseded_at: Optional[datetime] = None
    superseded_by: Optional[str] = None
    annotations: Optional[dict[str, Any]] = Field(
        default=None,
        description="What the reviewer noted for gold: {tier?, also_defensible?: [class id], "
        "schema_change?: {claim_id, claim_key, text, intended_class?} (the reviewer claim that "
        "the schema needs to change, #2131)}; null when nothing was noted",
    )
    comparison: Optional[dict[str, Any]] = Field(
        default=None,
        description="Set when decided comparing two proposals of one source: "
        "{with_proposal_id, with_operation_id (the other copy, or null), verdict (kept, "
        "class_changed or not_element, from this operation's pipeline's view), sample (a "
        "checked agreement), bulk ({sample_size, sample_changed} when the rest was accepted, "
        "else null)}",
    )
    added: bool = Field(
        default=False,
        description="The operation was added by the reviewer (an element the extraction "
        "missed), not proposed",
    )

    @classmethod
    def from_domain(cls, decision: ProposalDecision) -> "GoldDecisionResponse":
        return cls(**vars(decision))


# ==================== Approval policy ====================


class AutoApplyRuleSchema(BaseModel):
    """Operations matching every key set here may apply as soon as they are proposed."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    op: Optional[OperationType] = Field(default=None, description="Only this operation type")
    kind: Optional[OperationKind] = Field(default=None, description="Only this kind of entity")
    class_: Optional[str] = Field(
        default=None,
        alias="class",
        description="Only entities typed by this class (id or identifier) or a subclass of "
        "it: an individual's classes (for a create, the class_ids it is given), an "
        "attribute's class, the class itself (for a class create, its proposed parent), or "
        "the classes of a relationship's source and target. Every class an entity is typed "
        "by must be covered, by a rule naming it or an ancestor, or by a rule with no class",
    )
    scope: Optional[ChangeScope] = Field(default=None, description="Only this scope")


class ApprovalPolicyRequest(BaseModel):
    """A taxonomy's approval policy; replaces the current one."""

    model_config = ConfigDict(extra="forbid")

    auto_apply: list[AutoApplyRuleSchema] = Field(
        default_factory=list,
        description="Operations the matching rules cover may auto-apply; breaking ones, "
        "deletes, taxonomy creates and anything outside this taxonomy never do",
    )
    min_probability: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="An operation also needs at least this probability. One that states no "
        "probability never auto-applies, whatever this minimum (0 included), from any "
        "source but a bundle import (pipelines included)",
    )

    def to_rules(self) -> dict[str, Any]:
        """The rules JSON the domain parses."""
        return self.model_dump(by_alias=True, exclude_none=True, mode="json")


class ApprovalPolicyResponse(BaseModel):
    """
    A taxonomy's approval policy; empty (nothing auto-applies) until one is set.

    A rule naming a class matches an operation on an entity typed by that class
    or any subclass of it: an individual (its current classes plus any it is
    given; for a create, its class_ids), an attribute (its class), a class (the
    class itself; for a create, its proposed parent, so a top-level class create
    matches only rules without a class) or a relationship (the classes of its
    source and of its target). Every class must be covered.
    """

    taxonomy_id: str
    auto_apply: list[AutoApplyRuleSchema]
    min_probability: float

    @classmethod
    def from_domain(cls, policy: ApprovalPolicy) -> "ApprovalPolicyResponse":
        rules = policy.to_rules()
        return cls(
            taxonomy_id=policy.taxonomy_id,
            auto_apply=[AutoApplyRuleSchema.model_validate(r) for r in rules["auto_apply"]],
            min_probability=rules["min_probability"],
        )


class RuleFixesResponse(BaseModel):
    """Where proposed rule fixes went (#1866)."""

    created: bool = Field(
        ...,
        description="True: a new proposal on the taxonomy; false: added to its open proposal",
    )
    proposal: ChangeProposalResponse
