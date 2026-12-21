"""
ProposalService: propose ontology changes, then apply, reject or revert them.

A proposal is validated as a whole when it is made (nothing is stored if any
operation is invalid) and decided per operation afterwards. Applying runs the
chosen operations in seq order through OntologyService with the proposal's id
as the batch run id, so every change event they produce is tagged with it and
reverting the run undoes the proposal. Applies are not atomic: each operation
records its own outcome, and revert is the recovery path. One operation that
takes several steps (a relationship-type delete resolved by moving or deleting
the relationships using it) runs them in one transaction.

Values in an operation's `fields` and `base` use the JSON encoding of entity
snapshots (`domain.ontology.snapshots`): enums as their value, external
references as dicts. A field value "$name" in an id field points at the entity
an earlier create in the same proposal makes (its `ref` is "name").

An individual's attribute values are `data_properties`: attribute identifier
-> value. On a create they are its values; on an update, the values to set,
null removing one, others kept. Each must be an attribute of the individual's
classes (theirs or inherited from a parent class) and fit its datatype and
allowed values. A value for an attribute of a class the proposal itself
creates ("$ref") is checked when applied. Setting a value that wasn't there is
additive; changing or removing one is editorial, or breaking for a required
attribute.
"""

from __future__ import annotations

import copy
import json
import logging
import threading
from contextlib import ExitStack, nullcontext
from dataclasses import dataclass, replace
from dataclasses import field as dataclass_field
from dataclasses import fields as dataclass_fields
from dataclasses import replace as replace_fields
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Callable, Collection, Iterable, Mapping, Sequence
from uuid import uuid4

from domain.interchange.services import get_current_batch_run_id, set_batch_run_context
from domain.litmus.exceptions import LitmusError
from domain.litmus.value_objects import AttachedKind, LitmusState
from domain.mapping.entities import Mapping as RuleMapping
from domain.mapping.exceptions import (
    InvalidMappingRuleError,
    MappingError,
    MappingNotFoundError,
)
from domain.mapping.effect import RuleEffect
from domain.mapping.fixes import Replacement, SuggestedFix, suggest_fixes
from domain.mapping.in_use import FixElsewhere, MappingUse, refusal as mapping_refusal
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import Curation, EntityKind, RuleReference
from domain.ontology.attribute_values import attribute_value_problem, attributes_of_classes
from domain.ontology.datasets import resolve_dataset_id
from domain.ontology.entities import (
    PREDICATE_CHARACTERISTICS,
    Class,
    Predicate,
    PropertyDefinition,
    validate_relationship_attributes,
)
from domain.ontology.events import GraphInvalidated
from domain.ontology.exceptions import (
    DatasetMismatchError,
    DatasetRequiredError,
    DomainRangeMismatchError,
    EntityNotFoundError,
    OntologyError,
)
from domain.ontology.relationship_fit import RelationshipFit
from domain.ontology.snapshots import decode_field, entity_snapshot
from domain.ontology.value_objects import (
    STRUCTURE_FIELDS,
    DataPropertyValue,
    DataType,
    SourceRevision,
    normalize_distinguish_from,
    validate_identifier,
    validate_predicate_identifier,
)
from domain.versioning import bulk as bulk_filters
from domain.versioning.approval_policy import auto_apply_ids
from domain.versioning.claim_refs import EntityRefResolver
from domain.versioning.claims import (
    Claim,
    ClaimService,
    NoteSource,
    decision_note_ref,
    schema_change_key,
)
from domain.versioning.exceptions import (
    ChangeProposalNotFoundError,
    ChangeProposalStateError,
    OperationError,
    ProposalValidationError,
)
from domain.versioning.gold import (
    ANNOTATION_KEYS,
    ANNOTATION_TIERS,
    DECIDED_BY_POLICY,
    DECIDED_BY_USER,
    SCHEMA_CHANGE,
    DecisionFilter,
    DecisionKind,
    ProposalDecision,
    SchemaChange,
    by_operation,
    decision_of,
    proposed_snapshot,
)
from domain.versioning.in_use import (
    ChainLink,
    ClassEnd,
    DeleteBlockers,
    InUseInspector,
    PairMatch,
    ReplacementCheck,
    compare_pair,
    moved_ends,
    reverses,
)
from domain.versioning.proposals import (
    MAX_OPERATIONS,
    ORIGIN,
    TYPE_KEY_FIELDS,
    AlternativeKind,
    BulkDraft,
    ChangeProposal,
    ChangeScope,
    CopyDecision,
    CopyOutcome,
    CopyResult,
    InUseResolution,
    Landing,
    OperationCount,
    OperationDraft,
    OperationKind,
    OperationRef,
    OperationStatus,
    OperationType,
    PossibleDuplicate,
    ProposalFilter,
    ProposalLink,
    ProposalLinkKind,
    ProposalOrigin,
    ProposalSource,
    ProposalStatus,
    ProposedOperation,
    RejectionReason,
    ResolutionStrategy,
    ResolvedEdge,
    SchemaChangeAction,
    TypeChange,
    classify_scope,
    id_prefix_of,
)
from domain.versioning.provenance import (
    SOURCE_ID,
    EntitySource,
    entity_sources,
    evidence_problem,
)
from domain.versioning.reversal import plan_reversal
from domain.versioning.rule_replacements import replacements_for, rule_effect
from domain.versioning.value_objects import ChangeOperation
from domain.versioning.text_edits import (
    TEXT_EDIT_FIELDS,
    TextEditError,
    apply_text_edits,
    parse_text_edits,
)

if TYPE_CHECKING:
    from domain.extraction.ports import SourceRepository
    from domain.litmus.services import LitmusService
    from domain.mapping.services import MappingService
    from domain.ontology.entities import AttributeDefinition
    from domain.ontology.ports import OntologyRepository
    from domain.ontology.services import OntologyService
    from domain.ports import EventPublisher, TransactionScope
    from domain.versioning.ports import (
        ApprovalPolicyRepository,
        ChangeProposalRepository,
        ChangeRepository,
        ClaimRepository,
        EntitySourceRepository,
        PossibleDuplicateFinder,
    )
    from domain.versioning.revert_service import RevertResult, RevertService

_logger = logging.getLogger(__name__)

# Reason codes an applied operation can fail with; stored as "<code>: <detail>".
TARGET_CHANGED = "target_changed"
TARGET_MISSING = "target_missing"
TARGET_EXISTS = "target_exists"
UNRESOLVED_REF = "unresolved_ref"
APPLY_ERROR = "error"
INVALID_EDIT = "invalid_edit"
INVALID_EVIDENCE = "invalid_evidence"
UNRESOLVABLE = "unresolvable"
DOMAIN_RANGE_MISMATCH = "domain_range_mismatch"
# A delete, or an allowed-value removal, that a mapping rule names (#1753)
MAPPING_IN_USE = "mapping_in_use"
# A rule fix proposed on the owning taxonomy that isn't one (#1866)
RULE_FIX_INVALID = "rule_fix_invalid"
# Several proposals are open on the owning taxonomy: the caller says which one a rule fix joins
RULE_FIX_CHOOSE_PROPOSAL = "rule_fix_choose_proposal"

REVERTED_REASON = "proposal reverted"
# Why an operation is withdrawn (#1624): its proposer removed it, or withdrew the proposal
REMOVED_REASON = "removed by its proposer"
WITHDRAWN_REASON = "proposal withdrawn by its proposer"
# Why a split's parts and carried relationships are withdrawn when it is undone (#1679)
UNSPLIT_REASON = "split undone"
# The largest review time a decision stores (a 32-bit signed integer, ~24 days)
MAX_REVIEW_MS = 2**31 - 1
# What a reviewer's edit of an individual create may set
_INDIVIDUAL_EDIT_FIELDS = frozenset({"title", "class_ids", "data_properties"})
# What a reviewer's edit of an individual update may set (#2194)
_INDIVIDUAL_UPDATE_EDIT_FIELDS = frozenset({"data_properties"})
# What a reviewer's edit of a relationship create may set: its type and its ends
_RELATIONSHIP_EDIT_FIELDS = frozenset({"property_definition_id", "source_id", "target_id"})

_REF_PREFIX = "$"
# A relationship's end fields
_ENDS = ("source_id", "target_id")
# Marks a predicate an earlier delete or rename of the proposal retires (see _check_predicate_op)
_RETIRED = "<retired>"

# A proposal's title is a short summary; its rationale may run to a few pages.
MAX_TITLE_CHARS = 500
MAX_RATIONALE_CHARS = 8000
# Operation seq values fit SQLite's integer column with room to spare.
MAX_SEQ = 1_000_000
# Snapshot fields that change on every write; a delete's staleness ignores them.
_VOLATILE_FIELDS = frozenset({"last_modified", "version"})

K = OperationKind

# The entity type a change event (and the revert service) names a kind by
_ENTITY_TYPES: dict[OperationKind, str] = {
    K.TAXONOMY: "taxonomy",
    K.SCHEME: "concept_scheme",
    K.CLASS: "class",
    K.PROPERTY: "property_definition",
    K.ATTRIBUTE: "attribute_definition",
    K.PREDICATE: "predicate",
    K.INDIVIDUAL: "individual",
    K.RELATIONSHIP: "relationship",
    K.MAPPING: "mapping",
    K.MAPPING_RULE: "mapping_rule",
    K.LITMUS_TEST: "litmus_test",
    K.LITMUS_ATTACHMENT: "litmus_attachment",
    K.LITMUS_EXAMPLE: "litmus_example",
}

# The litmus kinds (domain.litmus, #1993)
_LITMUS_KINDS = frozenset({K.LITMUS_TEST, K.LITMUS_ATTACHMENT, K.LITMUS_EXAMPLE})
# The operation kind of each kind of node a litmus test can sit on, for "$ref" ids
_ATTACHED_REF_KINDS: dict[AttachedKind, OperationKind] = {
    AttachedKind.CLASS: K.CLASS,
    AttachedKind.PREDICATE: K.PREDICATE,
    AttachedKind.INDIVIDUAL: K.INDIVIDUAL,
    AttachedKind.RELATIONSHIP: K.RELATIONSHIP,
}

# Fields that follow another entity rather than being set on this one: a class's
# taxonomy_id follows its scheme's. Staleness ignores them.
# A mapping rule's position moves as rules are added, moved and deleted around it.
_DERIVED_FIELDS: dict[OperationKind, frozenset[str]] = {
    K.CLASS: frozenset({"taxonomy_id"}),
    K.MAPPING_RULE: frozenset({"position"}),
}

# A class's operational definition (see Class): wording, set and cleared like
# its description.
CLASS_DEFINITION_FIELDS = frozenset({"distinguish_from", "evidence_signals", "standard_reference"})

# The JSON type each settable field must have (None is checked separately).
_TEXT_FIELDS = frozenset(
    {
        "title",
        "standard_reference",
        "description",
        "color",
        "identifier",
        "vision",
        "canonical_predicate",
        # A predicate's inverse verb
        "inverse",
        "datatype",
        "default_value",
        # A mapping rule's kind (domain.mapping.value_objects.RuleKind)
        "kind",
        # A litmus test, its attachments and examples (domain.litmus)
        "question",
        "state",
        "entity_kind",
        "polarity",
        "snippet",
        "reason",
        "origin",
    }
)
_BOOL_FIELDS = frozenset(
    {
        "is_required",
        "is_relevant",
        "derived",
        "hierarchy",
        *PREDICATE_CHARACTERISTICS,
        # A litmus example's answer: true for yes
        "expected_answer",
    }
)
_INT_FIELDS = frozenset(
    {"sort_order", "min_per_source", "max_per_source", "max_per_target", "position"}
)
# JSON objects: a mapping rule's params and curation, a mapping's settings
_OBJECT_FIELDS = frozenset({"params", "curation", "settings"})
# A relationship type's structure (see PropertyDefinition)
_STRUCTURE_FIELDS = frozenset(STRUCTURE_FIELDS)
_TEXT_LIST_FIELDS = frozenset(
    {"allowed_values", "class_ids", "evidence_signals", "alternative_labels", "merged_ids"}
)
# An individual's attribute values: identifier -> value (see the module docstring).
DATA_FIELD = "data_properties"
# The operation kinds that act on a dataset's data.
_DATA_KINDS = frozenset({"individual", "relationship"})
# The kinds whose applied operations record their source passages (provenance).
_PROVENANCE_KINDS = frozenset({K.INDIVIDUAL, K.RELATIONSHIP, K.CLASS})
# An alternative's keys; similarity is optional.
_ALTERNATIVE_KEYS = frozenset({"kind", "entity_id", "similarity"})
_JSON_VALUE_TYPES = (str, int, float, bool, list, dict, type(None))
# The type hint a stored value carries, as the domain's examples write it
# (xsd for scalars; rdf:JSON, RDF 1.1's JSON literal, for arrays and objects).
_DATATYPE_HINTS: dict[DataType, str] = {
    DataType.STRING: "xsd:string",
    DataType.INTEGER: "xsd:integer",
    DataType.NUMBER: "xsd:decimal",
    DataType.DATE: "xsd:date",
    DataType.BOOLEAN: "xsd:boolean",
    DataType.ARRAY: "rdf:JSON",
    DataType.OBJECT: "rdf:JSON",
}

# The kinds whose delete may name a replacement, and what to call them.
_REPLACEABLE: dict[OperationKind, str] = {
    K.PROPERTY: "relationship type",
    K.CLASS: "class",
    K.PREDICATE: "predicate",
}

# Id fields and the kinds of entity they may point at.
ID_FIELDS: dict[str, tuple[OperationKind, ...]] = {
    "taxonomy_id": (K.TAXONOMY,),
    "concept_scheme_id": (K.SCHEME,),
    "parent_class_id": (K.CLASS,),
    "class_id": (K.CLASS,),
    "class_ids": (K.CLASS,),
    "domain_class_id": (K.CLASS,),
    "range_class_id": (K.CLASS,),
    "property_definition_id": (K.PROPERTY,),
    "source_id": (K.CLASS, K.INDIVIDUAL),
    "target_id": (K.CLASS, K.INDIVIDUAL),
    "target_taxonomy_id": (K.TAXONOMY,),
    "mapping_id": (K.MAPPING,),
    "test_id": (K.LITMUS_TEST,),
    # A litmus attachment's entity; _check_attached_entity checks it is the kind named
    "entity_id": (K.CLASS, K.PREDICATE, K.INDIVIDUAL, K.RELATIONSHIP),
    # The individuals a merge folds into its target
    "merged_ids": (K.INDIVIDUAL,),
}

# The operation kind of each entity kind a mapping rule names, for "$ref" ids
_RULE_REF_KINDS: dict[EntityKind, OperationKind] = {
    EntityKind.CLASS: K.CLASS,
    EntityKind.PREDICATE: K.PREDICATE,
    EntityKind.PROPERTY: K.PROPERTY,
    EntityKind.ATTRIBUTE: K.ATTRIBUTE,
}


# The most open proposals the rules-at-risk read looks through (#1868)
MAX_AT_RISK_PROPOSALS = 500


@dataclass(frozen=True)
class RuleAtRisk:
    """
    A mapping rule (or a mapping's settings) that an undecided operation of an
    open proposal would orphan if it applied (#1868).

    Attributes:
        proposal: The open proposal, without its operations
        operation: Its pending or failed operation that removes what the rule names
        use: Where the rule names it; fixed_by_seq is set when another
            operation of that proposal already stops the rule naming it, else
            it carries the suggested fixes
    """

    proposal: ChangeProposal
    operation: ProposedOperation
    use: MappingUse


@dataclass(frozen=True)
class OperationFields:
    """What an operation on one kind of entity may set."""

    create: frozenset[str]
    required: frozenset[str]
    update: frozenset[str] = frozenset()
    # Update fields that accept None, meaning "clear it"
    clearable: frozenset[str] = frozenset()


OPERATION_FIELDS: dict[OperationKind, OperationFields] = {
    K.TAXONOMY: OperationFields(
        create=frozenset({"title", "description", "color", "identifier", "vision"}),
        required=frozenset({"title"}),
        update=frozenset({"title", "description", "color", "vision", "external_references"}),
        clearable=frozenset({"description", "color", "vision"}),
    ),
    K.SCHEME: OperationFields(
        create=frozenset({"taxonomy_id", "title", "description", "color", "identifier"}),
        required=frozenset({"taxonomy_id", "title"}),
        update=frozenset({"title", "description", "color"}),
        clearable=frozenset({"description", "color"}),
    ),
    K.CLASS: OperationFields(
        create=frozenset(
            {
                "concept_scheme_id",
                "title",
                "description",
                "color",
                "parent_class_id",
                "identifier",
                "external_references",
                "derived",
                *CLASS_DEFINITION_FIELDS,
            }
        ),
        required=frozenset({"concept_scheme_id", "title"}),
        # An identifier update renames the class in place (a bundle rename, #1893)
        update=frozenset(
            {"identifier", "title", "description", "color", "external_references", "derived"}
            | CLASS_DEFINITION_FIELDS
        ),
        clearable=frozenset({"description", "color"} | CLASS_DEFINITION_FIELDS),
    ),
    K.PROPERTY: OperationFields(
        create=frozenset(
            {
                "identifier",
                "title",
                "description",
                "canonical_predicate",
                "domain_class_id",
                "range_class_id",
                "external_references",
                "derived",
                *_STRUCTURE_FIELDS,
            }
        ),
        required=frozenset({"identifier", "title"}),
        update=frozenset(
            {
                "identifier",
                "title",
                "description",
                "canonical_predicate",
                "is_relevant",
                "domain_class_id",
                "range_class_id",
                "external_references",
                "derived",
                *_STRUCTURE_FIELDS,
            }
        ),
        clearable=frozenset(
            {
                "description",
                "is_relevant",
                "domain_class_id",
                "range_class_id",
                "max_per_source",
                "max_per_target",
            }
        ),
    ),
    # An attribute is on a class (class_id) or a relationship type
    # (property_definition_id: an edge attribute); a create gives exactly one.
    K.ATTRIBUTE: OperationFields(
        create=frozenset(
            {
                "class_id",
                "property_definition_id",
                "identifier",
                "title",
                "datatype",
                "description",
                "is_required",
                "allowed_values",
                "default_value",
                "sort_order",
                "external_references",
            }
        ),
        required=frozenset({"identifier", "title", "datatype"}),
        # An identifier update renames it in place; its stored values follow
        update=frozenset(
            {
                "identifier",
                "title",
                "description",
                "datatype",
                "is_required",
                "allowed_values",
                "default_value",
                "sort_order",
                "external_references",
            }
        ),
        clearable=frozenset({"description", "allowed_values", "default_value"}),
    ),
    # A predicate is created in the proposal's taxonomy; an identifier update
    # renames it in place, and the relationship types using it keep it.
    K.PREDICATE: OperationFields(
        create=frozenset(
            {"identifier", "title", "description", "external_references", "inverse"}
            | set(PREDICATE_CHARACTERISTICS)
        ),
        required=frozenset({"identifier"}),
        update=frozenset(
            {"identifier", "title", "description", "external_references", "inverse"}
            | set(PREDICATE_CHARACTERISTICS)
        ),
        clearable=frozenset({"description", "inverse"}),
    ),
    K.INDIVIDUAL: OperationFields(
        create=frozenset({"class_ids", "title", "description", "external_references", DATA_FIELD}),
        required=frozenset({"class_ids", "title"}),
        update=frozenset(
            {
                "title",
                "description",
                "external_references",
                "alternative_labels",
                "class_ids",
                DATA_FIELD,
            }
        ),
        clearable=frozenset({"description"}),
    ),
    K.RELATIONSHIP: OperationFields(
        create=frozenset({"source_id", "target_id", "property_definition_id", "attributes"}),
        required=frozenset({"source_id", "target_id", "property_definition_id"}),
        update=frozenset({"attributes"}),
    ),
    # A mapping's source taxonomy is the proposal's (domain.mapping, #1752)
    K.MAPPING: OperationFields(
        create=frozenset({"identifier", "title", "description", "target_taxonomy_id", "settings"}),
        required=frozenset({"identifier", "title", "target_taxonomy_id"}),
        update=frozenset({"title", "description", "settings"}),
        clearable=frozenset({"description"}),
    ),
    # A rule's kind is fixed (a new kind is a delete and a create); a move
    # changes its position among the rules of its kind
    K.MAPPING_RULE: OperationFields(
        create=frozenset(
            {"mapping_id", "kind", "params", "position", "identifier", "description", "curation"}
        ),
        required=frozenset({"mapping_id", "kind", "params"}),
        update=frozenset({"params", "identifier", "description", "curation"}),
        clearable=frozenset({"identifier", "description", "curation"}),
    ),
    # A litmus test is in the proposal's taxonomy's library (domain.litmus,
    # #1993). It starts as a draft; an update can make it draft or retired,
    # never kept (only measuring it does)
    K.LITMUS_TEST: OperationFields(
        create=frozenset({"identifier", "question"}),
        required=frozenset({"identifier", "question"}),
        update=frozenset({"identifier", "question", "state"}),
    ),
    # Where a test sits; to move it, delete it and attach again
    K.LITMUS_ATTACHMENT: OperationFields(
        create=frozenset({"test_id", "entity_kind", "entity_id", "polarity"}),
        required=frozenset({"test_id", "entity_kind", "entity_id", "polarity"}),
        update=frozenset({"polarity"}),
    ),
    K.LITMUS_EXAMPLE: OperationFields(
        create=frozenset({"test_id", "snippet", "expected_answer", "reason", "origin"}),
        required=frozenset({"test_id", "snippet", "expected_answer", "reason"}),
        update=frozenset({"snippet", "expected_answer", "reason", "origin"}),
    ),
}


# The kinds a mapping rule names, whose delete would orphan it (#1753)
_MAPPED_KINDS = frozenset({K.CLASS, K.PREDICATE, K.PROPERTY, K.ATTRIBUTE})


def _stops_naming(
    operation: ProposedOperation, use: MappingUse, removed: Collection[str] | None
) -> bool:
    """
    Whether an operation, once applied, leaves the rule (or settings) of a use
    no longer naming its entity: it deletes the rule or its mapping, or updates
    its params (settings) so they don't name it, or not with the removed values.
    """
    if operation.op not in (OperationType.UPDATE, OperationType.DELETE):
        return False
    if operation.kind is K.MAPPING and operation.target_id == use.mapping_id:
        if operation.op is OperationType.DELETE:
            return True
        return use.rule_id is None and _names_no_more(
            lambda: check_settings(operation.fields["settings"])[1], use, removed
        )
    if operation.kind is K.MAPPING_RULE and use.rule_id and operation.target_id == use.rule_id:
        if operation.op is OperationType.DELETE:
            return True
        rule = operation.fields.get("params")
        return rule is not None and _names_no_more(
            lambda: check_params(use.rule_kind, rule)[1],  # type: ignore[arg-type]
            use,
            removed,
        )
    return False


def _names_no_more(
    read_refs: Callable[[], list[RuleReference]],
    use: MappingUse,
    removed: Collection[str] | None,
) -> bool:
    """Whether the references an update gives still name the entity (with a removed value)."""
    try:
        refs = read_refs()
    except (InvalidMappingRuleError, KeyError, TypeError):
        return False
    return not any(
        r.entity_id == use.entity_id and (not removed or set(r.values) & set(removed)) for r in refs
    )


def _free_seq(taken: Collection[int], after: int, before: int) -> int:
    """
    The highest free seq between after and before (exclusive), so a fix applies
    ahead of the change it unblocks; else the next free seq after every taken one.
    """
    for seq in range(before - 1, max(after, -1), -1):
        if seq not in taken:
            return seq
    return max([*taken, after]) + 1


@dataclass
class _LitmusPlan:
    """What a proposal's earlier litmus operations add, as its checks go."""

    # Identifiers of the tests it creates, and (test, entity) pairs it attaches
    identifiers: set[str] = dataclass_field(default_factory=set)
    attached: set[tuple[str, str]] = dataclass_field(default_factory=set)


@dataclass
class _MappingPlan:
    """What a proposal's earlier mapping operations add, as its checks go."""

    # Mappings the proposal creates: {ref: target taxonomy id}
    targets: dict[str, str] = dataclass_field(default_factory=dict)
    # Identifiers claimed: ("mapping", taxonomy, identifier) or ("rule", mapping, identifier)
    identifiers: set[tuple[str, str, str]] = dataclass_field(default_factory=set)

    def claim(self, key: tuple[str, str, str], message: str) -> None:
        if key in self.identifiers:
            raise _Invalid("duplicate", message)
        self.identifiers.add(key)


class _Invalid(Exception):
    """One validation problem with one operation."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class _ApplyFailed(Exception):
    """An operation can't be applied; becomes its FAILED status and reason."""

    def __init__(self, code: str, detail: str):
        self.reason = f"{code}: {detail}"
        super().__init__(self.reason)


def _is_seq(value: Any) -> bool:
    """Whether a draft's seq is a whole number (bool is not one)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_ref(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(_REF_PREFIX) and len(value) > 1


def _refs_named(operation: ProposedOperation) -> set[str]:
    """Every "$ref" an operation names, in its target or anywhere in its fields."""
    found: set[str] = set()

    def walk(value: Any) -> None:
        if _is_ref(value):
            found.add(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)

    walk(operation.target_id)
    walk(operation.fields)
    return found


def _refuse_closed(proposal: ChangeProposal) -> None:
    """
    A reverted, withdrawn or reversed proposal takes no more decisions: nothing
    is applied, rejected, added or reopened in it (#1624, #1667).
    """
    if proposal.status in (
        ProposalStatus.REVERTED,
        ProposalStatus.WITHDRAWN,
        ProposalStatus.REVERSED,
    ):
        raise ChangeProposalStateError(f"Change proposal {proposal.id} is {proposal.status.value}")


def _refuse_amended_since(
    chosen: Sequence[ProposedOperation], seen: Mapping[str, datetime | None] | None
) -> None:
    """Refuse an operation amended since the reviewer read it (the amended_at they saw)."""
    changed = [
        o.seq for o in chosen if seen is not None and o.id in seen and seen[o.id] != o.amended_at
    ]
    if changed:
        raise ChangeProposalStateError(
            f"seq {changed} changed since you read them: their proposer amended them."
            " Read them again before deciding"
        )


def _claim_ids(value: Any) -> list[str]:
    """The claim ids an operation names, each once, in the order given."""
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise ValueError("resolves_claim_ids must be a list of claim ids")
    return list(dict.fromkeys(item.strip() for item in value))


def _text(value: Any) -> str | None:
    """A field value as the text anchored edits apply to (None when it isn't text)."""
    return value if isinstance(value, str) else None


def _version_of(operation: ProposedOperation, replaced_at: datetime) -> dict[str, Any]:
    """An operation's proposer-set fields, as an amendment keeps the version it replaced."""
    return {
        "op": operation.op.value,
        "kind": operation.kind.value,
        "target_id": operation.target_id,
        "ref": operation.ref,
        "fields": operation.fields,
        "base": operation.base,
        "rationale": operation.rationale,
        "notes": operation.notes,
        "evidence": operation.evidence,
        "probability": operation.probability,
        "scope": operation.scope.value,
        "replacement": operation.proposed_replacement_id,
        "alternatives": operation.alternatives,
        "text_edits": operation.text_edits,
        "resolves_claim_ids": operation.resolves_claim_ids,
        "amended_at": replaced_at.isoformat(),
    }


def _uses_ref(operation: ProposedOperation, ref: str) -> bool:
    """Whether the operation names "$<ref>" in its fields (at any depth) or as its replacement."""
    name = f"{_REF_PREFIX}{ref}"

    def names(value: Any) -> bool:
        if isinstance(value, dict):
            return any(names(v) for v in value.values())
        if isinstance(value, (list, tuple)):
            return any(names(v) for v in value)
        return value == name

    return (
        names(operation.fields)
        or operation.proposed_replacement_id == name
        or operation.target_id == name
    )


def _alternatives(raw: Any) -> list[dict[str, Any]]:
    """
    An operation's near matches, checked for shape: a list of {"kind":
    "existing", "entity_id": text, "similarity": a number from 0 to 1, or
    omitted}, each entity named once.

    Raises:
        ValueError: If one isn't
    """
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("alternatives must be a list")
    found: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict) or not set(item) <= _ALTERNATIVE_KEYS:
            raise ValueError(
                'each alternative must be {"kind": "existing", "entity_id", "similarity"},'
                f" not {item!r}"
            )
        if item.get("kind") != AlternativeKind.EXISTING.value:
            raise ValueError(f'an alternative\'s kind must be "existing", not {item.get("kind")!r}')
        entity_id = item.get("entity_id")
        if not isinstance(entity_id, str) or not entity_id:
            raise ValueError(f"an alternative needs an entity_id, not {entity_id!r}")
        similarity = item.get("similarity")
        if similarity is not None and (
            isinstance(similarity, bool)
            or not isinstance(similarity, (int, float))
            or not 0.0 <= similarity <= 1.0
        ):
            raise ValueError(f"an alternative's similarity must be 0 to 1, not {similarity!r}")
        if any(a["entity_id"] == entity_id for a in found):
            raise ValueError(f"alternative {entity_id} is listed twice")
        found.append(
            {
                "kind": AlternativeKind.EXISTING.value,
                "entity_id": entity_id,
                "similarity": similarity,
            }
        )
    return found


def _raising(error: Exception) -> Callable[[], str]:
    """An operation's apply that fails with this error before changing anything."""

    def run() -> str:
        raise error

    return run


def _is_existing(alternative: Mapping[str, Any]) -> bool:
    """Whether a chosen alternative picks an existing individual (a near match)."""
    return alternative.get("kind") == AlternativeKind.EXISTING.value


def _data_values(snapshot_values: Any) -> dict[str, Any]:
    """An individual's snapshot data_properties as identifier -> value."""
    return {item["property_identifier"]: item["value"] for item in snapshot_values or []}


def _has_field_type(name: str, value: Any) -> bool:
    """Whether a (non-None) field value has the JSON type its field takes."""
    if name in _TEXT_LIST_FIELDS:
        return isinstance(value, list) and all(isinstance(item, str) for item in value)
    if name in _TEXT_FIELDS or name in ID_FIELDS:
        return isinstance(value, str)
    if name in _BOOL_FIELDS:
        return isinstance(value, bool)
    if name in _INT_FIELDS:
        return isinstance(value, int) and not isinstance(value, bool)
    if name in _OBJECT_FIELDS:
        return isinstance(value, dict)
    if name == "external_references":
        return isinstance(value, list) and all(isinstance(item, dict) for item in value)
    if name == "distinguish_from":
        return isinstance(value, list) and all(
            isinstance(item, dict)
            and isinstance(item.get("class_id"), str)
            and isinstance(item.get("when"), str)
            for item in value
        )
    if name == DATA_FIELD:
        return isinstance(value, dict) and all(
            isinstance(key, str) and key and isinstance(item, _JSON_VALUE_TYPES)
            for key, item in value.items()
        )
    if name == "attributes":
        try:
            validate_relationship_attributes(value)
        except ValueError:
            return False
        return True
    return True


def latest_decisions(
    proposals: ChangeProposalRepository, proposal_id: str
) -> dict[str, ProposalDecision]:
    """A proposal's operations' latest decisions, superseded or not, by operation id."""
    return by_operation(
        proposals.list_decisions(DecisionFilter(proposal_id=proposal_id, include_superseded=True))
    )


# Said when a short id finds no single proposal
_FULL_ID_HINT = "pass the full id (list_proposals has them)"
# A short id is matched among this many proposals of the list search
MAX_PREFIX_CANDIDATES = 50


class ProposalService:
    """Propose, apply, reject and revert change proposals."""

    def __init__(
        self,
        proposals: ChangeProposalRepository,
        ontology_service: OntologyService,
        ontology_repo: OntologyRepository,
        revert_service: RevertService,
        approval_policies: ApprovalPolicyRepository | None = None,
        transaction_scope: TransactionScope | None = None,
        event_publisher: EventPublisher | None = None,
        entity_sources: EntitySourceRepository | None = None,
        source_repo: SourceRepository | None = None,
        mapping_service: MappingService | None = None,
        litmus_service: LitmusService | None = None,
        claims: ClaimRepository | None = None,
        duplicates: PossibleDuplicateFinder | None = None,
        changes: ChangeRepository | None = None,
    ) -> None:
        """
        Args:
            proposals: Stores proposals and operation outcomes
            ontology_service: The write path for every change an operation makes
            ontology_repo: Reads targets for validation, base capture and staleness
            revert_service: Undoes everything applied under a proposal's run id
            approval_policies: Taxonomies' approval policies; without them
                nothing auto-applies
            transaction_scope: Makes an operation of several steps (a resolved
                relationship-type delete) atomic; without one, a step failing
                keeps the steps before it
            event_publisher: Invalidates the graphs a multi-step operation
                touched once its transaction commits (the steps' own
                invalidations run before the commit, so a rebuild could cache
                the old graph)
            entity_sources: Where applied operations record their source
                passages (see `domain.versioning.provenance`); without it none
                are recorded
            source_repo: Reads a source's text, to check that a passage a
                reviewer adds quotes it at its offsets; without it only the
                passage's shape is checked
            mapping_service: The write path for mappings and their rules
                (#1752); without it mapping operations are refused
            litmus_service: The write path for litmus tests, their attachments
                and examples (#1993); without it litmus operations are refused
            claims: Reads the taxonomy's claims, to check that the ones an
                operation says it resolves (#2022) are claims of the proposal's
                taxonomy; without it an operation can't name claims
            duplicates: Finds what a pending individual create may duplicate in
                its dataset as it is now (#2067); without it nothing is flagged
        """
        self._proposals = proposals
        self._ontology = ontology_service
        self._repo = ontology_repo
        self._revert = revert_service
        self._policies = approval_policies
        self._transaction_scope = transaction_scope
        self._event_publisher = event_publisher
        self._sources = entity_sources
        self._source_repo = source_repo
        self._mappings = mapping_service
        self._litmus = litmus_service
        self._claims = claims
        # Records a reviewer's schema-change claim (#2131)
        self._claim_service = ClaimService(claims, ontology_repo) if claims is not None else None
        self._duplicates = duplicates
        self._changes = changes
        # One lock per proposal: a desktop app runs one process, so two requests
        # deciding on the same proposal are serialized here.
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()
        # What every proposal this service makes records in its client_metadata
        self._recorded_metadata: dict[str, Any] = {}

    def recording(self, metadata: Mapping[str, Any]) -> ProposalService:
        """
        This service as one proposer sees it: every proposal it makes records
        `metadata` in its client_metadata, over any entry of the same name the
        proposer gives. A pipeline run's proposals record their origin this way
        (`ChangeProposal.origin`), whichever implementation makes them.
        Everything else is shared with this service: its stores, policies and
        per-proposal locks.
        """
        view = copy.copy(self)
        view._recorded_metadata = {**self._recorded_metadata, **metadata}
        return view

    # ------------------------------------------------------------------ propose

    def propose(
        self,
        taxonomy_id: str,
        title: str,
        operations: Sequence[OperationDraft],
        source: ProposalSource,
        rationale: str | None = None,
        source_detail: str | None = None,
        dry_run: bool = False,
        source_revision: SourceRevision | None = None,
        client_metadata: Mapping[str, Any] | None = None,
        dataset_id: str | None = None,
        review_only: bool = False,
        supersedes: Sequence[str] = (),
        bulk: Sequence[BulkDraft] = (),
    ) -> ChangeProposal:
        """
        Validate and store a proposal; every operation starts pending.

        Each operation is checked against the current graph: its target exists,
        its fields are ones it may set, a create has its required fields, id
        fields point at existing entities of the right kind or at the ref of an
        earlier create, and no two operations touch the same field of the same
        target (or a target another operation deletes). Scope is computed and
        `base` captured from the target's current values (its whole snapshot
        for a delete).

        Operations the taxonomy's approval policy allows are then applied at
        once, under the proposal's run (see `domain.versioning.approval_policy`).

        Args:
            dry_run: Validate only: return the proposal, scopes and bases filled
                in, without storing or applying anything
            source_revision: The revision of the taxonomy's external source the
                proposal was drafted against; without one, the revision the
                taxonomy was last imported at, if it records one
            client_metadata: Kept on the proposal for the proposing client
                (see ChangeProposal.client_metadata). A source_id in it must
                be a source of the taxonomy (checked when the service can read
                sources), and an origin must be a ProposalOrigin; what the
                service records itself (`recording`) wins on clashing keys
            dataset_id: The dataset its individual and relationship operations
                are in; may be omitted while the taxonomy has at most one.
                Every individual an operation references must be in it.
            review_only: Keep the approval policy off it: a person decides
                every operation (e.g. a benchmark gold check, #1628)
            supersedes: Open proposals on the same taxonomy this one replaces:
                once it is stored each is withdrawn (`withdraw`), linked to it
                as superseded (#1624)
            bulk: Filters that delete or move every individual of a class in
                the proposal's dataset (#1468). Each is expanded here into
                ordinary individual operations, numbered after the explicit
                ones, and the set is frozen: the cap on operations counts them,
                and an explicit operation on an individual a filter covers is
                refused (conflicting_op)

        Returns:
            The stored proposal, with any auto-applied outcomes (with dry_run,
            the unstored proposal)

        Raises:
            ProposalValidationError: With every problem found; nothing is stored
        """
        if supersedes and not dry_run:
            return self._propose_superseding(
                taxonomy_id,
                title,
                operations,
                source,
                supersedes,
                rationale=rationale,
                source_detail=source_detail,
                source_revision=source_revision,
                client_metadata=client_metadata,
                dataset_id=dataset_id,
                review_only=review_only,
                bulk=bulk,
            )
        errors: list[OperationError] = []
        taxonomy = self._repo.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            errors.append(OperationError(None, "taxonomy_not_found", f"No taxonomy {taxonomy_id}"))
        elif source_revision is None:
            source_revision = taxonomy.source_revision
        if not operations and not bulk:
            errors.append(
                OperationError(None, "invalid", "A proposal needs at least one operation")
            )
        for name, value, limit in (
            ("title", title, MAX_TITLE_CHARS),
            ("rationale", rationale, MAX_RATIONALE_CHARS),
        ):
            if isinstance(value, str) and len(value) > limit:
                errors.append(
                    OperationError(
                        None, "too_long", f"{name} is {len(value)} characters; at most {limit}"
                    )
                )

        errors += self._client_metadata_errors(taxonomy_id, client_metadata)
        errors += self._supersedes_errors(taxonomy_id, supersedes)

        if taxonomy is not None and (
            bulk or any(str(getattr(d.kind, "value", d.kind)) in _DATA_KINDS for d in operations)
        ):
            try:
                dataset_id = self._proposal_dataset(taxonomy_id, dataset_id, dry_run)
            except _Invalid as exc:
                errors.append(OperationError(None, exc.code, exc.message))
                # Without its dataset a filter would match individuals of every dataset
                bulk = ()
        else:
            dataset_id = None
        if bulk and taxonomy is not None:
            operations = self._with_bulk(taxonomy_id, dataset_id, operations, bulk, errors)

        built: list[ProposedOperation] = []
        refs: dict[str, OperationKind] = {}
        created: dict[str, ProposedOperation] = {}
        touched: dict[tuple[str, str], int] = {}
        deleted: dict[str, int] = {}
        seen_seqs: set[int] = set()
        # Predicates earlier creates in the proposal add: {identifier: ref or None}
        planned: dict[str, str | None] = {}
        # Mappings and rule identifiers earlier operations in the proposal add
        mapping_plan = _MappingPlan()
        litmus_plan = _LitmusPlan()
        for draft in sorted(operations, key=lambda d: d.seq):
            try:
                seq = draft.seq
                if isinstance(seq, bool) or not isinstance(seq, int) or not 0 <= seq <= MAX_SEQ:
                    raise _Invalid("invalid", f"seq must be an integer from 0 to {MAX_SEQ}")
                if draft.seq in seen_seqs:
                    raise _Invalid("invalid", "seq values must be unique")
                seen_seqs.add(draft.seq)
                operation = self._validated(draft, refs, created)
                self._check_dataset(operation, dataset_id)
                self._check_alternatives(operation, taxonomy_id, dataset_id)
                self._check_resolves_claims(operation, taxonomy_id)
                self._check_predicate(operation, taxonomy_id, planned)
                self._check_predicate_op(operation, taxonomy_id, planned, deleted)
                self._check_mapping_op(operation, taxonomy_id, refs, mapping_plan)
                self._check_litmus_op(operation, taxonomy_id, refs, litmus_plan)
                self._check_conflicts(operation, touched, deleted)
                built.append(operation)
                if operation.ref and operation.op is OperationType.CREATE:
                    created.setdefault(operation.ref, operation)
            except _Invalid as exc:
                errors.append(OperationError(draft.seq, exc.code, exc.message))
            if draft.ref and draft.op == OperationType.CREATE:
                # Register the ref even when the create is invalid, so its
                # dependents report the create's error rather than unknown_ref.
                try:
                    refs.setdefault(draft.ref, OperationKind(draft.kind))
                except ValueError:
                    pass

        try:
            proposal = ChangeProposal(
                id=str(uuid4()),
                taxonomy_id=taxonomy_id,
                title=title,
                rationale=rationale,
                source=ProposalSource(source),
                source_detail=source_detail,
                created_at=datetime.now(timezone.utc),
                operations=built,
                source_revision=source_revision,
                client_metadata={**(client_metadata or {}), **self._recorded_metadata},
                dataset_id=dataset_id,
                review_only=review_only,
            )
        except ValueError as exc:
            errors.append(OperationError(None, "invalid", str(exc)))
        if errors:
            raise ProposalValidationError(errors)
        if dry_run:
            return proposal
        return self._auto_apply(self._proposals.create(proposal))

    def open_for_review(
        self,
        taxonomy_id: str,
        title: str,
        dataset_id: str,
        client_metadata: Mapping[str, Any],
        rationale: str | None = None,
        source_detail: str | None = None,
    ) -> ChangeProposal:
        """
        Store an extraction proposal with no operations, for a reviewer to add
        every element of its source by hand (`add_individual`): a from-scratch
        review (#1974). It is a pipeline proposal of the source its
        client_metadata names, in the dataset given, kept from the approval
        policy (a person decides all of it), and stays open while it is empty.

        Raises:
            ProposalValidationError: If the taxonomy or dataset isn't found, the
                client_metadata names no source of the taxonomy or is invalid;
                nothing is stored (a title past MAX_TITLE_CHARS is cut)
        """
        errors: list[OperationError] = []
        if self._repo.get_taxonomy(taxonomy_id) is None:
            errors.append(OperationError(None, "taxonomy_not_found", f"No taxonomy {taxonomy_id}"))
        if not client_metadata.get(SOURCE_ID):
            errors.append(
                OperationError(None, "invalid", "A review of a source needs its source_id")
            )
        errors += self._client_metadata_errors(taxonomy_id, client_metadata)
        resolved: str | None = None
        try:
            resolved = self._proposal_dataset(taxonomy_id, dataset_id, False)
        except _Invalid as exc:
            errors.append(OperationError(None, exc.code, exc.message))
        try:
            proposal = ChangeProposal(
                id=str(uuid4()),
                taxonomy_id=taxonomy_id,
                title=title[:MAX_TITLE_CHARS],
                rationale=rationale,
                source=ProposalSource.PIPELINE,
                source_detail=source_detail,
                created_at=datetime.now(timezone.utc),
                operations=[],
                client_metadata={**client_metadata, **self._recorded_metadata},
                dataset_id=resolved,
                review_only=True,
            )
        except ValueError as exc:
            errors.append(OperationError(None, "invalid", str(exc)))
        if errors:
            raise ProposalValidationError(errors)
        return self._proposals.create(proposal)

    def _propose_superseding(
        self,
        taxonomy_id: str,
        title: str,
        operations: Sequence[OperationDraft],
        source: ProposalSource,
        supersedes: Sequence[str],
        **options: Any,
    ) -> ChangeProposal:
        """
        propose with supersedes (#1624): check the whole proposal first, then
        withdraw each superseded proposal (its rollback first, so nothing it
        applied undoes what the new one applies), then validate the new one
        against the graph as the withdrawals left it, store it and link it.
        Nothing is withdrawn when the first check fails; a withdraw that fails
        (its rollback conflicts, or it closed meanwhile) stores nothing.
        """
        old_ids = list(dict.fromkeys(supersedes))
        self.propose(
            taxonomy_id,
            title,
            operations,
            source,
            dry_run=True,
            supersedes=old_ids,
            **options,
        )
        for old_id in old_ids:
            self.withdraw(old_id, withdrawn_by=ProposalSource(source).value)
        try:
            stored = self.propose(taxonomy_id, title, operations, source, **options)
        except ProposalValidationError as exc:
            raise ProposalValidationError(
                [
                    *exc.errors,
                    OperationError(
                        None,
                        "superseded_withdrawn",
                        f"Proposals {', '.join(old_ids)} were withdrawn (what they applied"
                        " rolled back) before this one was checked against the graph again;"
                        " fix it and propose it without supersedes",
                    ),
                ]
            ) from exc
        now = datetime.now(timezone.utc)
        for old_id in old_ids:
            self._proposals.add_link(
                ProposalLink(stored.id, ProposalLinkKind.SUPERSEDES, old_id, now)
            )
        return self.get(stored.id)

    def _supersedes_errors(
        self, taxonomy_id: str, supersedes: Sequence[str]
    ) -> list[OperationError]:
        """What is wrong with the proposals a new one says it supersedes, if anything."""
        errors: list[OperationError] = []
        for old_id in dict.fromkeys(supersedes):
            old = self._proposals.get(old_id) if isinstance(old_id, str) else None
            if old is None:
                errors.append(
                    OperationError(None, "proposal_not_found", f"No proposal {old_id} to supersede")
                )
            elif old.taxonomy_id != taxonomy_id:
                errors.append(
                    OperationError(None, "invalid", f"Proposal {old_id} is about another taxonomy")
                )
            elif old.status is not ProposalStatus.OPEN:
                errors.append(
                    OperationError(
                        None,
                        "invalid",
                        f"Proposal {old_id} is {old.status.value}; only an open one is superseded",
                    )
                )
        return errors

    def _client_metadata_errors(
        self, taxonomy_id: str, client_metadata: Any
    ) -> list[OperationError]:
        """
        What is wrong with the client_metadata a proposer gives, if anything.
        Keys the service records itself replace the proposer's, so theirs go unchecked.
        """
        if client_metadata is None:
            return []
        if not isinstance(client_metadata, Mapping):
            return [OperationError(None, "invalid", "client_metadata must be an object")]
        client_metadata = {
            k: v for k, v in client_metadata.items() if k not in self._recorded_metadata
        }
        errors = []
        if SOURCE_ID in client_metadata and self._source_repo is not None:
            source_id = client_metadata[SOURCE_ID]
            source = self._source_repo.get(source_id) if isinstance(source_id, str) else None
            if source is None or source.taxonomy_id != taxonomy_id:
                errors.append(
                    OperationError(
                        None,
                        "source_not_found",
                        f"client_metadata source_id {source_id!r} is not a source of the"
                        " taxonomy",
                    )
                )
        if ORIGIN in client_metadata and ProposalOrigin.from_json(client_metadata[ORIGIN]) is None:
            errors.append(
                OperationError(
                    None,
                    "invalid",
                    "client_metadata origin needs pipeline_type, implementation_id,"
                    " configuration_ref, configuration_version (an integer) and digest",
                )
            )
        return errors

    def _proposal_dataset(
        self, taxonomy_id: str, dataset_id: str | None, dry_run: bool
    ) -> str | None:
        """
        The dataset a proposal's data operations are in: the one named (by id or
        identifier), else the taxonomy's only one (a stored proposal to a taxonomy with none creates
        `default`; a dry run creates nothing and leaves it None).
        """
        if dataset_id is not None and self._repo.get_dataset(dataset_id) is None:
            # Named by its identifier (as agents do), not its id.
            named = next(
                (
                    d
                    for d in self._repo.list_datasets(taxonomy_id=taxonomy_id)
                    if d.identifier == dataset_id
                ),
                None,
            )
            dataset_id = named.id if named is not None else dataset_id
        try:
            if dataset_id is None and dry_run:
                datasets = self._repo.list_datasets(taxonomy_id=taxonomy_id)
                if len(datasets) > 1:
                    raise DatasetRequiredError(taxonomy_id, sorted(d.identifier for d in datasets))
                return datasets[0].id if datasets else None
            return resolve_dataset_id(self._repo, taxonomy_id, dataset_id)
        except DatasetRequiredError as exc:
            raise _Invalid("dataset_required", str(exc)) from exc
        except (DatasetMismatchError, EntityNotFoundError) as exc:
            raise _Invalid("dataset_not_found", str(exc)) from exc

    # --------------------------------------------------------------- bulk filters

    def _with_bulk(
        self,
        taxonomy_id: str,
        dataset_id: str | None,
        operations: Sequence[OperationDraft],
        bulk: Sequence[BulkDraft],
        errors: list[OperationError],
    ) -> list[OperationDraft]:
        """
        The proposal's explicit operations and what its bulk filters expand
        into (#1468), numbered after the highest explicit seq. An explicit
        operation on an individual a filter covers is refused and left out;
        past MAX_OPERATIONS nothing is expanded.
        """
        first_seq = 1 + max((d.seq for d in operations if _is_seq(d.seq)), default=0)
        expanded, covered = self._expand_bulk(taxonomy_id, dataset_id, bulk, first_seq, errors)
        kept = []
        for draft in operations:
            covering = self._covering(draft.target_id, draft.fields, covered)
            if covering is None:
                kept.append(draft)
            else:
                errors.append(OperationError(draft.seq, "conflicting_op", covering))
        if expanded and len(operations) + len(expanded) > MAX_OPERATIONS:
            errors.append(self._too_many(len(operations) + len(expanded)))
            return kept
        return [*kept, *expanded]

    @staticmethod
    def _too_many(total: int) -> OperationError:
        error = bulk_filters.too_many(total)
        return OperationError(None, error.code, error.message)

    def _expand_bulk(
        self,
        taxonomy_id: str,
        dataset_id: str | None,
        bulk: Sequence[BulkDraft],
        first_seq: int,
        errors: list[OperationError],
    ) -> tuple[list[OperationDraft], dict[str, str]]:
        """
        The operations the bulk filters stand for, numbered from first_seq, and
        the individuals they cover (id -> the filter that does). A filter that
        can't be expanded, or that matches individuals an earlier one does,
        adds its error and expands into nothing.
        """
        expanded: list[OperationDraft] = []
        covered: dict[str, str] = {}
        for index, draft in enumerate(bulk):
            label = f"bulk[{index}]"
            try:
                bulk_filters.checked_action(draft)
                class_title = self._bulk_class(taxonomy_id, draft.class_id)
                to_title = (
                    self._bulk_class(taxonomy_id, draft.to_class_id, destination=True)
                    if draft.to_class_id
                    else None
                )
                members = self._repo.list_individuals(
                    class_id=draft.class_id, limit=None, dataset_id=dataset_id
                )
                drafts = bulk_filters.expand(
                    draft, members, dataset_id, first_seq + len(expanded), class_title, to_title
                )
            except (bulk_filters.BulkError, _Invalid) as exc:
                errors.append(OperationError(None, exc.code, f"{label}: {exc.message}"))
                continue
            what = f"{label} ({drafts[0].bulk['op']} every individual of {class_title})"  # type: ignore[index]  # expand sets it
            twice = [d.target_id for d in drafts if d.target_id in covered]
            if twice:
                errors.append(
                    OperationError(
                        None,
                        "conflicting_op",
                        f"{what} also matches {len(twice)} individuals that {covered[twice[0]]}"
                        f" covers, such as {twice[0]}; one filter changes each individual",
                    )
                )
                continue
            covered.update({str(d.target_id): what for d in drafts})
            expanded += drafts
        if expanded and expanded[-1].seq > MAX_SEQ:
            errors.append(
                OperationError(
                    None,
                    "invalid",
                    f"The bulk filters would number their operations past seq {MAX_SEQ}",
                )
            )
            return [], covered
        return expanded, covered

    def _bulk_class(self, taxonomy_id: str, class_id: str, destination: bool = False) -> str:
        """The title of a class of the taxonomy a filter names; a move's destination isn't derived."""
        cls = self._repo.get_class(class_id)
        if cls is None or cls.taxonomy_id != taxonomy_id:
            raise _Invalid("endpoint_not_found", f"{class_id} is not a class of the taxonomy")
        if destination and cls.derived:
            raise _Invalid(
                "derived_class",
                f"Class '{cls.title}' is derived: its individuals are computed, not moved into it",
            )
        return cls.title

    @staticmethod
    def _covering(target_id: Any, fields: Any, covered: Mapping[str, str]) -> str | None:
        """
        Why an explicit operation on this target (or the individuals a merge
        names) can't stand beside the bulk filters: one covers it. None when
        none does.
        """
        merged = fields.get("merged_ids") if isinstance(fields, dict) else None
        for entity_id in (target_id, *(merged if isinstance(merged, list) else ())):
            if isinstance(entity_id, str) and entity_id in covered:
                return (
                    f"{entity_id} is covered by {covered[entity_id]}: leave it to the filter,"
                    " or narrow the filter"
                )
        return None

    def _check_dataset(self, operation: ProposedOperation, dataset_id: str | None) -> None:
        """
        Every existing individual an individual or relationship operation
        references must be in the proposal's dataset: relationships never cross
        datasets, and a proposal acts on one. ("$ref" individuals are created
        into it.)
        """
        if dataset_id is None or operation.kind.value not in _DATA_KINDS:
            return
        referenced: list[Any] = []
        if operation.kind is K.INDIVIDUAL:
            referenced.append(operation.target_id)
            referenced += operation.fields.get("merged_ids") or []
        else:
            if operation.target_id:
                existing = self._repo.get_relationship(operation.target_id)
                if existing is not None:
                    referenced += [existing.source_id, existing.target_id]
            referenced += [operation.fields.get("source_id"), operation.fields.get("target_id")]
        for entity_id in referenced:
            if not entity_id or _is_ref(entity_id):
                continue
            individual = self._repo.get_individual(str(entity_id))
            if individual is not None and individual.dataset_id != dataset_id:
                raise _Invalid(
                    "dataset_mismatch",
                    f"Individual '{individual.title}' is in another dataset than the"
                    " proposal's; an operation can't reach across datasets",
                )

    def _check_resolves_claims(self, operation: ProposedOperation, taxonomy_id: str) -> None:
        """
        The claims an operation says it resolves (#2022) must be claims of the
        proposal's taxonomy.
        """
        if not operation.resolves_claim_ids:
            return
        if self._claims is None:
            raise _Invalid(
                "invalid", "This service can't check claims, so no operation can name any"
            )
        for claim_id in operation.resolves_claim_ids:
            claim = self._claims.get(claim_id)
            if claim is None or claim.taxonomy_id != taxonomy_id:
                raise _Invalid("claim_not_found", f"No claim {claim_id} in the proposal's taxonomy")

    def _check_alternatives(
        self, operation: ProposedOperation, taxonomy_id: str, dataset_id: str | None
    ) -> None:
        """
        Each near match of an individual create is an existing individual of
        the proposal's taxonomy, in its dataset (when it has one yet: a dry run
        on a taxonomy without datasets has none).
        """
        for alternative in operation.alternatives:
            entity_id = alternative["entity_id"]
            individual = self._repo.get_individual(entity_id)
            if individual is None:
                raise _Invalid("alternative_not_found", f"No individual {entity_id}")
            if taxonomy_id not in self._taxonomies((K.INDIVIDUAL,), entity_id):
                raise _Invalid(
                    "alternative_not_found",
                    f"Individual '{individual.title}' is not in the proposal's taxonomy",
                )
            if dataset_id is not None and individual.dataset_id != dataset_id:
                raise _Invalid(
                    "dataset_mismatch",
                    f"Individual '{individual.title}' is in another dataset than the proposal's",
                )

    # --------------------------------------------------------------- auto-apply

    def _auto_apply(
        self, proposal: ChangeProposal, only: Collection[str] | None = None
    ) -> ChangeProposal:
        """
        Apply what the taxonomy's approval policy allows, under the proposal's run
        (with only: of those operations alone, e.g. what an amendment changed).

        Never raises: the proposal is already stored, so an error (a stored
        policy that no longer parses, a failing repository) is logged and the
        proposal returned as it stands, its status settled, for review.
        """
        if self._policies is None:
            return proposal
        try:
            auto = self._policy_auto_apply_ids(proposal)
            if only is not None:
                auto = [i for i in auto if i in only]
            # apply takes the proposal's lock itself; propose never holds it.
            if not auto:
                return proposal
            return self.apply(proposal.id, auto, decided_by=DECIDED_BY_POLICY)
        except Exception:  # noqa: BLE001 - the stored proposal must reach the caller
            _logger.exception("Auto-apply of proposal %s failed; left for review", proposal.id)
        try:
            with self._lock(proposal.id):
                current = self._get(proposal.id)
                current.settle_status()
                self._proposals.set_status(current.id, current.status)
                return current
        except Exception:  # noqa: BLE001
            _logger.exception("Could not re-read proposal %s after auto-apply", proposal.id)
            return proposal

    def auto_apply_operation_ids(self, proposal: ChangeProposal) -> list[str]:
        """
        Ids of the operations the taxonomy's approval policy applies as soon as
        they are proposed, in seq order: the same selection `_auto_apply` makes,
        so a dry run's verdict and a real propose share one path. A
        relationship-type delete still in use is never among them. Empty without
        a policy, or when the stored policy can't be read (propose then leaves
        everything for review too).
        """
        if self._policies is None:
            return []
        try:
            return self._policy_auto_apply_ids(proposal)
        except Exception:  # noqa: BLE001 - as in _auto_apply: nothing applies
            _logger.exception("Approval policy of %s could not be read", proposal.taxonomy_id)
            return []

    def _policy_auto_apply_ids(self, proposal: ChangeProposal) -> list[str]:
        """
        What the policy allows, less the relationship-type deletes still in use:
        applying one as proposed would fail, so it waits for a reviewer to
        resolve its relationships. Nothing auto-applies to a mirrored taxonomy:
        its source applies a change first, so a person decides each one. Nor
        does an operation of an extraction from a source that cites no passage
        in it (`ChangeProposal.lacks_passage`), or one that names it by "$ref".
        A review-only proposal has nothing auto-applied at all.
        """
        if proposal.review_only:
            return []  # a person decides every operation (#1628)
        taxonomy = self._repo.get_taxonomy(proposal.taxonomy_id)
        if taxonomy is None or taxonomy.mirrored:
            return []
        creates = {o.ref: o for o in proposal.operations if o.ref}
        inspector = InUseInspector(self._repo)
        allowed = auto_apply_ids(
            self._policies.get(proposal.taxonomy_id) if self._policies else None,
            # Left out, so what names one by "$ref" waits too
            [o for o in proposal.operations if not proposal.lacks_passage(o)],
            lambda operation: self._classes(operation, creates, inspector),
            lambda operation: self._inside_taxonomy(operation, proposal.taxonomy_id),
            id_fields=frozenset(ID_FIELDS),
            source=proposal.source,
        )
        if not allowed:
            return allowed
        mismatches, deferred = self._fit_review(proposal)
        blocked = (
            self.in_use_blockers(proposal).keys()
            | mismatches.keys()
            | deferred
            | self.mapping_uses(proposal, with_fixes=False).keys()
        )
        return [i for i in allowed if i not in blocked]

    def _classes(
        self,
        operation: ProposedOperation,
        creates: Mapping[str, ProposedOperation],
        inspector: InUseInspector,
    ) -> list[set[str]]:
        """
        Per class the operation's entity is typed by, the keys a policy rule may
        name it by: the id and identifier of the class and of every class above
        it (a rule naming a class covers its subclasses too).

        The classes are an individual's current classes plus any it is given;
        an attribute's class; a class itself, or for a class create its
        proposed parent (none at the top of a scheme); and for a relationship,
        the classes of its source and of its target (a class end is its own
        class). A "$ref" class is keyed by its create's identifier and parent.
        """
        target, fields = operation.target_id, operation.fields
        class_ids: list[Any] = []
        if operation.kind is K.INDIVIDUAL:
            individual = self._repo.get_individual(target) if target else None
            class_ids = list(individual.class_ids if individual else [])
            class_ids += [c for c in fields.get("class_ids") or [] if c not in class_ids]
        elif operation.kind is K.ATTRIBUTE:
            attribute = self._repo.get_attribute_definition(target) if target else None
            class_ids = [attribute.class_id if attribute else fields.get("class_id")]
        elif operation.kind is K.CLASS:
            parent = fields.get("parent_class_id")
            class_ids = [target] if target else [parent] if parent is not None else []
        elif operation.kind is K.RELATIONSHIP:
            relationship = self._repo.get_relationship(target) if target else None
            ends: list[Any]
            if relationship is not None:
                ends = [relationship.source_id, relationship.target_id]
            else:
                ends = [fields.get("source_id"), fields.get("target_id")]
            for end in ends:
                class_ids += self._end_class_ids(end, creates)
        return [self._class_keys(c, creates, inspector) for c in class_ids]

    def _end_class_ids(self, end: Any, creates: Mapping[str, ProposedOperation]) -> list[Any]:
        """A relationship end's classes: an individual's, or a class end itself (None: unknown)."""
        if not isinstance(end, str):
            return [None]
        if _is_ref(end):
            create = creates.get(end[1:])
            if create is not None and create.kind is K.INDIVIDUAL:
                return list(create.fields.get("class_ids") or []) or [None]
            return [end] if create is not None and create.kind is K.CLASS else [None]
        individual = self._repo.get_individual(end)
        if individual is not None:
            return list(individual.class_ids) or [None]
        return [end] if self._repo.get_class(end) is not None else [None]

    def _class_keys(
        self,
        class_id: Any,
        creates: Mapping[str, ProposedOperation],
        inspector: InUseInspector,
    ) -> set[str]:
        """The ids and identifiers of a class and every class above it."""
        if not isinstance(class_id, str):
            return set()
        if _is_ref(class_id):
            # A class the proposal creates: its identifier, then its parent's keys
            # (a ref only points at an earlier create, so this ends).
            create = creates.get(class_id[1:])
            if create is None or create.kind is not K.CLASS:
                return set()
            identifier = create.fields.get("identifier")
            created_keys = {identifier} if isinstance(identifier, str) and identifier else set()
            return created_keys | self._class_keys(
                create.fields.get("parent_class_id"), creates, inspector
            )
        keys: set[str] = set()
        for ancestor_id in inspector.ancestors_of(class_id):
            keys.add(ancestor_id)
            cls = self._repo.get_class(ancestor_id)
            if cls is not None and cls.identifier:
                keys.add(cls.identifier)
        return keys

    def _inside_taxonomy(self, operation: ProposedOperation, taxonomy_id: str) -> bool:
        """
        Whether the operation's target and every existing entity its id fields
        point at belong to this taxonomy alone. "$ref" values are skipped (their
        creates are checked themselves). Property definitions are global: an
        operation on one, or on its edge attributes, is never inside, but a
        relationship may use one. A mapping or a rule ties two taxonomies
        together, so it is never inside one.
        """
        if operation.kind in (K.PROPERTY, K.MAPPING, K.MAPPING_RULE):
            return False
        if operation.kind is K.ATTRIBUTE and (
            operation.fields.get("property_definition_id")
            or getattr(
                self._repo.get_attribute_definition(operation.target_id or ""),
                "property_definition_id",
                None,
            )
        ):
            return False
        if operation.kind is K.TAXONOMY:
            return operation.op is not OperationType.CREATE and operation.target_id == taxonomy_id
        if (
            operation.target_id is not None
            and not _is_ref(operation.target_id)
            and self._taxonomies((operation.kind,), operation.target_id) != {taxonomy_id}
        ):
            return False
        for name, value in operation.fields.items():
            kinds = ID_FIELDS.get(name)
            if kinds is None or value is None or name == "property_definition_id":
                continue
            for item in value if isinstance(value, list) else [value]:
                if _is_ref(item):
                    continue
                if self._taxonomies(kinds, item) != {taxonomy_id}:
                    return False
        return True

    def _taxonomies(self, kinds: tuple[OperationKind, ...], entity_id: Any) -> set[str]:
        """The taxonomies an entity of one of these kinds belongs to (empty if none or missing)."""
        for kind in kinds:
            entity = self._load(kind, entity_id)
            if entity is None:
                continue
            if kind is K.TAXONOMY:
                return {entity.id}
            if kind in (K.SCHEME, K.CLASS):
                return {entity.taxonomy_id}
            if kind is K.ATTRIBUTE:
                return self._taxonomies((K.CLASS,), entity.class_id)
            if kind is K.PREDICATE:
                return {entity.taxonomy_id}
            if kind is K.MAPPING:
                return {entity.source_taxonomy_id}  # a mapping belongs to its source
            if kind is K.MAPPING_RULE:
                return self._taxonomies((K.MAPPING,), entity.mapping_id)
            if kind is K.LITMUS_TEST:
                return {entity.taxonomy_id}
            if kind in (K.LITMUS_ATTACHMENT, K.LITMUS_EXAMPLE):
                return self._taxonomies((K.LITMUS_TEST,), entity.test_id)
            if kind is K.INDIVIDUAL:
                found: set[str] = set()
                for class_id in entity.class_ids:
                    found |= self._taxonomies((K.CLASS,), class_id)
                return found
            if kind is K.RELATIONSHIP:
                ends = (K.CLASS, K.INDIVIDUAL)
                return self._taxonomies(ends, entity.source_id) | self._taxonomies(
                    ends, entity.target_id
                )
            return set()  # a property definition is global
        return set()

    def _validated(
        self,
        draft: OperationDraft,
        refs: dict[str, OperationKind],
        created: Mapping[str, ProposedOperation] | None = None,
    ) -> ProposedOperation:
        """
        Build one ProposedOperation from a draft, checked against the graph.

        `created` holds the earlier creates by ref, for the base of an update
        that targets one by "$ref" (#1983).
        """
        probability = draft.probability
        if probability is not None and (
            isinstance(probability, bool) or not isinstance(probability, (int, float))
        ):
            raise _Invalid("invalid", f"probability must be a number, not {probability!r}")
        if draft.target_id is not None and not isinstance(draft.target_id, str):
            raise _Invalid("invalid", f"target_id must be a string, not {draft.target_id!r}")
        if draft.target_id is not None and str(getattr(draft.op, "value", draft.op)) == "create":
            # Only a reversal restores an entity under its old id (propose_reversal).
            raise _Invalid("invalid", "A create has no target_id; name it with ref instead")
        if draft.notes is not None and not isinstance(draft.notes, str):
            raise _Invalid("invalid", f"notes must be text, not {draft.notes!r}")
        try:
            op = OperationType(draft.op)
            kind = OperationKind(draft.kind)
            claimed = ChangeScope(draft.claimed_scope) if draft.claimed_scope else None
            if not isinstance(draft.fields or {}, dict):
                raise ValueError("fields must be an object")
            if not isinstance(draft.evidence or [], list):
                raise ValueError("evidence must be a list")
            for item in draft.evidence or []:
                problem = evidence_problem(item)
                if problem is not None:
                    raise ValueError(problem)
            operation = ProposedOperation(
                seq=draft.seq,
                op=op,
                kind=kind,
                target_id=draft.target_id,
                ref=draft.ref,
                fields=dict(draft.fields or {}),
                rationale=draft.rationale,
                # Notes ride with the operation; they are never an entity field.
                notes=draft.notes if draft.notes and draft.notes.strip() else None,
                evidence=list(draft.evidence or []),
                probability=probability,
                alternatives=_alternatives(draft.alternatives),
                resolves_claim_ids=_claim_ids(draft.resolves_claim_ids),
                bulk=dict(draft.bulk) if draft.bulk else None,
            )
            # A rename's identifier is checked as a create's is (a predicate's
            # with the catalog, in _check_predicate_op)
            renamed = operation.fields.get("identifier")
            if op is OperationType.UPDATE and kind in (
                OperationKind.CLASS,
                OperationKind.ATTRIBUTE,
            ):
                if "identifier" in operation.fields:
                    if not isinstance(renamed, str):
                        raise ValueError(f"identifier must be text, not {renamed!r}")
                    operation.fields["identifier"] = validate_identifier(renamed)
        except (TypeError, ValueError) as exc:
            raise _Invalid("invalid", str(exc)) from exc

        if op is OperationType.CREATE and operation.ref and operation.ref in refs:
            raise _Invalid("duplicate_ref", f"ref '{operation.ref}' is already used")
        ref_target = op is not OperationType.CREATE and _is_ref(operation.target_id)
        if ref_target:
            _check_ref_target(operation, refs)
        self._resolve_text_edits(operation)
        self._check_field_names(operation)
        self._check_values(operation)
        self._check_id_fields(operation, refs)
        operation.proposed_replacement_id = self._replacement_id(draft.replacement, operation, refs)

        target = None
        if op is not OperationType.CREATE and not ref_target:
            target = self._load(kind, operation.target_id)
            if target is None:
                raise _Invalid("target_not_found", f"No {kind.value} {operation.target_id}")
        if op is OperationType.MOVE and kind is K.CLASS:
            self._check_class_move(operation, target)

        if op is OperationType.DELETE:
            operation.base = entity_snapshot(target)
        elif op is OperationType.MERGE:
            operation.base = {}  # the survivor may gain labels before it applies: not stale
        elif ref_target:
            # The class doesn't exist yet: what its create sets, read again when it applies.
            create = (created or {}).get(str(operation.target_id)[1:])
            value = create.fields.get("distinguish_from") if create is not None else None
            operation.base = {"distinguish_from": value or None}
        elif op is not OperationType.CREATE:
            snapshot = entity_snapshot(target)
            operation.base = {name: snapshot.get(name) for name in operation.fields}
            if DATA_FIELD in operation.fields:
                # Only the values the update touches: absent ones as None.
                current = _data_values(snapshot.get(DATA_FIELD))
                operation.base[DATA_FIELD] = {
                    key: current.get(key) for key in operation.fields[DATA_FIELD]
                }
        others = {name: value for name, value in operation.fields.items() if name != DATA_FIELD}
        if kind is K.ATTRIBUTE and op is OperationType.CREATE and _owner_is_new(others):
            # Nothing of an owner this proposal creates exists yet, so a required
            # attribute on it breaks nothing (#1944).
            others.pop("is_required", None)
        operation.scope = classify_scope(op, others, operation.base, claimed)
        if kind is K.INDIVIDUAL and DATA_FIELD in operation.fields:
            attributes = self._check_data_proposed(operation, target)
            data_scope = self._data_scope(operation, attributes)
            if data_scope.rank > operation.scope.rank:
                operation.scope = data_scope
        return operation

    def _resolve_text_edits(self, operation: ProposedOperation) -> None:
        """
        Turn an update's anchored edits of a long text field (#1630) into
        the text they make of the target's current value, kept in `fields`,
        with the edits kept in `text_edits`. The usual checks then see a plain
        update; `base` is captured from the same text later in _validated.
        """
        edited = {
            name: value
            for name, value in operation.fields.items()
            if name in TEXT_EDIT_FIELDS and isinstance(value, dict)
        }
        if not edited:
            return
        if operation.op is not OperationType.UPDATE:
            raise _Invalid("invalid", "Only an update can give a field as anchored edits")
        # A field the kind can't update is left for _check_field_names to name.
        edited = {
            name: value
            for name, value in edited.items()
            if name in OPERATION_FIELDS[operation.kind].update
        }
        if not edited:
            return
        target = self._load(operation.kind, operation.target_id)
        if target is None:
            raise _Invalid("target_not_found", f"No {operation.kind.value} {operation.target_id}")
        snapshot = entity_snapshot(target)
        text_edits: dict[str, list[dict[str, str]]] = {}
        for name, value in edited.items():
            try:
                edits = parse_text_edits(value)
                operation.fields[name] = apply_text_edits(_text(snapshot.get(name)), edits)
            except TextEditError as exc:
                raise _Invalid(exc.code or "invalid", f"{name}: {exc}") from exc
            text_edits[name] = edits
        operation.text_edits = text_edits

    def _check_data_proposed(
        self, operation: ProposedOperation, target: Any
    ) -> dict[str, AttributeDefinition]:
        """
        An individual operation's data_properties fit the attributes of the
        classes it will have; returns those attributes. A create's values can't
        be null. Attributes of a "$ref" class aren't known yet: values the
        existing classes don't define are checked when applied.
        """
        values = operation.fields[DATA_FIELD]
        if operation.op is OperationType.CREATE:
            nulls = sorted(key for key, value in values.items() if value is None)
            if nulls:
                raise _Invalid("invalid", f"data_properties {nulls} can't be null on a create")
        class_ids = operation.fields.get("class_ids") or (target.class_ids if target else [])
        attributes = self._attributes_of(class_ids)
        present = _data_values(entity_snapshot(target).get(DATA_FIELD)) if target else {}
        try:
            self._check_data(
                values, attributes, present, deferred=any(_is_ref(c) for c in class_ids)
            )
        except ValueError as exc:
            raise _Invalid("invalid", str(exc)) from exc
        return attributes

    @staticmethod
    def _data_scope(
        operation: ProposedOperation, attributes: dict[str, AttributeDefinition]
    ) -> ChangeScope:
        """
        Setting a value that wasn't there is additive; changing or removing one
        is editorial, or breaking for a required attribute.
        """
        if operation.op is OperationType.CREATE:
            return ChangeScope.ADDITIVE
        scope = ChangeScope.EDITORIAL
        base = operation.base.get(DATA_FIELD) or {}
        for key, value in operation.fields[DATA_FIELD].items():
            current = base.get(key)
            if current is None and value is not None:
                found = ChangeScope.ADDITIVE
            elif value == current and type(value) is type(current):
                continue
            else:
                attribute = attributes.get(key)
                required = attribute is not None and attribute.is_required
                found = ChangeScope.BREAKING if required else ChangeScope.EDITORIAL
            if found.rank > scope.rank:
                scope = found
        return scope

    def _attributes_of(self, class_ids: Iterable[Any]) -> dict[str, AttributeDefinition]:
        """
        The attributes an individual of these classes has (attributes_of_classes);
        "$ref" classes are skipped.
        """
        return attributes_of_classes(
            self._repo, [c for c in class_ids if isinstance(c, str) and not _is_ref(c)]
        )

    @staticmethod
    def _check_data(
        values: Mapping[str, Any],
        attributes: dict[str, AttributeDefinition],
        present: Mapping[str, Any],
        deferred: bool = False,
    ) -> None:
        """
        Each value is for one of the attributes and fits it; None removes a
        value (one the individual has may be removed even if no attribute
        defines it any more).

        Args:
            deferred: Skip values no attribute defines (a "$ref" class may)

        Raises:
            ValueError: Naming the first value that doesn't fit, and why
        """
        for key, value in values.items():
            attribute = attributes.get(key)
            if attribute is None:
                if deferred or (value is None and key in present):
                    continue
                known = ", ".join(sorted(attributes)) or "none"
                raise ValueError(
                    f"data_properties '{key}' is not an attribute of the individual's classes "
                    f"(theirs and inherited: {known})"
                )
            if value is None:
                continue
            problem = attribute_value_problem(attribute, value)
            if problem:
                raise ValueError(f"data_properties '{key}' {problem}")

    def _data_for(
        self, class_ids: list[str], values: Mapping[str, Any], current: list[DataPropertyValue]
    ) -> list[DataPropertyValue]:
        """
        An individual's attribute values once these are set (None removes
        one), checked against its classes' attributes as they are now.

        Raises:
            ValueError: If a value doesn't fit
        """
        attributes = self._attributes_of(class_ids)
        by_key = {value.property_identifier: value for value in current}
        self._check_data(values, attributes, by_key)
        for key, value in values.items():
            if value is None:
                by_key.pop(key, None)
            else:
                datatype = _DATATYPE_HINTS[DataType(attributes[key].datatype)]
                by_key[key] = DataPropertyValue(key, value, datatype)
        return list(by_key.values())

    def _replacement_id(
        self, name: Any, operation: ProposedOperation, refs: dict[str, OperationKind]
    ) -> str | None:
        """
        A delete's named replacement, resolved: an existing entity of the same
        kind (named by id or identifier), or "$<ref>" of an earlier create of
        that kind. Property (relationship type) and class deletes may name one.
        """
        if name is None:
            return None
        kind = operation.kind
        if operation.op is not OperationType.DELETE or kind not in _REPLACEABLE:
            raise _Invalid(
                "invalid",
                "Only a property (relationship type), class or predicate delete can name a"
                " replacement",
            )
        what = _REPLACEABLE[kind]
        if not isinstance(name, str) or not name:
            raise _Invalid(
                "invalid", f'replacement must be a {what} id, identifier or "$<ref>", not {name!r}'
            )
        if _is_ref(name):
            ref_kind = refs.get(name[1:])
            if ref_kind is None:
                raise _Invalid(
                    "unknown_ref", f"replacement {name} names no create earlier in the proposal"
                )
            if ref_kind is not kind:
                raise _Invalid(
                    "replacement_not_found",
                    f"replacement {name} is a {ref_kind.value}, not a {kind.value}",
                )
            return name
        found: PropertyDefinition | Predicate | Class | None
        if kind is K.PROPERTY:
            found = self._repo.get_property_definition(
                name
            ) or self._repo.get_property_definition_by_identifier(name)
        elif kind is K.PREDICATE:
            # By id, or by identifier in the retired predicate's taxonomy.
            retired = self._repo.get_predicate(operation.target_id or "")
            found = self._repo.get_predicate(name) or (
                self._repo.get_predicate_by_identifier(retired.taxonomy_id, name)
                if retired
                else None
            )
            if (
                found is not None
                and retired is not None
                and found.taxonomy_id != retired.taxonomy_id
            ):
                found = None
        else:
            found = self._repo.get_class(name)
            if found is None:
                by_identifier = self._repo.get_by_identifier(name)
                found = by_identifier if isinstance(by_identifier, Class) else None
        if found is None:
            raise _Invalid(
                "replacement_not_found",
                f"replacement {name} is not the id or identifier of a {what}",
            )
        if found.id == operation.target_id:
            raise _Invalid("invalid", f"A {what} can't replace itself")
        return found.id

    @staticmethod
    def _check_field_names(operation: ProposedOperation) -> None:
        spec = OPERATION_FIELDS[operation.kind]
        names = set(operation.fields)
        if operation.op is OperationType.CREATE:
            allowed, label = spec.create, "create"
            missing = sorted(
                name for name in spec.required if operation.fields.get(name) in (None, "", [])
            )
            if missing:
                raise _Invalid("missing_field", f"A {operation.kind.value} create needs {missing}")
            owners = [n for n in ("class_id", "property_definition_id") if operation.fields.get(n)]
            if operation.kind is K.ATTRIBUTE and len(owners) != 1:
                raise _Invalid(
                    "missing_field" if not owners else "invalid",
                    "An attribute create needs exactly one owner: class_id (a class attribute)"
                    " or property_definition_id (an edge attribute of a relationship type)",
                )
        elif operation.op is OperationType.UPDATE:
            allowed, label = spec.update, "update"
            cleared = sorted(
                name
                for name, value in operation.fields.items()
                if value is None and name in allowed and name not in spec.clearable
            )
            if cleared:
                raise _Invalid("invalid", f"{cleared} can't be cleared")
        elif operation.op is OperationType.DELETE:
            if names:
                raise _Invalid("unknown_field", "A delete takes no fields")
            return
        else:
            return  # a move's fields are checked by ProposedOperation
        unknown = sorted(names - allowed)
        if unknown:
            raise _Invalid("unknown_field", f"A {operation.kind.value} {label} can't set {unknown}")

    @staticmethod
    def _check_values(operation: ProposedOperation) -> None:
        """Each value has its field's type, and encoded values decode to their domain types."""
        for name, value in operation.fields.items():
            if value is None:
                continue
            if not _has_field_type(name, value):
                raise _Invalid("invalid", f"{name} has the wrong type: {value!r}")
            if name == "class_ids":
                if not value:
                    raise _Invalid("invalid", "class_ids can't be empty")
                if len(set(value)) != len(value):
                    raise _Invalid("invalid", "class_ids has duplicates")
            if name == DATA_FIELD:
                continue  # an identifier -> value map, checked against the classes
            if name == "distinguish_from":
                try:
                    normalize_distinguish_from(value)
                except ValueError as exc:
                    raise _Invalid("invalid", str(exc)) from exc
            try:
                decode_field(name, value)
            except (TypeError, KeyError, ValueError, AttributeError) as exc:
                raise _Invalid("invalid", f"{name} is not valid: {exc}") from exc

    def _check_predicate(
        self,
        operation: ProposedOperation,
        taxonomy_id: str | None,
        planned: Mapping[str, str | None] | None = None,
    ) -> None:
        """
        A relationship type's predicate must be in its taxonomy's predicate catalog:
        the taxonomy of its domain class (else its range class), or the proposal's.
        A change of domain or range alone checks the type's current predicate there.
        A predicate an earlier operation of the proposal creates (in the proposal's
        taxonomy) counts.
        """
        fields = operation.fields
        if operation.kind is not K.PROPERTY or not (
            {"canonical_predicate", "domain_class_id", "range_class_id"} & fields.keys()
        ):
            return
        if "canonical_predicate" in fields:
            value = fields["canonical_predicate"]
        else:
            # A new domain or range can move the type to another taxonomy's catalog,
            # which must have its current predicate too.
            current = (
                self._repo.get_property_definition(operation.target_id)
                if operation.op is not OperationType.CREATE and operation.target_id
                else None
            )
            value = current.canonical_predicate if current else None
        if not isinstance(value, str):
            return  # a non-text value is already refused, and null can't be set
        try:
            identifier = validate_predicate_identifier(value)
        except ValueError as exc:
            raise _Invalid("invalid", f"canonical_predicate: {exc}") from exc
        catalog = self._predicate_taxonomy(operation) or taxonomy_id
        if catalog is None:
            return  # nothing to look in yet: the ontology service decides on apply
        if catalog == taxonomy_id and identifier in (planned or {}):
            if (planned or {})[identifier] == _RETIRED:
                raise _Invalid(
                    "unknown_predicate",
                    f"predicate {identifier!r} is deleted earlier in this proposal",
                )
            return
        if self._repo.get_predicate_by_identifier(catalog, identifier) is None:
            raise _Invalid(
                "unknown_predicate",
                f"predicate {identifier!r} isn't in taxonomy {catalog}'s predicate catalog"
                " (list its predicates with list_predicates); use one of them",
            )

    def _check_predicate_op(
        self,
        operation: ProposedOperation,
        taxonomy_id: str,
        planned: dict[str, str | None],
        deleted: Mapping[str, int],
    ) -> None:
        """
        A predicate operation stays in the proposal's taxonomy. A create's
        identifier, or the new one of an update that renames it, is a verb the
        catalog doesn't have yet (recorded in `planned`, with a rename's old verb
        retired); a delete names a replacement while relationship types still
        use the predicate (other than ones earlier operations of the proposal
        delete, by id in `deleted`).
        """
        if operation.kind is not K.PREDICATE:
            return
        if operation.fields.get("inverse") is not None:
            try:
                operation.fields["inverse"] = validate_predicate_identifier(
                    operation.fields["inverse"]
                )
            except ValueError as exc:
                raise _Invalid("invalid", f"inverse: {exc}") from exc
        if operation.op is OperationType.CREATE:
            try:
                identifier = validate_predicate_identifier(operation.fields.get("identifier"))
            except ValueError as exc:
                raise _Invalid("invalid", f"identifier: {exc}") from exc
            exists = self._repo.get_predicate_by_identifier(taxonomy_id, identifier) is not None
            if planned[identifier] != _RETIRED if identifier in planned else exists:
                raise _Invalid(
                    "duplicate", f"The taxonomy already has the predicate {identifier!r}"
                )
            operation.fields["identifier"] = identifier
            planned[identifier] = operation.ref
            return
        predicate = self._repo.get_predicate(operation.target_id or "")
        if predicate is not None and predicate.taxonomy_id != taxonomy_id:
            raise _Invalid(
                "invalid",
                f"Predicate {predicate.identifier!r} is in another taxonomy's catalog",
            )
        if (
            operation.op is OperationType.UPDATE
            and predicate is not None
            and operation.fields.get("identifier") is not None
        ):
            try:
                identifier = validate_predicate_identifier(operation.fields["identifier"])
            except ValueError as exc:
                raise _Invalid("invalid", f"identifier: {exc}") from exc
            operation.fields["identifier"] = identifier
            if identifier != predicate.identifier:
                exists = self._repo.get_predicate_by_identifier(taxonomy_id, identifier) is not None
                if planned[identifier] != _RETIRED if identifier in planned else exists:
                    raise _Invalid(
                        "duplicate", f"The taxonomy already has the predicate {identifier!r}"
                    )
                planned[identifier] = predicate.id
                planned[predicate.identifier] = _RETIRED
        if operation.op is OperationType.DELETE and predicate is not None:
            planned[predicate.identifier] = _RETIRED
            users = [
                p
                for p in self._ontology.relationship_types_using(predicate.id)
                if p.id not in deleted
            ]
            if users and operation.proposed_replacement_id is None:
                names = ", ".join(sorted(p.identifier for p in users)[:5])
                raise _Invalid(
                    "in_use",
                    f"Predicate {predicate.identifier!r} is used by {len(users)} relationship"
                    f" type(s) ({names}): name a replacement predicate to move them to",
                )

    def _check_mapping_op(
        self,
        operation: ProposedOperation,
        taxonomy_id: str,
        refs: Mapping[str, OperationKind],
        plan: _MappingPlan,
    ) -> None:
        """
        A mapping operation must be on a mapping from the proposal's taxonomy,
        and say something well formed: a rule's params fit its kind, and every
        entity it (or a mapping's settings) names exists, is of the kind the
        rule says and sits on its side, source or target, with each guard value
        one its attribute allows. A "$ref" id names an earlier create of the
        right kind; what it makes is checked when the rule is applied.

        Records the target taxonomy of a mapping the proposal creates, for the
        rules after it that name it by ref, and the identifiers the proposal
        gives mappings and rules, so two of its operations can't claim one.
        """
        if operation.kind not in (K.MAPPING, K.MAPPING_RULE):
            return
        if self._mappings is None:
            raise _Invalid("invalid", "This server has no mappings to change")
        fields = operation.fields
        if operation.kind is K.MAPPING:
            if operation.op is OperationType.CREATE:
                self._check_mapping_create(operation, taxonomy_id, refs, plan)
                return
            mapping = self._load(K.MAPPING, operation.target_id)
            self._check_mapping_owner(mapping, taxonomy_id)
            if "settings" in fields and isinstance(fields["settings"], dict):
                try:
                    _, mentioned = check_settings(fields["settings"])
                except ValueError as exc:
                    raise _Invalid("invalid", f"settings: {exc}") from exc
                self._check_rule_refs(
                    mentioned, refs, mapping.source_taxonomy_id, mapping.target_taxonomy_id
                )
            return

        rule = None
        if operation.op is OperationType.CREATE:
            mapping_id: str = fields.get("mapping_id") or ""
        else:
            rule = self._load(K.MAPPING_RULE, operation.target_id)
            mapping_id = rule.mapping_id
        existing: Any = None
        target: str | None
        if _is_ref(mapping_id):
            source, target = taxonomy_id, plan.targets.get(mapping_id[1:])
        else:
            existing = self._load(K.MAPPING, mapping_id)
            self._check_mapping_owner(existing, taxonomy_id)
            source, target = existing.source_taxonomy_id, existing.target_taxonomy_id
        if operation.op is OperationType.MOVE or operation.op is OperationType.CREATE:
            position = fields.get("position")
            if position is not None and position < 0:
                raise _Invalid("invalid", "position can't be negative")
        if fields.get("curation"):
            try:
                Curation.from_json(fields["curation"])
            except ValueError as exc:
                raise _Invalid("invalid", f"curation: {exc}") from exc
        if "params" in fields:
            kind = rule.kind if rule is not None else fields.get("kind")
            try:
                _, mentioned = check_params(kind, fields["params"])  # type: ignore[arg-type]
            except ValueError as exc:
                raise _Invalid("invalid", f"params: {exc}") from exc
            self._check_rule_refs(mentioned, refs, source, target)
        self._check_rule_identifier(operation, existing, rule)
        identifier = fields.get("identifier")
        if identifier:
            plan.claim(
                ("rule", mapping_id, identifier),
                f"an earlier operation already gives a rule of mapping {mapping_id}"
                f" the identifier '{identifier}'",
            )

    def _check_mapping_create(
        self,
        operation: ProposedOperation,
        taxonomy_id: str,
        refs: Mapping[str, OperationKind],
        plan: _MappingPlan,
    ) -> None:
        fields = operation.fields
        target = fields.get("target_taxonomy_id")
        if _is_ref(target):
            raise _Invalid("invalid", "target_taxonomy_id must name an existing taxonomy")
        try:
            mapping = RuleMapping(
                id="proposed",
                identifier=fields.get("identifier") or "",
                title=fields.get("title") or "",
                source_taxonomy_id=taxonomy_id,
                target_taxonomy_id=target,  # type: ignore[arg-type]
                description=fields.get("description"),
                settings=fields.get("settings") or {},
            )
        except ValueError as exc:
            raise _Invalid("invalid", str(exc)) from exc
        assert self._mappings is not None
        if any(
            m.identifier == mapping.identifier and m.source_taxonomy_id == taxonomy_id
            for m in self._mappings.list_mappings(taxonomy_id)
        ):
            raise _Invalid(
                "duplicate",
                f"taxonomy {taxonomy_id} already has a mapping '{mapping.identifier}'",
            )
        self._check_rule_refs(mapping.references, refs, taxonomy_id, mapping.target_taxonomy_id)
        plan.claim(
            ("mapping", taxonomy_id, mapping.identifier),
            f"an earlier operation already creates a mapping '{mapping.identifier}'",
        )
        if operation.ref:
            plan.targets[operation.ref] = mapping.target_taxonomy_id

    def _check_litmus_op(
        self,
        operation: ProposedOperation,
        taxonomy_id: str,
        refs: Mapping[str, OperationKind],
        plan: _LitmusPlan,
    ) -> None:
        """
        A litmus operation acts on the proposal's taxonomy's library: an
        existing test (or one it attaches to, or gives an example of) must be
        in that taxonomy. A test's identifier is unique in the taxonomy, and a
        change can't make a test kept (only measuring it does). An attachment
        names an entity of its kind in the taxonomy, or by "$ref" one an
        earlier create of that kind makes, and a test sits on an entity once.
        """
        if operation.kind not in _LITMUS_KINDS:
            return
        if self._litmus is None:
            raise _Invalid("invalid", "This server has no litmus tests to change")
        fields = operation.fields
        current = (
            self._load(operation.kind, operation.target_id)
            if operation.op is not OperationType.CREATE and not _is_ref(operation.target_id)
            else None
        )
        test_id = fields.get("test_id") or getattr(current, "test_id", None)
        if operation.kind is K.LITMUS_TEST and current is not None:
            test_id = current.id
        if test_id and not _is_ref(test_id):
            test = self._litmus.get_test(test_id)
            if test is not None and test.taxonomy_id != taxonomy_id:
                raise _Invalid(
                    "invalid",
                    f"litmus test {test_id} is in taxonomy {test.taxonomy_id}; propose its"
                    " changes there",
                )
        if operation.kind is K.LITMUS_TEST:
            if fields.get("state") == LitmusState.KEPT.value:
                raise _Invalid(
                    "invalid",
                    "A litmus test is kept only by measuring it against its examples;"
                    " a change can make it draft or retired",
                )
            identifier = fields.get("identifier")
            if isinstance(identifier, str):
                try:
                    identifier = validate_identifier(identifier)
                except ValueError as exc:
                    raise _Invalid("invalid", str(exc)) from exc
                taken = next(
                    (
                        t
                        for t in self._litmus.list_tests(taxonomy_id)
                        if t.identifier == identifier and t.id != getattr(current, "id", None)
                    ),
                    None,
                )
                if taken is not None:
                    raise _Invalid(
                        "duplicate",
                        f"taxonomy {taxonomy_id} already has a litmus test '{identifier}'"
                        f" ({taken.id})",
                    )
                if identifier in plan.identifiers:
                    raise _Invalid(
                        "duplicate",
                        f"an earlier operation already gives a litmus test '{identifier}'",
                    )
                plan.identifiers.add(identifier)
        if operation.kind is K.LITMUS_ATTACHMENT and operation.op is OperationType.CREATE:
            self._check_attached_entity(operation, taxonomy_id, refs, plan)

    def _check_attached_entity(
        self,
        operation: ProposedOperation,
        taxonomy_id: str,
        refs: Mapping[str, OperationKind],
        plan: _LitmusPlan,
    ) -> None:
        """An attachment's entity: of its kind, in the taxonomy, attached to its test once."""
        assert self._litmus is not None
        fields = operation.fields
        kind = AttachedKind(fields["entity_kind"])  # checked by _check_values
        entity_id, test_id = fields["entity_id"], fields["test_id"]
        if _is_ref(entity_id):
            ref_kind = refs.get(entity_id[1:])
            if ref_kind is None:
                raise _Invalid(
                    "unknown_ref", f"entity_id {entity_id} names no create earlier in the proposal"
                )
            if ref_kind is not _ATTACHED_REF_KINDS[kind]:
                raise _Invalid(
                    "endpoint_not_found",
                    f"entity_id {entity_id} is a {ref_kind.value}, not a {kind.value}",
                )
        else:
            problem = self._litmus.entity_problem(taxonomy_id, kind, entity_id)
            if problem:
                raise _Invalid("endpoint_not_found", problem)
            if not _is_ref(test_id) and any(
                a.entity_id == entity_id for a in self._litmus.list_attachments(test_id)
            ):
                raise _Invalid(
                    "duplicate", f"litmus test {test_id} already sits on {kind.value} {entity_id}"
                )
        if (test_id, entity_id) in plan.attached:
            raise _Invalid(
                "duplicate", f"an earlier operation already attaches {test_id} to {entity_id}"
            )
        plan.attached.add((test_id, entity_id))

    @staticmethod
    def _check_mapping_owner(mapping: Any, taxonomy_id: str) -> None:
        if mapping is not None and mapping.source_taxonomy_id != taxonomy_id:
            raise _Invalid(
                "wrong_taxonomy",
                f"mapping {mapping.id} maps taxonomy {mapping.source_taxonomy_id}; propose"
                " its changes on that taxonomy",
            )

    def _check_rule_refs(
        self,
        mentioned: Sequence[RuleReference],
        refs: Mapping[str, OperationKind],
        source: str,
        target: str | None,
    ) -> None:
        """What a rule names exists in the right taxonomy (a "$ref" is the right kind)."""
        assert self._mappings is not None
        for ref in mentioned:
            if not _is_ref(ref.entity_id):
                continue
            made = refs.get(ref.entity_id[1:])
            if made is None:
                raise _Invalid("unknown_ref", f"{ref.role} {ref.entity_id} names no create earlier")
            if made is not _RULE_REF_KINDS[ref.kind]:
                raise _Invalid(
                    "invalid",
                    f"{ref.role} {ref.entity_id} is a {made.value}, not a {ref.kind.value}",
                )
        problems = self._mappings.reference_problems(source, target or "", mentioned)
        if target is None:
            problems = [p for p in problems if "target taxonomy" not in p]
        if problems:
            raise _Invalid("invalid_reference", "; ".join(problems))

    def _check_rule_identifier(self, operation: ProposedOperation, mapping: Any, rule: Any) -> None:
        """A rule's identifier is unique within its mapping."""
        identifier = operation.fields.get("identifier")
        if not identifier or mapping is None:
            return
        assert self._mappings is not None
        for other in self._mappings.list_rules(mapping.id):
            if other.identifier == identifier and (rule is None or other.id != rule.id):
                raise _Invalid(
                    "duplicate",
                    f"mapping {mapping.id} already has a rule '{identifier}' ({other.id})",
                )

    def _predicate_taxonomy(self, operation: ProposedOperation) -> str | None:
        """
        The taxonomy of a relationship type's domain class, else its range class,
        as the operation leaves them (a class the proposal creates gives none).
        """
        fields = operation.fields
        current = None
        if operation.op is not OperationType.CREATE and operation.target_id:
            current = self._repo.get_property_definition(operation.target_id)
        for name in ("domain_class_id", "range_class_id"):
            class_id = fields[name] if name in fields else getattr(current, name, None)
            cls = self._repo.get_class(class_id) if isinstance(class_id, str) else None
            if cls is not None and cls.taxonomy_id:
                return cls.taxonomy_id
        if current is not None and current.predicate_id:
            predicate = self._repo.get_predicate(current.predicate_id)
            return predicate.taxonomy_id if predicate else None
        return None

    def _check_id_fields(
        self, operation: ProposedOperation, refs: dict[str, OperationKind]
    ) -> None:
        """Each id field names an existing entity of an allowed kind, or an earlier ref."""
        self._check_distinguish_from(operation, refs)
        for name, value in operation.fields.items():
            kinds = ID_FIELDS.get(name)
            if kinds is None or value is None:
                continue
            values = value if isinstance(value, list) else [value]
            for item in values:
                if _is_ref(item):
                    ref_kind = refs.get(item[1:])
                    if ref_kind is None:
                        raise _Invalid(
                            "unknown_ref",
                            f"{name} {item} names no create earlier in the proposal",
                        )
                    if ref_kind not in kinds:
                        raise _Invalid(
                            "endpoint_not_found",
                            f"{name} {item} is a {ref_kind.value}, not a "
                            f"{' or '.join(k.value for k in kinds)}",
                        )
                elif not any(self._load(kind, item) is not None for kind in kinds):
                    raise _Invalid(
                        "endpoint_not_found",
                        f"{name} {item} is not an existing {' or '.join(k.value for k in kinds)}",
                    )

    def _check_distinguish_from(
        self, operation: ProposedOperation, refs: Mapping[str, OperationKind]
    ) -> None:
        """
        A class's distinguish_from names existing classes (of the class's taxonomy,
        checked when it applies), or by "$ref" a class an earlier create in the
        proposal makes (#1944). One the class already names is kept even if it
        has since been deleted.
        """
        entries = operation.fields.get("distinguish_from")
        if operation.kind is not K.CLASS or not entries:
            return
        current = (
            self._load(K.CLASS, operation.target_id)
            if operation.op is not OperationType.CREATE and operation.target_id
            else None
        )
        kept = {entry["class_id"] for entry in getattr(current, "distinguish_from", [])}
        for entry in normalize_distinguish_from(entries):
            class_id = entry["class_id"]
            if _is_ref(class_id):
                ref_kind = refs.get(class_id[1:])
                if ref_kind is None:
                    raise _Invalid(
                        "unknown_ref",
                        f"distinguish_from {class_id} names no create earlier in the proposal",
                    )
                if ref_kind is not K.CLASS:
                    raise _Invalid(
                        "endpoint_not_found",
                        f"distinguish_from {class_id} is a {ref_kind.value}, not a class",
                    )
                continue
            if class_id not in kept and self._load(K.CLASS, class_id) is None:
                raise _Invalid(
                    "endpoint_not_found",
                    f"distinguish_from names {class_id}, not an existing class",
                )

    def _check_class_move(self, operation: ProposedOperation, cls: Any) -> None:
        """A class changing scheme also names its new parent (or None) and has no subclasses."""
        if "concept_scheme_id" not in operation.fields:
            return
        if "parent_class_id" not in operation.fields:
            raise _Invalid(
                "missing_field",
                "A class moving to another scheme needs parent_class_id (a class in "
                "that scheme, or null)",
            )
        if self._repo.list_classes(parent_class_id=cls.id, limit=1):
            raise _Invalid("invalid", "A class with subclasses can't move to another scheme")
        parent_id = operation.fields["parent_class_id"]
        scheme_id = operation.fields["concept_scheme_id"]
        if parent_id is None or _is_ref(parent_id) or _is_ref(scheme_id):
            return
        parent = self._repo.get_class(parent_id)
        if parent is not None and parent.concept_scheme_id != scheme_id:
            raise _Invalid("invalid", f"parent_class_id {parent_id} is not in scheme {scheme_id}")

    @staticmethod
    def _check_conflicts(
        operation: ProposedOperation,
        touched: dict[tuple[str, str], int],
        deleted: dict[str, int],
    ) -> None:
        """
        No two operations touch the same field of one target, and a deleted target
        appears in no other operation: the later one would always be stale (or,
        for anchored edits of one text, belongs in the same list of edits).
        """
        found = ProposalService._conflict(operation, touched, deleted)
        if found is not None:
            raise _Invalid("conflicting_op", found[1])

    @staticmethod
    def _conflict(
        operation: ProposedOperation,
        touched: dict[tuple[str, str], int],
        deleted: dict[str, int],
    ) -> tuple[int, str] | None:
        """
        The earlier operation (seq, and why) this one conflicts with, given
        those before it in seq order; None, and it is recorded, when it doesn't.
        """
        target = operation.target_id
        if target is None:
            return None
        if target in deleted:
            return deleted[target], f"seq {deleted[target]} already deletes {target}"
        if operation.op is OperationType.MERGE:
            # The merged individuals are deleted by it: nothing earlier changes them, nothing later does
            for merged_id in operation.fields["merged_ids"]:
                earlier = sorted({seq for (t, _), seq in touched.items() if t == merged_id})
                if merged_id in deleted:
                    return (
                        deleted[merged_id],
                        f"seq {deleted[merged_id]} already deletes {merged_id}",
                    )
                if earlier:
                    return earlier[0], f"{merged_id} is also changed by seq {earlier[0]}"
                deleted[merged_id] = operation.seq
        if operation.op is OperationType.DELETE:
            earlier = sorted({seq for (t, _), seq in touched.items() if t == target})
            if earlier:
                return earlier[0], f"{target} is also changed by seq {earlier[0]}"
            deleted[target] = operation.seq
            return None
        for name in operation.fields if operation.op is not OperationType.MERGE else ():
            if (target, name) in touched:
                seq = touched[(target, name)]
                return seq, f"seq {seq} already changes {name} of {target}"
        if operation.op is not OperationType.MERGE:  # merges into one survivor don't collide
            for name in operation.fields:
                touched[(target, name)] = operation.seq
        return None

    # -------------------------------------------------------------------- apply

    def apply(
        self,
        proposal_id: str,
        operation_ids: Iterable[str],
        force_stale: Iterable[str] = (),
        edits: Mapping[str, dict[str, Any]] | None = None,
        resolutions: Mapping[str, InUseResolution] | None = None,
        decided_by: str = DECIDED_BY_USER,
        chosen_alternatives: Mapping[str, dict[str, Any]] | None = None,
        review_ms: Mapping[str, int] | None = None,
        annotations: Mapping[str, Mapping[str, Any]] | None = None,
        amended_at: Mapping[str, datetime | None] | None = None,
    ) -> ChangeProposal:
        """
        Apply the chosen operations, in seq order, under the proposal's run id.
        One exception: a chosen mapping-rule fix whose seq comes after the change
        it unblocks runs just ahead of that change (#1865; see `_fixes_first`).

        Each operation that applies records a decision (see `domain.versioning.gold`)
        by decided_by: applied, or applied_with_edits when edited.

        Pending and failed operations can be applied (a failed one again, e.g.
        with force_stale after a target_changed). Each records its own outcome:
        applied with the entity it made or changed, or failed with a reason
        (target_changed, target_missing, unresolved_ref, invalid_edit,
        invalid_evidence: a source passage that can't be stored, refused,
        domain_range_mismatch: a relationship whose ends don't fit its type,
        error). Operations already applied stay applied when a later one fails.
        Property-definition creates and updates are also checked by the rules
        that govern them, if any (refused).

        A reviewer can correct a property-definition update or delete before
        applying it: its edit is the complete set of fields to apply, as an
        update, instead of the proposed ones (an edited delete keeps its seq and
        applies as an update). The edit is checked like a proposed update, then
        by the rules that govern its target, if any; a problem fails only that
        operation (invalid_edit). Staleness still compares the proposed base,
        so fields only the edit touches are not checked for it. An applied edit
        is recorded as the operation's applied_fields, and its scope is
        recomputed from them; a failed one records nothing, so applying the
        operation again without an edit applies it as proposed.

        A reviewer can also correct an individual create before applying it:
        its edit sets only title (non-empty text), class_ids (a non-empty list
        of class ids) and/or data_properties, each replacing the proposed value.
        The individual is created with the proposed fields overridden by the
        edit, which are checked as a proposed individual create is (the classes
        exist and are in the proposal's taxonomy, the data_properties fit them);
        a problem fails only that operation (invalid_edit). An individual
        update's edit sets only data_properties, which replace the proposed
        ones and are checked against the individual's classes the same way
        (#2194); it is recorded like a property edit (applied_fields, base and
        scope from the applied values). Its applied_fields
        are the merged fields, so its decision reads the proposed class and
        title before and the applied ones after. Its evidence passages are
        recorded as for an unedited create, and later operations' "$ref" to it
        point at the individual it created (a relationship's ends are checked
        against its type's domain and range as usual).

        A relationship-type (property) delete that relationships still use fails
        as proposed (in use). A resolution lets it apply: move those
        relationships to another type (each must fit its domain and range,
        inheritance-aware, allow its attributes and not duplicate one, or
        nothing moves; a type whose domain and range are the deleted type's
        reversed takes each with its ends swapped), or delete them too; then the
        type is deleted. The steps run through OntologyService in one
        transaction under the proposal's run, so a failing step keeps none of
        them (unresolvable, or the step's error) and Revert restores the type
        and its relationships together. An applied resolution is recorded with
        the relationships it moved or deleted; a failed one records nothing,
        like an edit.

        A relationship-type update (proposed or edited) migrates the
        relationships using the type in the same transaction: one that
        reverses its domain and range swaps the ends of each in place (same id,
        attributes and provenance); a rename keeps them as they are. A
        retarget (another pair of classes) of a type relationships use needs a
        resolution, as an in-use delete does: move them to another type or
        delete them first (only a retarget takes one; see `in_use_blockers`).
        Each applied property create, update and delete records what it did
        to the type and its relationships as its type_change, which its schema
        change record is read from (`domain.versioning.change_records`).
        Revert undoes the update and the migration together.

        Args:
            proposal_id: The proposal
            operation_ids: The operations to apply
            force_stale: Operations to apply even if their target changed since proposed
            edits: Operation id -> the fields to apply instead of the proposed ones
            resolutions: Operation id -> how to resolve the relationships still
                using the relationship type a delete removes, or a retarget
                no longer fits
            decided_by: Who decided: "user" (a reviewer), "policy" (auto-apply)
                or an agent source
            chosen_alternatives: Operation id -> the alternative the reviewer
                chose over the proposal's pick, recorded in its decision when
                it applies. For an individual create, {"kind": "existing",
                "entity_id"} naming one of its near matches applies it as that
                individual: nothing is created, and later operations' "$ref"
                to it point at the existing individual (any other alternative
                needs the edit that applies it)
            review_ms: Operation id -> the milliseconds the reviewer spent on
                it, recorded in its decision
            annotations: Operation id -> what the reviewer notes for gold,
                {tier?: "core" | "supporting", also_defensible?: [class id]},
                recorded in its decision
            amended_at: Operation id -> the amended_at the reviewer saw (None:
                as first proposed). An operation its proposer amended since is
                refused, so nobody approves a version they never read (#1624)

        An applied individual, relationship or class operation whose evidence
        locates passages in a source records each as an EntitySource of the
        entity it made or changed, or of the existing individual a near match
        chose (see `domain.versioning.provenance`); revert removes them.

        Returns:
            The proposal with updated outcomes

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If the proposal is reverted, or an operation
                is already applied, rejected or withdrawn, or was amended since
                the reviewer read it (amended_at); nothing is applied
            ValueError: If an operation id is not in the proposal, or an edit is
                misplaced (its operation isn't being applied or isn't a property
                update or delete, an individual create or update or a
                relationship create, it is empty, it points at a "$ref", an
                individual create's sets anything but a non-empty title,
                class_ids or data_properties, or an individual update's
                anything but data_properties), or a
                resolution is (its operation isn't being applied, isn't a
                property delete or update), or a chosen alternative is (its
                operation isn't being applied, it is empty, it is an
                "existing" one the operation doesn't list, an "existing" one
                with an edit, or another kind without an edit), or review_ms
                names an operation not being applied or isn't a non-negative
                integer, or an annotation names an operation not being
                applied, has another key, an unknown tier, or a class that
                isn't the taxonomy's; nothing is applied
        """
        with self._lock(proposal_id):
            return self._apply_unlocked(
                proposal_id,
                operation_ids,
                force_stale,
                edits,
                resolutions,
                decided_by,
                chosen_alternatives,
                review_ms,
                annotations,
                amended_at=amended_at,
            )

    def _apply_unlocked(
        self,
        proposal_id: str,
        operation_ids: Iterable[str],
        force_stale: Iterable[str],
        edits: Mapping[str, dict[str, Any]] | None,
        resolutions: Mapping[str, InUseResolution] | None,
        decided_by: str,
        chosen_alternatives: Mapping[str, dict[str, Any]] | None,
        review_ms: Mapping[str, int] | None,
        annotations: Mapping[str, Mapping[str, Any]] | None = None,
        comparisons: Mapping[str, dict[str, Any]] | None = None,
        amended_at: Mapping[str, datetime | None] | None = None,
    ) -> ChangeProposal:
        """
        `apply`, under the proposal's lock, which the caller holds. comparisons:
        operation id -> the comparison record its decision keeps (decide_copies).
        """
        comparisons = comparisons or {}
        proposal = self._get(proposal_id)
        _refuse_closed(proposal)
        chosen = self._fixes_first(proposal, self._chosen(proposal, operation_ids, "apply"))
        _refuse_amended_since(chosen, amended_at)
        edits = dict(edits or {})
        self._check_edits_placed(chosen, edits)
        resolutions = dict(resolutions or {})
        self._check_resolutions_placed(proposal, chosen, edits, resolutions)
        alternatives = dict(chosen_alternatives or {})
        self._check_alternatives_placed(proposal, chosen, edits, alternatives)
        flagged = self._duplicates_before_apply(proposal, chosen, edits, alternatives)
        times = _checked_review_ms(chosen, review_ms, "applied")
        notes = self._checked_annotations(chosen, annotations, proposal.taxonomy_id, "applied")
        schema_changes = self._schema_changes_of(proposal.id, chosen, notes)
        recorded: list[ProposalDecision] = []
        force = set(force_stale)
        refs = {o.ref: o for o in proposal.operations if o.ref}

        proposed = {o.id: proposed_snapshot(o) for o in chosen}
        previous_run = get_current_batch_run_id()
        set_batch_run_context(proposal.id)
        try:
            for operation in chosen:
                forced = operation.id in force
                resolution = resolutions.get(operation.id)
                # Per operation: relationship deletes applied earlier in this call are gone.
                covered = self._covered(proposal)
                alternative = alternatives.get(operation.id)
                # Built before anything is written, so a passage that can't be
                # stored fails the operation instead of failing after its change.
                try:
                    passages = self._passages(proposal.id, operation)
                    invalid = None
                except ValueError as exc:
                    passages, invalid = [], _ApplyFailed(INVALID_EVIDENCE, str(exc))
                if invalid is not None:
                    self._record_outcome(operation, proposal.id, _raising(invalid))
                elif alternative is not None and _is_existing(alternative):
                    match = operation.alternative(alternative.get("entity_id"))
                    if match is None:
                        # Found since it was proposed (possible_duplicates): the
                        # card now offers it, which is what makes it "matched".
                        match = {
                            "kind": AlternativeKind.EXISTING.value,
                            "entity_id": alternative["entity_id"],
                            "similarity": alternative.get("similarity"),
                        }
                        operation.alternatives = [*operation.alternatives, match]
                        self._proposals.amend_operations(proposal.id, [operation])
                    # Gold keeps the near match as proposed, similarity and all.
                    alternatives[operation.id] = dict(match)
                    self._apply_match(operation, alternative["entity_id"], proposal)
                elif (
                    operation.id in edits
                    and operation.kind is K.INDIVIDUAL
                    and operation.op is OperationType.UPDATE
                ):
                    self._apply_edited_individual_update(
                        proposal, operation, edits[operation.id], refs, forced
                    )
                elif operation.id in edits and operation.kind is K.INDIVIDUAL:
                    self._apply_edited_create(proposal, operation, edits[operation.id], refs)
                elif operation.id in edits and operation.kind is K.RELATIONSHIP:
                    self._apply_edited_relationship(proposal, operation, edits[operation.id], refs)
                elif operation.id in edits:
                    self._apply_edited(
                        proposal, operation, edits[operation.id], forced, resolution, covered
                    )
                elif resolution is not None and operation.op is OperationType.DELETE:
                    self._apply_resolved(operation, resolution, refs, proposal.id, forced, covered)
                else:
                    self._apply_one(operation, refs, proposal, forced, resolution, covered)
                decisions = []
                if operation.status is OperationStatus.APPLIED:
                    decisions.append(
                        decision_of(
                            proposal,
                            operation,
                            decided_by,
                            datetime.now(timezone.utc),
                            proposed[operation.id],
                            chosen_alternative=alternatives.get(operation.id),
                            review_ms=times.get(operation.id),
                            annotations=notes.get(operation.id),
                            comparison=comparisons.get(operation.id),
                        )
                    )
                sources = []
                if operation.status is OperationStatus.APPLIED and operation.result_entity_id:
                    sources = [replace(p, entity_id=operation.result_entity_id) for p in passages]
                    if operation.op is OperationType.MERGE:
                        sources += self._merged_sources(proposal.id, operation)
                if sources and self._sources is not None:
                    # The outcome and the provenance it records commit together.
                    with self._atomic():
                        self._proposals.save_operations(proposal.id, [operation], decisions)
                        self._sources.add(sources)
                else:
                    self._proposals.save_operations(proposal.id, [operation], decisions)
                recorded += decisions
        finally:
            set_batch_run_context(previous_run)
        self._record_schema_changes(proposal, recorded, schema_changes)

        proposal.settle_status()
        self._proposals.set_status(proposal.id, proposal.status)
        self._reversal_decided(proposal, decided_by)
        applied = self._get(proposal_id)
        for operation in applied.operations:
            operation.possible_duplicates = flagged.get(operation.id, [])
        return applied

    # ------------------------------------------------------- reviewer additions

    def add_individual(
        self,
        proposal_id: str,
        title: str,
        class_ids: Sequence[str],
        passage: Mapping[str, Any],
        decided_by: str = DECIDED_BY_USER,
        review_ms: int | None = None,
        annotation: Mapping[str, Any] | None = None,
    ) -> ChangeProposal:
        """
        Add an individual the extraction missed to its proposal, as the
        reviewer found it in the proposal's source, and apply it.

        The proposal must be an extraction from a source with a dataset, and
        neither reverted, landed, nor superseded by a newer extraction of its
        source. A done proposal takes the addition too: it reopens until the
        added operation applies. The addition is an
        individual create with the next seq, the title and classes given, and
        the passage as its evidence ({source_id, page, start, end, quote}, the
        shape an extraction stores). It is checked as a proposed individual
        create is, its classes also being classes of the proposal's taxonomy
        that are not derived, none of which has an individual of its title in
        the dataset (duplicate_title); the passage is in the proposal's source and, when
        the source's text can be read, its quote is the text at [start, end).
        It is marked added_by_reviewer, then applied as `apply` applies any
        operation: into the proposal's dataset, recording its passage as
        provenance and an applied decision flagged as added (with review_ms).
        A failed apply (an unforeseen failure: the checks catch the
        predictable ones) leaves it failed, like any operation.

        Args:
            passage: {source_id, start, end, quote}: offsets into the source's text
            decided_by: Who decided
            review_ms: The milliseconds the reviewer spent on it
            annotation: What the reviewer notes for gold (e.g. its tier), as
                `apply`'s annotations take, recorded in its decision

        Returns:
            The proposal, with the added operation and its outcome

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If the proposal is reverted, landed or
                superseded, is not an extraction from a source, or has no dataset
            ProposalValidationError: If the title, a class or the passage is
                invalid; nothing is added
            ValueError: If review_ms isn't a non-negative integer, or the
                annotation is invalid; nothing is added
        """
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            self._check_takes_additions(proposal)
            seq = max((o.seq for o in proposal.operations), default=0) + 1
            if seq > MAX_SEQ:
                raise ChangeProposalStateError(f"Change proposal {proposal_id} is full")
            try:
                if not isinstance(title, str) or not title.strip():
                    raise _Invalid("missing_field", "An added individual needs a title")
                evidence = self._added_passage(proposal, passage)
                draft = OperationDraft(
                    seq=seq,
                    op=OperationType.CREATE,
                    kind=K.INDIVIDUAL,
                    fields={"title": title, "class_ids": list(class_ids)},
                    evidence=[evidence],
                )
                operation = self._validated(draft, {})
                self._check_dataset(operation, proposal.dataset_id)
                self._check_added_classes(operation, proposal.taxonomy_id)
                self._check_added_title(operation, proposal.dataset_id)
            except _Invalid as exc:
                raise ProposalValidationError([OperationError(seq, exc.code, exc.message)]) from exc
            operation.added_by_reviewer = True
            times = _checked_review_ms(
                [operation], {operation.id: review_ms} if review_ms is not None else None, "added"
            )
            notes = self._checked_annotations(
                [operation],
                {operation.id: annotation} if annotation is not None else None,
                proposal.taxonomy_id,
                "added",
            )
            self._proposals.add_operations(proposal.id, [operation])
            if proposal.status is ProposalStatus.DONE:
                # Undecided again until the added operation applies (see settle_status).
                self._proposals.set_status(proposal.id, ProposalStatus.OPEN)
            return self._apply_unlocked(
                proposal.id, [operation.id], (), None, None, decided_by, None, times, notes
            )

    def split(
        self,
        proposal_id: str,
        operation_id: str,
        parts: Sequence[str],
        carry: Mapping[str, Sequence[int]] | None = None,
        decided_by: str = DECIDED_BY_USER,
        review_ms: int | None = None,
    ) -> ChangeProposal:
        """
        Split an individual create that names several things ("Torx T20, T25")
        into one individual per part, as the reviewer names them (#1679).

        The proposal takes it as it takes an added element (see
        `add_individual`). The operation must be an individual create, pending
        or failed, or already decided (applied, applied as a near match, or
        rejected, a split included): a decided one is reopened first, as
        `reopen` does (what its apply did undone, its decisions superseded and
        kept, the operations depending on it reopened, an earlier split of it
        undone), under the same lock and in the same transaction as the split,
        so a refusal changes nothing (#2137). Each part becomes an individual
        create with the next seq, the part's title, the operation's classes
        (for an accepted one, the classes it was accepted with, a correction
        included) and its evidence (the source quote), marked
        added_by_reviewer and split_from the operation, and is applied at
        once, as an added element is. The operation is rejected with reason_code split (its decision
        carries review_ms), its note naming the parts.

        Each pending or failed relationship create of the proposal that names
        the operation by "$ref" (after the reopen, for a decided one) is
        carried over: for each part `carry` gives it (part indexes; every part
        when it isn't named), a copy naming that part instead, pending,
        split_from the relationship. The relationship itself is rejected with
        reason_code split and no decision: nobody judged it, and its copies
        take the decisions. Reopening the operation undoes the split (see
        `reopen`).

        Args:
            parts: The parts' titles, at least two, each distinct
            carry: Relationship operation id -> the indexes into parts it is
                carried to
            decided_by: Who decided (and, for a decided operation, who reopened it)
            review_ms: The milliseconds the reviewer spent on the split

        Returns:
            The proposal, with the parts applied and the relationships carried

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: As for `add_individual`, or the operation
                is withdrawn, or reopening it is refused (see `reopen`)
            ProposalValidationError: If a part is invalid (as an added
                individual is: duplicate_title, a derived class); nothing changes
            ValueError: If the operation is not in the proposal or is not an
                individual create, the parts are fewer than two, blank or
                repeated, carry names an operation that isn't one of its
                relationships or a part that isn't there, or review_ms is
                invalid; nothing changes
            RevertConflictError, RevertRefusedError: From reopening a decided
                operation, when something outside the proposal uses what it
                created; nothing changes
        """
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            self._check_takes_additions(proposal)
            original = next((o for o in proposal.operations if o.id == operation_id), None)
            if original is None or original.status not in (
                OperationStatus.APPLIED,
                OperationStatus.REJECTED,
            ):
                made = self._split_unlocked(
                    proposal, operation_id, parts, carry, decided_by, review_ms
                )
            else:
                # Decided (#2137): what doesn't depend on the reopen is checked first.
                _check_splits(original)
                _split_titles(parts)
                _checked_review_ms(
                    [original],
                    {original.id: review_ms} if review_ms is not None else None,
                    "split",
                )
                # The parts take the classes it was accepted with, a correction
                # included, which the reopen clears.
                accepted = {**original.fields, **(original.applied_fields or {})}
                class_ids = list(accepted["class_ids"])
                made = []

                def split_reopened() -> None:
                    made.extend(
                        self._split_unlocked(
                            self._get(proposal_id),
                            operation_id,
                            parts,
                            carry,
                            decided_by,
                            review_ms,
                            class_ids,
                        )
                    )

                self._reopen_unlocked(proposal, [operation_id], decided_by, then=split_reopened)
            return self._apply_unlocked(proposal_id, made, (), None, None, decided_by, None, None)

    def _split_unlocked(
        self,
        proposal: ChangeProposal,
        operation_id: str,
        parts: Sequence[str],
        carry: Mapping[str, Sequence[int]] | None,
        decided_by: str,
        review_ms: int | None,
        class_ids: Sequence[str] | None = None,
    ) -> list[str]:
        """
        `split` of an undecided operation, under the lock, up to applying the
        parts: records the parts, the carried relationships and the original's
        rejection. The parts take `class_ids`, or the operation's proposed
        classes when it isn't given. Returns the parts' operation ids, to apply.
        """
        [original] = self._chosen(proposal, [operation_id], "split")
        _check_splits(original)
        titles = _split_titles(parts)
        relationships = _split_relationships(proposal, original)
        targets = _split_carry(relationships, carry, len(titles))
        times = _checked_review_ms(
            [original],
            {original.id: review_ms} if review_ms is not None else None,
            "split",
        )

        seq = max((o.seq for o in proposal.operations), default=0)
        if seq + len(titles) + sum(len(t) for t in targets.values()) > MAX_SEQ:
            raise ChangeProposalStateError(f"Change proposal {proposal.id} is full")
        used = {o.ref for o in proposal.operations if o.ref}
        known = {o.ref: o.kind for o in proposal.operations if o.ref}
        made: list[ProposedOperation] = []
        for title in titles:
            seq += 1
            ref = _free_ref(f"{original.ref or 'split'}_part", used)
            try:
                draft = OperationDraft(
                    seq=seq,
                    op=OperationType.CREATE,
                    kind=K.INDIVIDUAL,
                    ref=ref,
                    fields={
                        "title": title,
                        "class_ids": list(
                            original.fields["class_ids"] if class_ids is None else class_ids
                        ),
                    },
                    evidence=[dict(e) for e in original.evidence],
                )
                part = self._validated(draft, known)
                self._check_dataset(part, proposal.dataset_id)
                self._check_added_classes(part, proposal.taxonomy_id)
                self._check_added_title(part, proposal.dataset_id)
            except _Invalid as exc:
                raise ProposalValidationError([OperationError(seq, exc.code, exc.message)]) from exc
            part.added_by_reviewer = True
            part.split_from = original.id
            known[ref] = K.INDIVIDUAL
            made.append(part)
        parts_made = list(made)
        named = f"{_REF_PREFIX}{original.ref}"
        for relationship in relationships:
            for index in targets[relationship.id]:
                seq += 1
                fields = {
                    name: (
                        f"{_REF_PREFIX}{parts_made[index].ref}"
                        if name in _ENDS and value == named
                        else value
                    )
                    for name, value in relationship.fields.items()
                }
                made.append(
                    ProposedOperation(
                        seq=seq,
                        op=relationship.op,
                        kind=relationship.kind,
                        fields=fields,
                        base=dict(relationship.base),
                        rationale=relationship.rationale,
                        notes=relationship.notes,
                        evidence=[dict(e) for e in relationship.evidence],
                        probability=relationship.probability,
                        scope=relationship.scope,
                        split_from=relationship.id,
                    )
                )

        original.status = OperationStatus.REJECTED
        original.reason = "split into " + "; ".join(titles)
        original.reason_code = RejectionReason.SPLIT
        for relationship in relationships:
            relationship.status = OperationStatus.REJECTED
            relationship.reason = f"carried over to the parts of seq {original.seq}"
            relationship.reason_code = RejectionReason.SPLIT
        decision = decision_of(
            proposal,
            original,
            decided_by,
            datetime.now(timezone.utc),
            review_ms=times.get(original.id),
        )
        with self._atomic():
            self._proposals.add_operations(proposal.id, made)
            self._proposals.save_operations(proposal.id, [original], [decision])
            if relationships:
                self._proposals.save_operations(proposal.id, relationships)
        return [p.id for p in parts_made]

    def _checked_annotations(
        self,
        chosen: list[ProposedOperation],
        annotations: Mapping[str, Mapping[str, Any]] | None,
        taxonomy_id: str,
        action: str,
    ) -> dict[str, dict[str, Any]]:
        """
        Review annotations for operations in this call: {tier?, also_defensible?,
        schema_change?}, a tier of ANNOTATION_TIERS, classes of the taxonomy and
        a SchemaChange (#2131). Empty ones are dropped.

        Raises:
            ValueError: Naming the first misplaced or invalid one
        """
        found = dict(annotations or {})
        ids = {o.id for o in chosen}
        misplaced = sorted(i for i in found if i not in ids)
        if misplaced:
            raise ValueError(f"Annotations for operations not being {action}: {misplaced}")
        checked: dict[str, dict[str, Any]] = {}
        for operation_id, annotation in found.items():
            if not isinstance(annotation, Mapping):
                raise ValueError(f"The annotation for {operation_id} must be an object")
            unknown = sorted(set(annotation) - ANNOTATION_KEYS)
            if unknown:
                raise ValueError(
                    f"The annotation for {operation_id} takes only tier, also_defensible and"
                    f" schema_change, not {unknown}"
                )
            kept: dict[str, Any] = {}
            tier = annotation.get("tier")
            if tier is not None:
                if tier not in ANNOTATION_TIERS:
                    raise ValueError(
                        f"The annotation for {operation_id}: tier must be one of"
                        f" {', '.join(ANNOTATION_TIERS)}, not {tier!r}"
                    )
                kept["tier"] = tier
            defensible = annotation.get("also_defensible")
            if defensible is not None:
                if not isinstance(defensible, list) or not all(
                    isinstance(c, str) for c in defensible
                ):
                    raise ValueError(
                        f"The annotation for {operation_id}: also_defensible must be a list"
                        " of class ids"
                    )
                outside = [
                    c for c in defensible if self._taxonomies((K.CLASS,), c) != {taxonomy_id}
                ]
                if outside:
                    raise ValueError(
                        f"The annotation for {operation_id}: {outside} are not classes of the"
                        " taxonomy"
                    )
                if defensible:
                    kept["also_defensible"] = list(dict.fromkeys(defensible))
            if annotation.get(SCHEMA_CHANGE) is not None:
                try:
                    kept[SCHEMA_CHANGE] = SchemaChange.from_json(annotation[SCHEMA_CHANGE])
                except ValueError as exc:
                    raise ValueError(f"The annotation for {operation_id}: {exc}") from None
            if kept:
                checked[operation_id] = kept
        return checked

    # ------------------------------------------------------ schema changes (#2131)

    def flag_schema_change(
        self,
        proposal_id: str,
        operation_id: str,
        change: SchemaChange,
        flagged_by: str = DECIDED_BY_USER,
    ) -> ProposalDecision:
        """
        Record that the schema needs to change for an operation already decided
        (#2131): a reviewer claim on the taxonomy, linked from the decision's
        annotations. The decision itself stands (the element stays decided
        under today's schema). Flagging again replaces the claim's text and the
        link; a mistaken flag is closed by judging its claim "not a defect".
        flagged_by is who flags it: "user" (a person) makes a reviewer claim,
        anything else an agent's claim naming that agent.

        Returns:
            The decision, with its annotations as they now are

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ValueError: If the operation is not in the proposal
            ChangeProposalStateError: If the operation has no standing decision
                (decide it first), or this service can't record claims
        """
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            operation = next((o for o in proposal.operations if o.id == operation_id), None)
            if operation is None:
                raise ValueError(f"Change proposal {proposal.id} has no operation {operation_id}")
            standing = self._proposals.list_decisions(
                DecisionFilter(proposal_id=proposal.id, operation_ids=(operation_id,))
            )
            if not standing:
                raise ChangeProposalStateError(
                    f"seq {operation.seq} of change proposal {proposal.id} is not decided;"
                    " apply or reject it first (it is still decided under today's schema)"
                )
            return self._record_schema_change(proposal, operation, standing[-1], change, flagged_by)

    def _schema_changes_of(
        self,
        proposal_id: str,
        chosen: list[ProposedOperation],
        notes: dict[str, dict[str, Any]],
    ) -> dict[str, SchemaChange]:
        """
        Take the schema changes given with this call's annotations out of them
        (they are recorded once the decisions are, see _record_schema_changes),
        and carry the flag of an operation decided again after a reopen: its
        superseded decision's schema_change link goes on the new decision, so
        the claim it names stays linked. A schema change given now wins.
        """
        given = {
            op_id: note.pop(SCHEMA_CHANGE)
            for op_id, note in list(notes.items())
            if SCHEMA_CHANGE in note
        }
        if given and self._claim_service is None:
            raise ChangeProposalStateError(
                "This service can't record claims, so it can't record a schema change"
            )
        for op_id in [i for i, note in notes.items() if not note]:
            del notes[op_id]
        undecided = {o.id for o in chosen} - set(given)
        if undecided:
            carried: dict[str, dict[str, Any]] = {}
            # Oldest first, so the latest flag of each operation wins.
            for decision in self._proposals.list_decisions(
                DecisionFilter(
                    proposal_id=proposal_id,
                    operation_ids=tuple(sorted(undecided)),
                    include_superseded=True,
                )
            ):
                link = (decision.annotations or {}).get(SCHEMA_CHANGE)
                if decision.superseded_at and link:
                    carried[decision.operation_id] = dict(link)
            for op_id, link in carried.items():
                notes.setdefault(op_id, {})[SCHEMA_CHANGE] = link
        return given

    def _record_schema_changes(
        self,
        proposal: ChangeProposal,
        decisions: Sequence[ProposalDecision],
        changes: Mapping[str, SchemaChange],
    ) -> None:
        """
        Record the schema changes given for the operations these decisions
        decided, each flagged by whoever made its decision.
        """
        if not changes:
            return
        operations = {o.id: o for o in proposal.operations}
        for decision in decisions:
            change = changes.get(decision.operation_id)
            if change is not None:
                self._record_schema_change(
                    proposal,
                    operations[decision.operation_id],
                    decision,
                    change,
                    decision.decided_by,
                )

    def _record_schema_change(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        decision: ProposalDecision,
        change: SchemaChange,
        flagged_by: str,
    ) -> ProposalDecision:
        """
        The claim that the schema needs to change, keyed decision:<id>#schema
        with the decision's note (its reason, as a split of the reason records
        it, so neither overwrites the other's), and the decision's link to it,
        written together. Its note source follows who flagged it: a person's
        flag is a reviewer claim, an agent's is an agent claim naming the agent.
        """
        if self._claim_service is None:
            raise ChangeProposalStateError(
                "This service can't record claims, so it can't record a schema change"
            )
        claims = self._claim_service
        taxonomy_id = proposal.taxonomy_id
        resolver = EntityRefResolver(self._repo, lambda ids: claims.in_taxonomy(taxonomy_id, ids))
        resolved = [(ref, resolver.resolve(ref)) for ref in change.affected_ids]
        subject = None
        if operation.kind in (K.SCHEME, K.CLASS, K.PROPERTY, K.ATTRIBUTE) and operation.target_id:
            subject = operation.target_id
        key = schema_change_key(decision.id)
        by_person = flagged_by == DECIDED_BY_USER
        claim = Claim(
            taxonomy_id=taxonomy_id,
            key=key,
            text=change.text,
            note_ref=decision_note_ref(decision.id),
            note_source=NoteSource.REVIEWER if by_person else NoteSource.AGENT,
            note_agent=None if by_person else flagged_by,
            # The note is the decision's reason, as a split of it records it.
            note_text=decision.reason,
            subject_id=subject,
            affected_ids=[entity_id for _, entity_id in resolved if entity_id],
            unresolved_refs=[ref for ref, entity_id in resolved if not entity_id],
            proposed_change=change.proposed_change,
        )
        with self._atomic():
            stored = claims.submit(taxonomy_id, [claim])[0]
            annotations = {
                **(decision.annotations or {}),
                SCHEMA_CHANGE: change.link(stored.id, key),
            }
            self._proposals.set_decision_annotations(decision.id, annotations)
        _logger.info(
            "Schema change flagged by %s on proposal %s operation %s (decision %s): claim %s",
            flagged_by,
            proposal.id,
            operation.id,
            decision.id,
            key,
        )
        return replace(decision, annotations=annotations)

    @staticmethod
    def _check_takes_additions(proposal: ChangeProposal) -> None:
        """A reviewer adds only to an extraction from a source, still standing."""
        _refuse_closed(proposal)
        if proposal.landed is not None:
            raise ChangeProposalStateError(f"Change proposal {proposal.id} is landed")
        if not proposal.extracted_from_source or proposal.dataset_id is None:
            raise ChangeProposalStateError(
                f"Change proposal {proposal.id} is not an extraction of individuals from a"
                " source; only one takes an added element"
            )
        if proposal.superseded_by_extraction:
            raise ChangeProposalStateError(
                f"Change proposal {proposal.id} was superseded by a newer extraction of its"
                " source; add the element to that one"
            )

    def _check_added_title(self, operation: ProposedOperation, dataset_id: str | None) -> None:
        """
        No individual of the added one's classes has its title in the dataset:
        the clash creating it would fail on (see OntologyService.create_individual).
        """
        title = operation.fields["title"]
        for class_id in operation.fields["class_ids"]:
            existing = self._repo.list_individuals(
                class_id=class_id, limit=None, dataset_id=dataset_id
            )
            if any(individual.title == title for individual in existing):
                raise _Invalid(
                    "duplicate_title",
                    f"An individual titled '{title}' is already in class {class_id} in the"
                    " proposal's dataset",
                )

    def _added_passage(
        self, proposal: ChangeProposal, passage: Mapping[str, Any]
    ) -> dict[str, Any]:
        """
        The evidence item for a passage a reviewer adds: in the proposal's
        source, quoting its text at [start, end) when the text can be read.
        """
        if not isinstance(passage, Mapping):
            raise _Invalid("invalid_passage", "The passage must be an object")
        item: dict[str, Any] = {
            SOURCE_ID: passage.get(SOURCE_ID),
            "start": passage.get("start"),
            "end": passage.get("end"),
            "quote": passage.get("quote"),
        }
        problem = evidence_problem(item)
        if problem is None and (not isinstance(item["quote"], str) or not item["quote"].strip()):
            problem = "The passage needs a quote"
        if problem is None and item["end"] <= item["start"]:
            problem = "The passage's end must come after its start"
        if problem is not None:
            raise _Invalid("invalid_passage", problem)
        source_id: Any = (proposal.client_metadata or {}).get(SOURCE_ID)
        if item[SOURCE_ID] != source_id:
            raise _Invalid(
                "invalid_passage", f"The passage must be in the proposal's source ({source_id})"
            )
        page = None
        if self._source_repo is not None:
            source = self._source_repo.get(source_id)
            if source is None:
                raise _Invalid("invalid_passage", f"No source {source_id}")
            if source.text[item["start"] : item["end"]] != item["quote"]:
                raise _Invalid(
                    "quote_mismatch",
                    f"The source's text at [{item['start']}, {item['end']}) is not the quote",
                )
            if source.page_starts:
                page = source.page_at(item["start"])
        return {
            SOURCE_ID: source_id,
            "page": page,
            "start": item["start"],
            "end": item["end"],
            "quote": item["quote"],
        }

    def _check_added_classes(self, operation: ProposedOperation, taxonomy_id: str) -> None:
        """An added individual's classes are classes of the taxonomy, none derived."""
        for class_id in operation.fields["class_ids"]:
            cls = self._repo.get_class(class_id)
            if cls is None or self._taxonomies((K.CLASS,), class_id) != {taxonomy_id}:
                raise _Invalid(
                    "endpoint_not_found", f"class_ids {class_id} is not a class of the taxonomy"
                )
            if cls.derived:
                raise _Invalid(
                    "derived_class",
                    f"Class '{cls.title}' is derived: its individuals are computed, not added",
                )

    @staticmethod
    def _check_edits_placed(
        chosen: list[ProposedOperation], edits: dict[str, dict[str, Any]]
    ) -> None:
        """
        Each edit is a non-empty object for a property update or delete, an
        individual create or update, or a relationship create, being applied. An
        individual create's sets only a non-empty title, a non-empty list of
        class ids and/or data_properties; an individual update's sets only
        data_properties (an object of attribute identifier to value). Only a
        relationship create's edit may name another create of the proposal by
        "$ref" (one of its ends).
        """
        by_id = {o.id: o for o in chosen}
        misplaced = sorted(i for i in edits if i not in by_id)
        if misplaced:
            raise ValueError(f"Edits for operations not being applied: {misplaced}")
        for operation_id, fields in edits.items():
            operation = by_id[operation_id]
            label = f"seq {operation.seq}"
            if operation.restore:
                raise ValueError(
                    f"{label} restores a deleted entity as it was and can't be edited: apply it"
                    " as it is, or reject it"
                )
            individual_create = (
                operation.kind is K.INDIVIDUAL and operation.op is OperationType.CREATE
            )
            individual_update = (
                operation.kind is K.INDIVIDUAL and operation.op is OperationType.UPDATE
            )
            relationship_create = (
                operation.kind is K.RELATIONSHIP and operation.op is OperationType.CREATE
            )
            if (
                not individual_create
                and not individual_update
                and not relationship_create
                and (
                    operation.kind is not K.PROPERTY
                    or operation.op not in (OperationType.UPDATE, OperationType.DELETE)
                )
            ):
                raise ValueError(
                    f"{label} is a {operation.kind.value} {operation.op.value}; only a "
                    "property update or delete, an individual create or update, or a "
                    "relationship create can be edited"
                )
            if not isinstance(fields, dict) or not fields:
                raise ValueError(f"{label}: an edit needs at least one field")
            if individual_create:
                _check_individual_edit(label, fields)
            if individual_update:
                _check_individual_update_edit(label, fields)
            if relationship_create:
                _check_relationship_edit(label, fields)
            refs = sorted(
                name for name, value in fields.items() if name in ID_FIELDS and _is_ref(value)
            )
            # A relationship create's end may name an element this proposal creates by its
            # "$ref", as the proposed ends do (#1673): it resolves when that element applies.
            if refs and not relationship_create:
                raise ValueError(f"{label}: an edit can't point at a $ref ({refs})")

    def _check_alternatives_placed(
        self,
        proposal: ChangeProposal,
        chosen: list[ProposedOperation],
        edits: dict[str, dict[str, Any]],
        alternatives: dict[str, dict[str, Any]],
    ) -> None:
        """
        Each chosen alternative is non-empty, for an operation being applied:
        an "existing" one names one of the operation's near matches, or an
        individual that came to resemble it since (see `possible_duplicates`),
        which must exist in the proposal's dataset; any other comes with the edit that applies it.
        """
        by_id = {o.id: o for o in chosen}
        misplaced = sorted(set(alternatives) - set(by_id))
        if misplaced:
            raise ValueError(f"Chosen alternatives for operations not being applied: {misplaced}")
        for operation_id, alternative in alternatives.items():
            if not isinstance(alternative, dict) or not alternative:
                raise ValueError(f"The chosen alternative for {operation_id} is empty")
            if _is_existing(alternative):
                operation = by_id[operation_id]
                entity_id = alternative.get("entity_id")
                if operation.alternative(entity_id) is None and not self._in_dataset(
                    entity_id, proposal.dataset_id
                ):
                    raise ValueError(
                        f"seq {operation.seq} has no near match"
                        f" {alternative.get('entity_id')!r} to choose"
                    )
                if operation_id in edits:
                    raise ValueError(f"seq {operation.seq}: a near match takes no edit")
                continue
            if operation_id not in edits:
                raise ValueError(
                    f"The chosen alternative for {operation_id} needs the edit that applies it"
                )

    def _in_dataset(self, entity_id: Any, dataset_id: str | None) -> bool:
        """An individual exists and, when the proposal has a dataset, is in it."""
        individual = self._repo.get_individual(entity_id) if isinstance(entity_id, str) else None
        return individual is not None and dataset_id in (None, individual.dataset_id)

    @staticmethod
    def _check_resolutions_placed(
        proposal: ChangeProposal,
        chosen: list[ProposedOperation],
        edits: dict[str, dict[str, Any]],
        resolutions: dict[str, InUseResolution],
    ) -> None:
        """
        Each resolution is for a property delete or update being applied (an
        edited delete applies as an update, so its resolution is a retarget's),
        and doesn't move relationships to a type the proposal also deletes. A
        delete this call applies with an edit keeps its type (it applies as an
        update), so relationships can move to it. Operations apply in seq
        order: if that edit retargets the type after the move, the retarget
        fails for want of a resolution of the moved relationships; if the edit
        fails, the moved relationships stay on the type, whose delete stays
        awaiting and blocked by them. Either way nothing is half-applied.
        """
        deleted = {
            o.target_id: o.seq
            for o in proposal.pending
            if o.kind is K.PROPERTY and o.op is OperationType.DELETE and o.id not in edits
        }
        by_id = {o.id: o for o in chosen}
        misplaced = sorted(i for i in resolutions if i not in by_id)
        if misplaced:
            raise ValueError(f"Resolutions for operations not being applied: {misplaced}")
        for operation_id in resolutions:
            operation = by_id[operation_id]
            if operation.kind is not K.PROPERTY or operation.op not in (
                OperationType.DELETE,
                OperationType.UPDATE,
            ):
                raise ValueError(
                    f"seq {operation.seq} is a {operation.kind.value} {operation.op.value}; "
                    "only a property delete or update takes a resolution"
                )
            replacement = resolutions[operation_id].replacement_property_id
            if replacement is not None and replacement in deleted:
                raise ValueError(
                    f"seq {operation.seq} moves its relationships to {replacement}, which "
                    f"seq {deleted[replacement]} deletes"
                )

    def _apply_edited(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        edit: dict[str, Any],
        forced: bool,
        resolution: InUseResolution | None = None,
        covered: Mapping[str, int] | None = None,
    ) -> None:
        """Apply a reviewer's edit of a property update or delete, as an update."""

        def run() -> str:
            self._check_fresh(operation, forced)
            fields = self._checked_edit(operation, edit)
            self._checked_edit_predicate(operation, fields)
            target_id: str = operation.target_id  # type: ignore[assignment]
            before = entity_snapshot(self._load(K.PROPERTY, target_id))
            result = self._update_type(
                operation,
                fields,
                resolution,
                proposal.id,
                lambda: self._dispatch(operation, fields, proposal, OperationType.UPDATE),
                covered,
            )
            base = {
                name: operation.base[name] if name in operation.base else before.get(name)
                for name in fields
            }
            operation.applied_fields = fields
            # Keep what the applied fields replaced, so the change reads before -> after.
            operation.base = {**operation.base, **base}
            operation.scope = classify_scope(OperationType.UPDATE, fields, base)
            return result

        self._record_outcome(operation, proposal.id, run)

    def _apply_edited_create(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        edit: dict[str, Any],
        refs: dict[str, ProposedOperation],
    ) -> None:
        """
        Apply a reviewer's edit of an individual create: create it with the
        proposed fields overridden by the edit, recorded as applied_fields.
        """

        def run() -> str:
            fields = {**operation.fields, **edit}
            self._check_individual_create_edit(operation, fields, set(edit), proposal, refs)
            values = {
                name: self._resolved(value, refs) if name in ID_FIELDS else value
                for name, value in fields.items()
            }
            result = self._dispatch(operation, values, proposal, OperationType.CREATE)
            operation.applied_fields = fields
            return result

        self._record_outcome(operation, proposal.id, run)

    def _apply_edited_relationship(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        edit: dict[str, Any],
        refs: dict[str, ProposedOperation],
    ) -> None:
        """
        Apply a reviewer's edit of a relationship create: create it with the
        proposed type and ends overridden by the edit, recorded as
        applied_fields. The edited relationship is checked as a proposed one is
        (its type and ends exist, its ends are in the proposal's dataset); its
        ends must fit the type's domain and range, as any relationship's must.
        """

        def run() -> str:
            fields = {**operation.fields, **edit}
            as_create = ProposedOperation(
                seq=operation.seq, op=OperationType.CREATE, kind=K.RELATIONSHIP, fields=fields
            )
            try:
                self._check_field_names(as_create)
                self._check_values(as_create)
                self._check_id_fields(as_create, {name: o.kind for name, o in refs.items()})
                self._check_dataset(as_create, proposal.dataset_id)
            except _Invalid as exc:
                raise _ApplyFailed(INVALID_EDIT, exc.message) from exc
            except (TypeError, ValueError) as exc:
                raise _ApplyFailed(INVALID_EDIT, str(exc)) from exc
            values = {
                name: self._resolved(value, refs) if name in ID_FIELDS else value
                for name, value in fields.items()
            }
            result = self._dispatch(operation, values, proposal, OperationType.CREATE)
            operation.applied_fields = fields
            return result

        self._record_outcome(operation, proposal.id, run)

    def _apply_edited_individual_update(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        edit: dict[str, Any],
        refs: dict[str, ProposedOperation],
        forced: bool,
    ) -> None:
        """
        Apply a reviewer's edit of an individual update (#2194): its
        data_properties replace the proposed ones, checked as proposed values
        are against the classes the individual will have (a misfit fails it as
        invalid_edit, naming the attribute), then it applies as the proposed
        update does. Staleness still compares the proposed base, so values only
        the edit touches are not checked for it. Applied, the merged fields are
        recorded as applied_fields, its base holds what the edited values
        replaced and its scope is recomputed from them; failed, the operation
        is left as proposed.
        """
        proposed_fields, proposed_base = operation.fields, dict(operation.base)
        fields = {**proposed_fields, DATA_FIELD: dict(edit[DATA_FIELD])}
        try:
            before, attributes = self._check_edited_update_values(operation, fields, refs)
        except _ApplyFailed as exc:
            self._record_outcome(operation, proposal.id, _raising(exc))
            return
        # _apply_one reads the operation's fields: lend it the edited ones for the
        # apply, so an edited update takes the proposed path (survivor, "$ref"
        # target, staleness) instead of a copy of it, and give the proposed back.
        operation.fields = fields
        try:
            self._apply_one(operation, refs, proposal, forced)
        finally:
            operation.fields = proposed_fields
        if operation.status is not OperationStatus.APPLIED:
            operation.base = proposed_base
            return
        # The base as the apply left it: rebased onto a merge survivor, if it
        # landed on one; the individual's values before for keys only the edit sets.
        touched = operation.base.get(DATA_FIELD) or {}
        base = {
            **operation.base,
            DATA_FIELD: {
                key: touched[key] if key in touched else before.get(key)
                for key in fields[DATA_FIELD]
            },
        }
        operation.applied_fields = fields
        operation.base = base
        edited = replace(operation, fields=fields, base=base)
        others = {name: value for name, value in fields.items() if name != DATA_FIELD}
        scope = classify_scope(OperationType.UPDATE, others, base)
        data_scope = self._data_scope(edited, attributes)
        operation.scope = data_scope if data_scope.rank > scope.rank else scope

    def _check_edited_update_values(
        self,
        operation: ProposedOperation,
        fields: dict[str, Any],
        refs: dict[str, ProposedOperation],
    ) -> tuple[dict[str, Any], dict[str, AttributeDefinition]]:
        """
        An edited individual update's data_properties fit the attributes of the
        classes its individual will have (the update's class_ids, else its own),
        own or inherited; a value may be removed (None) only where the
        individual has one or an attribute defines it. Returns the individual's
        values before the update and those attributes. An individual that isn't
        there is left for the apply to fail (target missing).

        Raises:
            _ApplyFailed: invalid_edit, naming the attribute and why
        """
        target_id = self._survivor(self._resolved(operation.target_id, refs))
        target = self._repo.get_individual(target_id)
        if target is None:
            return {}, {}
        as_update = ProposedOperation(
            seq=operation.seq,
            op=OperationType.UPDATE,
            kind=K.INDIVIDUAL,
            target_id=target_id,
            fields=fields,
        )
        try:
            attributes = self._check_data_proposed(as_update, target)
        except _Invalid as exc:
            raise _ApplyFailed(INVALID_EDIT, exc.message) from exc
        return _data_values(entity_snapshot(target).get(DATA_FIELD)), attributes

    def _check_individual_create_edit(
        self,
        operation: ProposedOperation,
        fields: dict[str, Any],
        edited: set[str],
        proposal: ChangeProposal,
        refs: dict[str, ProposedOperation],
    ) -> None:
        """
        An edited individual create, checked as a proposed one is: its fields
        and values, its classes exist (and, edited, are in the proposal's
        taxonomy), and its data_properties (edited or proposed) fit its classes
        (edited or proposed), none null.

        Raises:
            _ApplyFailed: invalid_edit, naming the first problem
        """
        try:
            as_create = ProposedOperation(
                seq=operation.seq, op=OperationType.CREATE, kind=K.INDIVIDUAL, fields=fields
            )
            self._check_field_names(as_create)
            self._check_values(as_create)
            self._check_id_fields(as_create, {name: o.kind for name, o in refs.items()})
            if "class_ids" in edited:
                outside = [
                    class_id
                    for class_id in fields["class_ids"]
                    if self._taxonomies((K.CLASS,), class_id) != {proposal.taxonomy_id}
                ]
                if outside:
                    raise _Invalid(
                        "endpoint_not_found",
                        f"class_ids {outside} are not classes of the proposal's taxonomy",
                    )
            if DATA_FIELD in fields and edited & {"class_ids", DATA_FIELD}:
                # The values (edited or proposed) fit the classes (edited or proposed).
                self._check_data_proposed(as_create, None)
        except _Invalid as exc:
            raise _ApplyFailed(INVALID_EDIT, exc.message) from exc
        except (TypeError, ValueError) as exc:
            raise _ApplyFailed(INVALID_EDIT, str(exc)) from exc

    def _apply_match(
        self, operation: ProposedOperation, entity_id: str, proposal: ChangeProposal
    ) -> None:
        """
        Apply an individual create as the existing individual a reviewer chose
        among its near matches: nothing is created, and the operation's result
        (what "$ref" to it resolves to) is that individual, which must still
        exist in the proposal's dataset.
        """

        def run() -> str:
            individual = self._repo.get_individual(entity_id)
            if individual is None:
                raise _ApplyFailed(TARGET_MISSING, f"individual {entity_id}")
            if proposal.dataset_id is not None and individual.dataset_id != proposal.dataset_id:
                raise _ApplyFailed(
                    "dataset_mismatch",
                    f"individual '{individual.title}' is no longer in the proposal's dataset",
                )
            # A dataset belongs to one taxonomy and its individuals' classes stay in
            # it, so the dataset check covers taxonomy membership.
            return individual.id

        self._record_outcome(operation, proposal.id, run)

    @staticmethod
    def _passages(proposal_id: str, operation: ProposedOperation) -> list[EntitySource]:
        """
        The provenance the operation records if it applies: its source passages,
        for the entity it makes or changes (an individual, relationship or
        class) or the existing individual it matches; none for a delete. Built
        before it applies, so entity_id is left blank until then.

        Raises:
            ValueError: If a passage can't be stored (e.g. evidence stored
                before offsets were bounded)
        """
        if operation.op is OperationType.DELETE or operation.kind not in _PROVENANCE_KINDS:
            return []
        return entity_sources(
            operation.evidence,
            "",
            operation.kind.value,
            proposal_id,
            operation.seq,
            datetime.now(timezone.utc),
        )

    def _merged_sources(self, proposal_id: str, operation: ProposedOperation) -> list[EntitySource]:
        """
        The source passages of the individuals an applied merge folded in, as rows
        of the survivor written by the merge (the originals stay with the merged
        ids, so reversing or withdrawing the proposal, which drops the rows it wrote,
        restores each individual with its sources). A passage the survivor already has is left out.
        """
        if self._sources is None:
            return []
        survivor = str(operation.result_entity_id)
        held = {(s.source_id, s.start, s.end) for s in self._sources.list_for_entity(survivor)}
        moved = []
        for merged_id in operation.fields["merged_ids"]:
            for passage in self._sources.list_for_entity(merged_id):
                key = (passage.source_id, passage.start, passage.end)
                if key not in held:
                    held.add(key)
                    moved.append(
                        replace(
                            passage,
                            id=str(uuid4()),
                            entity_id=survivor,
                            proposal_id=proposal_id,
                            op_seq=operation.seq,
                        )
                    )
        return moved

    def sources_of(self, entity_id: str) -> list[EntitySource]:
        """The source passages behind an entity, oldest first (none without a repository)."""
        return self._sources.list_for_entity(entity_id) if self._sources is not None else []

    def possible_duplicates(self, proposal: ChangeProposal) -> dict[str, list[PossibleDuplicate]]:
        """
        What each pending or failed individual create may duplicate in the
        proposal's dataset as it is now (#2067), by operation id: an individual
        with its title in any class, with its key, or with a close title
        embedding, and where that individual came from. Evidence only: nothing
        here merges, rejects or redirects a create. A create this call's apply
        just made carries what it was checked against before it applied. Decided
        operations have none; operations with no match are absent.
        """
        found = {o.id: o.possible_duplicates for o in proposal.operations if o.possible_duplicates}
        try:
            found.update(
                self._duplicates_of_creates(
                    proposal,
                    [
                        o
                        for o in proposal.operations
                        if o.status in (OperationStatus.PENDING, OperationStatus.FAILED)
                        and o.id not in found
                    ],
                )
            )
        except Exception:  # noqa: BLE001 - a hint never fails a read
            _logger.warning(
                "Possible duplicates of proposal %s unreadable", proposal.id, exc_info=True
            )
        return found

    def _duplicates_of_creates(
        self,
        proposal: ChangeProposal,
        operations: Sequence[ProposedOperation],
        edits: Mapping[str, dict[str, Any]] | None = None,
    ) -> dict[str, list[PossibleDuplicate]]:
        """Of these operations, the individual creates' possible duplicates (see `possible_duplicates`)."""
        if self._duplicates is None or proposal.dataset_id is None:
            return {}
        creates = {}
        for operation in operations:
            if operation.kind is not K.INDIVIDUAL or operation.op is not OperationType.CREATE:
                continue
            if operation.restore:
                continue
            fields = {**operation.fields, **(edits or {}).get(operation.id, {})}
            title, class_ids = fields.get("title"), fields.get("class_ids")
            if isinstance(title, str) and title.strip() and isinstance(class_ids, list):
                offered = [a["entity_id"] for a in operation.alternatives if a.get("entity_id")]
                creates[operation.id] = (title.strip(), class_ids, offered)
        if not creates:
            return {}
        found = self._duplicates.find(proposal.dataset_id, creates)
        # What landed it, when that was a proposal that still exists
        proposal_ids = list({d.proposal_id for ds in found.values() for d in ds if d.proposal_id})
        known = (
            self._proposals.get_many(proposal_ids, with_operations=False) if proposal_ids else {}
        )
        return {
            operation_id: [
                (
                    replace(d, proposal_title=known[d.proposal_id].title)
                    if d.proposal_id in known
                    else replace(d, proposal_id=None)
                )
                for d in flags
            ]
            for operation_id, flags in found.items()
        }

    def _duplicates_before_apply(
        self,
        proposal: ChangeProposal,
        chosen: Sequence[ProposedOperation],
        edits: Mapping[str, dict[str, Any]],
        alternatives: Mapping[str, dict[str, Any]],
    ) -> dict[str, list[PossibleDuplicate]]:
        """
        What the individual creates about to apply may duplicate, in one batch,
        before any of them makes anything; a create whose reviewer chose an
        existing individual is left out. Never raises: it only informs.
        """
        try:
            return self._duplicates_of_creates(
                proposal, [o for o in chosen if o.id not in alternatives], edits
            )
        except Exception:  # noqa: BLE001 - a hint never stops an apply
            _logger.warning(
                "Possible duplicates of proposal %s unreadable", proposal.id, exc_info=True
            )
            return {}

    def bulk_class_titles(self, proposal: ChangeProposal) -> dict[str, str]:
        """
        The title now of each class a bulk filter of the proposal names, by id
        (a deleted class is left out). Never raises: it only informs.
        """
        titles: dict[str, str] = {}
        looked_up: set[str] = set()
        try:
            for operation in proposal.operations:
                if operation.bulk is None:
                    continue
                for key in ("class_id", "to_class_id"):
                    class_id = operation.bulk.get(key)
                    if class_id and class_id not in looked_up:
                        looked_up.add(class_id)
                        cls = self._repo.get_class(class_id)
                        if cls is not None:
                            titles[class_id] = cls.title
        except Exception:  # noqa: BLE001 - titles are for display
            _logger.warning("Could not read the classes of proposal %s's bulk filters", proposal.id)
        return titles

    def merged_titles(self, proposal: ChangeProposal) -> dict[str, str]:
        """
        The title of each individual a merge of the proposal names, by id: the
        individual's own while it exists, else the title in the snapshot its delete
        change event kept under the proposal's run. Never raises: it only informs.
        """
        titles: dict[str, str] = {}
        try:
            for operation in proposal.operations:
                if operation.op is not OperationType.MERGE:
                    continue
                for entity_id in operation.fields.get("merged_ids") or []:
                    if entity_id in titles:
                        continue
                    individual = self._repo.get_individual(entity_id)
                    if individual is not None:
                        titles[entity_id] = individual.title
                    elif self._changes is not None:
                        found = self._changes.get_changes(
                            entity_id=entity_id, batch_run_id=proposal.id, limit=None
                        )
                        for event in found.events:
                            title = (event.previous_state or {}).get("title")
                            if event.operation is ChangeOperation.DELETE and title:
                                titles[entity_id] = title
                                break
        except Exception:  # noqa: BLE001 - a name never stops a read
            _logger.warning("Merged titles of proposal %s unreadable", proposal.id, exc_info=True)
        return titles

    def alternative_titles(self, proposal: ChangeProposal) -> dict[str, str]:
        """The current title of each individual the proposal's near matches name, by id."""
        titles: dict[str, str] = {}
        for operation in proposal.operations:
            for alternative in operation.alternatives:
                entity_id = alternative["entity_id"]
                if entity_id in titles:
                    continue
                individual = self._repo.get_individual(entity_id)
                if individual is not None:
                    titles[entity_id] = individual.title
        return titles

    def _apply_resolved(
        self,
        operation: ProposedOperation,
        resolution: InUseResolution,
        refs: dict[str, ProposedOperation],
        run_id: str,
        forced: bool,
        covered: Mapping[str, int] | None = None,
    ) -> None:
        """
        Apply a relationship-type delete with a resolution of the relationships
        using it: move or delete each, then delete the type, in one transaction.
        """

        def run() -> str:
            self._check_fresh(operation, forced)
            self._check_mapping_uses(operation, operation.fields, self._get(run_id).taxonomy_id)
            target_id: str = operation.target_id  # type: ignore[assignment]
            before = self._type_fields(target_id)
            unused = self._delete_change(before, operation, refs)
            with self._atomic():
                inspector = InUseInspector(self._repo)
                edges = inspector.edges(target_id)
                _check_uncovered(
                    (e.relationship_id for e in edges), covered, needs_resolution=False
                )
                taxonomies = self._taxonomies_of(edges)
                resolved, replacement, swap = self._resolve_edges(
                    target_id, resolution, inspector, edges, run_id
                )
                self._ontology.delete_property_definition(target_id)
            # Committed: invalidate again, so no graph rebuilt mid-transaction stays cached.
            for taxonomy_id in sorted(taxonomies):
                self._invalidate_graph(taxonomy_id)
            # Nothing used the type after all: it applied as proposed.
            if not resolved:
                operation.type_change = unused
                return target_id
            operation.resolution = _recorded(resolution, resolved, replacement, swap)
            operation.type_change = TypeChange(
                SchemaChangeAction.DELETE,
                before=before,
                swap=swap,
                replacement=self._type_fields(replacement.id) if replacement else None,
            )
            return target_id

        self._record_outcome(operation, run_id, run)

    def _resolve_edges(
        self,
        target_id: str,
        resolution: InUseResolution,
        inspector: InUseInspector,
        edges: list[Any],
        run_id: str,
    ) -> tuple[list[ResolvedEdge], Any, bool]:
        """
        Move the relationships using a type to the resolution's replacement, or
        delete them, inside the caller's transaction. Returns what was resolved,
        the replacement (a move) and whether the moved ones swapped ends.
        """
        expected = resolution.relationship_ids
        if expected is not None and {e.relationship_id for e in edges} != set(expected):
            raise _ApplyFailed(
                UNRESOLVABLE,
                f"the relationships using the type changed since reviewed: "
                f"{len(edges)} now, {len(set(expected))} reviewed; review them again",
            )
        replacement, swap = None, False
        if resolution.strategy is ResolutionStrategy.MOVE:
            replacement_id: str = resolution.replacement_property_id  # type: ignore
            replacement = self._repo.get_property_definition(replacement_id)
            if replacement is None or replacement.id == target_id:
                raise _ApplyFailed(UNRESOLVABLE, f"no other relationship type {replacement_id}")
            # A reversed replacement takes each relationship with its ends swapped.
            swap = reverses(self._repo.get_property_definition(target_id), replacement)
            misfits = inspector.misfits(replacement, edges, swap)
            if misfits:
                raise _ApplyFailed(
                    UNRESOLVABLE,
                    f"{len(misfits)} of {len(edges)} relationship(s) don't fit "
                    f"{replacement.identifier}: {'; '.join(misfits)}",
                )
        resolved: list[ResolvedEdge] = []
        for edge in edges:
            self._ontology.delete_relationship(edge.relationship_id)
            moved_to = None
            if replacement is not None:
                source, target = moved_ends(edge, swap)
                moved_to = self._ontology.create_relationship(
                    source.id,
                    target.id,
                    replacement.id,
                    source_run_id=run_id,
                    attributes=edge.attributes,
                ).id
            resolved.append(
                ResolvedEdge(
                    relationship_id=edge.relationship_id,
                    source_id=edge.source.id,
                    target_id=edge.target.id,
                    source_title=edge.source.title,
                    target_title=edge.target.title,
                    moved_to_id=moved_to,
                )
            )
        return resolved, replacement, swap

    def _update_type(
        self,
        operation: ProposedOperation,
        fields: dict[str, Any],
        resolution: InUseResolution | None,
        run_id: str,
        update: Callable[[], str],
        covered: Mapping[str, int] | None = None,
    ) -> str:
        """
        Run a relationship-type update with the relationships using the type
        migrated, in one transaction, and record what it did (TypeChange): a
        reverse swaps their ends in place (OntologyService.reverse_relationships);
        a rename keeps them; a retarget of a type in use needs a resolution,
        which moves or deletes them first.
        """
        target_id: str = operation.target_id  # type: ignore[assignment]
        before = self._type_fields(target_id)
        old_pair = (before.get("domain_class_id"), before.get("range_class_id"))
        new_pair = (
            fields.get("domain_class_id", old_pair[0]),
            fields.get("range_class_id", old_pair[1]),
        )
        pair = compare_pair(old_pair, new_pair)
        if resolution is not None and pair is not PairMatch.DIFFERENT:
            raise _ApplyFailed(
                UNRESOLVABLE,
                "only a retarget takes a resolution: a rename keeps the relationships "
                "using the type, and a reverse swaps their ends",
            )
        resolved: list[ResolvedEdge] = []
        replacement, swap = None, False
        with self._atomic():
            inspector = InUseInspector(self._repo)
            edges = inspector.edges(target_id) if pair is not PairMatch.SAME else []
            # A reverse swaps relationships in place and a retarget moves or deletes
            # them: neither may touch ones the proposal's own deletes still cover.
            if pair is not PairMatch.SAME:
                _check_uncovered(
                    (e.relationship_id for e in edges),
                    covered,
                    needs_resolution=pair is PairMatch.DIFFERENT and resolution is None,
                )
            taxonomies = self._taxonomies_of(edges)
            if pair is PairMatch.DIFFERENT and edges and resolution is None:
                raise _ApplyFailed(
                    APPLY_ERROR,
                    f"{len(edges)} relationship(s) use the type, so a retarget needs a "
                    "resolution: move them to another type or delete them",
                )
            if resolution is not None:
                resolved, replacement, swap = self._resolve_edges(
                    target_id, resolution, inspector, edges, run_id
                )
            result = update()
            if pair is PairMatch.REVERSED and edges:
                definitions = self._repo.list_attribute_definitions(
                    property_definition_id=target_id, limit=None
                )
                allowed = {d.identifier for d in definitions}
                unknown = sorted({name for e in edges for name in e.attributes} - allowed)
                if unknown:
                    raise _ApplyFailed(
                        UNRESOLVABLE,
                        f"its relationships carry attributes {unknown} the reversed type "
                        "no longer allows",
                    )
                self._ontology.reverse_relationships(target_id)
                swap = True
        # Committed: invalidate again, so no graph rebuilt mid-transaction stays cached.
        for taxonomy_id in sorted(taxonomies):
            self._invalidate_graph(taxonomy_id)
        after = self._type_fields(target_id)
        if resolution is not None and resolved:
            operation.resolution = _recorded(resolution, resolved, replacement, swap)
        action = {
            PairMatch.SAME: SchemaChangeAction.RENAME,
            PairMatch.REVERSED: SchemaChangeAction.REVERSE,
        }.get(pair, SchemaChangeAction.RETARGET)
        if action is not SchemaChangeAction.RENAME or before != after:
            operation.type_change = TypeChange(
                action,
                before=before,
                after=after,
                swap=swap or pair is PairMatch.REVERSED,
                replacement=self._type_fields(replacement.id) if replacement else None,
            )
        return result

    def _type_fields(self, property_id: str) -> dict[str, Any]:
        """A type's id and TYPE_KEY_FIELDS, as snapshot JSON."""
        snapshot = entity_snapshot(self._load(K.PROPERTY, property_id))
        return {"id": property_id, **{name: snapshot.get(name) for name in TYPE_KEY_FIELDS}}

    def _delete_change(
        self,
        before: dict[str, Any],
        operation: ProposedOperation,
        refs: dict[str, ProposedOperation],
    ) -> TypeChange:
        """
        A delete no relationships used: replaced by the type it names, when that
        links the same pair of classes or the reverse (`compare_pair`).
        """
        named = operation.proposed_replacement_id
        if named and _is_ref(named):
            create = refs.get(named[1:])
            applied = create is not None and create.status is OperationStatus.APPLIED
            named = create.result_entity_id if applied else None  # type: ignore[union-attr]
        if not named or self._load(K.PROPERTY, named) is None:
            return TypeChange(SchemaChangeAction.DELETE, before=before)
        replacement = self._type_fields(named)
        pair = compare_pair(
            (before.get("domain_class_id"), before.get("range_class_id")),
            (replacement.get("domain_class_id"), replacement.get("range_class_id")),
        )
        if pair is PairMatch.DIFFERENT:
            return TypeChange(SchemaChangeAction.DELETE, before=before)
        return TypeChange(
            SchemaChangeAction.DELETE,
            before=before,
            swap=pair is PairMatch.REVERSED,
            replacement=replacement,
        )

    def _taxonomies_of(self, edges: list[Any]) -> set[str]:
        """The taxonomies of the classes typing the edges' ends."""
        class_ids = {c for e in edges for end in (e.source, e.target) for c in end.class_ids}
        found: set[str] = set()
        for class_id in class_ids:
            cls = self._repo.get_class(class_id)
            if cls is not None:
                found.add(cls.taxonomy_id)
        return found

    def _invalidate_graph(self, taxonomy_id: str) -> None:
        if self._event_publisher is None:
            return
        failures = self._event_publisher.publish(
            GraphInvalidated(taxonomy_id=taxonomy_id, reason="proposal_resolution")
        )
        for name, exc in failures:
            _logger.warning("GraphInvalidated handler %s failed: %s", name, exc)

    def _atomic(self) -> Any:
        """One transaction for the steps of one operation, when a scope is wired."""
        return self._transaction_scope.atomic() if self._transaction_scope else nullcontext()

    def _checked_edit(self, operation: ProposedOperation, fields: dict[str, Any]) -> dict[str, Any]:
        """The edit's fields, checked as a proposed property update of the target."""
        try:
            as_update = ProposedOperation(
                seq=operation.seq,
                op=OperationType.UPDATE,
                kind=K.PROPERTY,
                target_id=operation.target_id,
                fields=dict(fields),
            )
            self._check_field_names(as_update)
            self._check_values(as_update)
            self._check_id_fields(as_update, {})
        except _Invalid as exc:
            raise _ApplyFailed(INVALID_EDIT, exc.message) from exc
        except (TypeError, ValueError) as exc:
            raise _ApplyFailed(INVALID_EDIT, str(exc)) from exc
        return as_update.fields

    def _checked_edit_predicate(self, operation: ProposedOperation, fields: dict[str, Any]) -> None:
        """An edit's predicate (or new domain or range) must fit a catalog, as on propose."""
        # A reviewer's fields replace the proposed ones, anchored edits included.
        as_update = replace(operation, op=OperationType.UPDATE, fields=dict(fields), text_edits={})
        try:
            self._check_predicate(as_update, None)
        except _Invalid as exc:
            raise _ApplyFailed(INVALID_EDIT, exc.message) from exc

    def _apply_one(
        self,
        operation: ProposedOperation,
        refs: dict[str, ProposedOperation],
        proposal: ChangeProposal,
        forced: bool,
        resolution: InUseResolution | None = None,
        covered: Mapping[str, int] | None = None,
    ) -> None:
        run_id = proposal.id
        if operation.kind is K.INDIVIDUAL and operation.op is OperationType.UPDATE:
            # An update of an individual merged since it was proposed lands on its survivor
            # (not stored: the operation keeps the target it was proposed with).
            survivor_id = self._survivor(operation.target_id)
            if survivor_id != operation.target_id:
                operation.target_id = survivor_id
                self._rebase_on(operation)

        def run() -> str:
            fields = {
                name: self._resolved(value, refs) if name in ID_FIELDS else value
                for name, value in operation.fields.items()
            }
            if operation.kind is K.RELATIONSHIP and operation.op is OperationType.CREATE:
                # An end merged since it was proposed is its survivor
                fields = {
                    name: self._survivor(value) if name in _ENDS else value
                    for name, value in fields.items()
                }
            self._resolve_mapping_ids(operation, fields, refs)
            if fields.get("distinguish_from"):
                fields["distinguish_from"] = [
                    {**entry, "class_id": self._resolved(entry["class_id"], refs)}
                    for entry in normalize_distinguish_from(fields["distinguish_from"])
                ]
            if operation.restore:
                return self._restore(operation, fields, run_id)
            if _is_ref(operation.target_id):
                return self._apply_to_created(operation, fields, refs, proposal)
            if operation.op is not OperationType.CREATE:
                self._check_fresh(operation, forced)
            self._check_mapping_uses(operation, fields, proposal.taxonomy_id)
            if operation.text_edits:
                self._rebase_text_edits(operation)
                fields.update({name: operation.fields[name] for name in operation.text_edits})
            if operation.kind is K.PROPERTY and operation.op is OperationType.UPDATE:
                return self._update_type(
                    operation,
                    fields,
                    resolution,
                    run_id,
                    lambda: self._dispatch(operation, fields, proposal, operation.op),
                    covered,
                )
            if operation.kind is K.PROPERTY and operation.op is OperationType.DELETE:
                using = self._repo.list_relationships(property_id=operation.target_id, limit=None)
                _check_uncovered((r.id for r in using), covered, needs_resolution=True)
                assert operation.target_id is not None  # a property delete names its type
                before = self._type_fields(operation.target_id)
                change = self._delete_change(before, operation, refs)
                result = self._dispatch(operation, fields, proposal, operation.op)
                operation.type_change = change
                return result
            if operation.op is OperationType.DELETE and operation.kind is K.PREDICATE:
                with self._atomic():
                    self._move_predicate_users(operation, refs)
                    return self._dispatch(operation, fields, proposal, operation.op)
            if operation.op is OperationType.DELETE and operation.kind in (K.CLASS, K.ATTRIBUTE):
                return self._dispatch(operation, fields, proposal, operation.op)
            try:
                # The graph may have moved on since review: check the dataset again.
                self._check_dataset(operation, proposal.dataset_id)
            except _Invalid as exc:
                raise _ApplyFailed(exc.code, exc.message) from exc
            result = self._dispatch(operation, fields, proposal, operation.op)
            if operation.kind is K.PROPERTY and operation.op is OperationType.CREATE:
                operation.type_change = TypeChange(
                    SchemaChangeAction.CREATE, after=self._type_fields(result)
                )
            return result

        def run_rebased() -> str:
            # A rebase that doesn't end in an applied change leaves the
            # operation as it was proposed (#1630).
            proposed_base, proposed_fields = dict(operation.base), dict(operation.fields)
            try:
                return run()
            except Exception:
                operation.base, operation.fields = proposed_base, proposed_fields
                raise

        self._record_outcome(operation, run_id, run_rebased if operation.text_edits else run)

    def _restore(self, operation: ProposedOperation, fields: dict[str, Any], run_id: str) -> str:
        """
        Apply a reversal's restore create: recreate the deleted entity with its
        old id from the snapshot in `fields`, recorded under the proposal's run.
        """
        entity_id: str = operation.target_id  # type: ignore[assignment]
        if self._load(operation.kind, entity_id) is not None:
            raise _ApplyFailed(
                TARGET_EXISTS, f"{operation.kind.value} {entity_id} exists; its id is not free"
            )
        try:
            return self._revert.restore(_ENTITY_TYPES[operation.kind], entity_id, fields, run_id)
        except ValueError as exc:
            raise _ApplyFailed(APPLY_ERROR, str(exc)) from exc

    def _record_outcome(
        self, operation: ProposedOperation, run_id: str, run: Callable[[], str]
    ) -> None:
        """
        Run one operation's apply and record it: applied with the entity it made
        or changed, or failed with a reason (and no applied fields or new scope).
        """
        operation.reason = None
        operation.applied_fields = None
        operation.resolution = None
        operation.type_change = None
        scope = operation.scope
        try:
            operation.result_entity_id = run()
            operation.status = OperationStatus.APPLIED
        except _ApplyFailed as exc:
            operation.status = OperationStatus.FAILED
            operation.reason = exc.reason
        except DomainRangeMismatchError as exc:
            operation.status = OperationStatus.FAILED
            operation.reason = (
                f"{DOMAIN_RANGE_MISMATCH}: {exc.reason}; change the type's domain or range"
                " first (a type in use needs its relationships resolved), or reject it"
            )
        except (OntologyError, ValueError) as exc:
            operation.status = OperationStatus.FAILED
            operation.reason = f"{APPLY_ERROR}: {exc}"
        except Exception as exc:  # noqa: BLE001 - one operation's failure must not stop the rest
            _logger.exception("Proposal %s op seq %s raised unexpectedly", run_id, operation.seq)
            operation.status = OperationStatus.FAILED
            operation.reason = f"{APPLY_ERROR}: {exc}"
        if operation.status is OperationStatus.FAILED:
            operation.applied_fields = None
            operation.resolution = None
            operation.type_change = None
            operation.scope = scope
            _logger.info(
                "Proposal %s op seq %s failed: %s", run_id, operation.seq, operation.reason
            )

    def _move_predicate_users(
        self, operation: ProposedOperation, refs: dict[str, ProposedOperation]
    ) -> None:
        """
        Before a predicate delete, move the relationship types still using it to
        its replacement.
        """
        target: str = operation.target_id  # type: ignore[assignment]
        replacement = None
        if operation.proposed_replacement_id is not None:
            # A named replacement must exist, even when no type moves to it: the
            # retirement records it.
            replacement = self._repo.get_predicate(
                self._resolved(operation.proposed_replacement_id, refs)
            )
            if replacement is None:
                raise _ApplyFailed(TARGET_MISSING, "its replacement predicate no longer exists")
        users = self._ontology.relationship_types_using(target)
        if not users:
            return
        if replacement is None:
            names = ", ".join(sorted(p.identifier for p in users)[:5])
            raise _ApplyFailed(
                APPLY_ERROR,
                f"{len(users)} relationship type(s) still use the predicate ({names});"
                " name a replacement",
            )
        for prop in users:
            self._ontology.update_property_definition(
                prop.id, canonical_predicate=replacement.identifier, update_canonical_predicate=True
            )

    def _apply_to_created(
        self,
        operation: ProposedOperation,
        fields: dict[str, Any],
        refs: dict[str, ProposedOperation],
        proposal: ChangeProposal,
    ) -> str:
        """
        Apply an update of a class an earlier create in the proposal made (#1983):
        once that create has applied, on the class it made. Its base is what the
        class holds now, so nothing can have changed it since review.
        """
        target_id = self._resolved(operation.target_id, refs)
        current = self._load(operation.kind, target_id)
        if current is None:
            raise _ApplyFailed(TARGET_MISSING, f"{operation.kind.value} {target_id}")
        snapshot = entity_snapshot(current)
        proposed_base = operation.base
        operation.base = {name: snapshot.get(name) for name in operation.fields}
        try:
            return self._dispatch(
                replace(operation, target_id=target_id), fields, proposal, operation.op
            )
        except Exception:
            operation.base = proposed_base  # a failed apply leaves it as proposed
            raise

    def _resolved(self, value: Any, refs: dict[str, ProposedOperation]) -> Any:
        """Replace "$ref" values with the id of the entity that create made."""
        if isinstance(value, list):
            return [self._resolved(item, refs) for item in value]
        if not _is_ref(value):
            return value
        source = refs.get(value[1:])
        if (
            source is not None
            and _closed_as_duplicate(source)
            and self._repo.get_individual(source.result_entity_id) is not None  # type: ignore[arg-type]
        ):
            # Another proposal's copy of the same element landed: point there.
            return source.result_entity_id
        if source is None or source.status is not OperationStatus.APPLIED:
            state = "missing" if source is None else source.status.value
            seq = f" (seq {source.seq})" if source is not None else ""
            raise _ApplyFailed(UNRESOLVED_REF, f"{value}{seq} is {state}, not applied")
        return source.result_entity_id

    def _rebase_on(self, operation: ProposedOperation) -> None:
        """
        Read an update's base again from its (new) target: the values it touches
        as they are now, so a redirect to a survivor is not stale for being a
        different individual than the one the base was read from.
        """
        target = self._load(operation.kind, operation.target_id)
        if target is None:
            return
        snapshot = entity_snapshot(target)
        operation.base = {name: snapshot.get(name) for name in operation.fields}
        if DATA_FIELD in operation.fields:
            current = _data_values(snapshot.get(DATA_FIELD))
            operation.base[DATA_FIELD] = {
                key: current.get(key) for key in operation.fields[DATA_FIELD]
            }

    def _survivor(self, entity_id: Any) -> Any:
        """
        The individual an individual merged away (by a merge that still stands)
        became, as the merge recorded it (its fields' merged_ids and its
        result_entity_id); the id itself when it is still there, or isn't
        known to be merged, or its survivor is gone.
        """
        if (
            not isinstance(entity_id, str)
            or _is_ref(entity_id)
            or self._repo.get_individual(entity_id) is not None
            or self._repo.get_class(entity_id) is not None
        ):
            return entity_id
        survivors = self._proposals.merge_survivors()
        found = entity_id
        for _ in range(len(survivors)):  # a survivor may itself have been merged since
            if found not in survivors:
                break
            found = survivors[found]
        return found if found != entity_id and self._repo.get_individual(found) else entity_id

    def _resolve_mapping_ids(
        self,
        operation: ProposedOperation,
        fields: dict[str, Any],
        refs: dict[str, ProposedOperation],
    ) -> None:
        """
        Replace the "$ref" entity ids inside a rule's params or a mapping's
        settings with the ids their creates made. Only the id positions the
        rule format defines are resolved: a label or a setter's value that
        starts with "$" is text and stays as written.
        """

        def resolve(value: str) -> str:
            return self._resolved(value, refs)

        if operation.kind is K.MAPPING and isinstance(fields.get("settings"), dict):
            fields["settings"] = check_settings(fields["settings"], resolve)[0]
        if operation.kind is K.MAPPING_RULE and isinstance(fields.get("params"), dict):
            kind = fields.get("kind")
            if kind is None:
                rule = self._load(K.MAPPING_RULE, operation.target_id)
                kind = rule.kind if rule is not None else None
            if kind is not None:
                fields["params"] = check_params(kind, fields["params"], resolve)[0]

    def _check_fresh(self, operation: ProposedOperation, forced: bool) -> None:
        """Fail if the target is gone, or (unless forced) its touched fields changed."""
        current = self._load(operation.kind, operation.target_id)
        if current is None:
            raise _ApplyFailed(TARGET_MISSING, f"{operation.kind.value} {operation.target_id}")
        if forced:
            return
        snapshot = entity_snapshot(current)
        ignored = _VOLATILE_FIELDS | _DERIVED_FIELDS.get(operation.kind, frozenset())
        if DATA_FIELD in operation.fields and operation.op is OperationType.UPDATE:
            # An update's base holds only the values it touches (see _validated).
            current = _data_values(snapshot.get(DATA_FIELD))
            # An edit may set values an update proposed none of (#2194).
            touched = operation.base.get(DATA_FIELD) or {}
            snapshot[DATA_FIELD] = {key: current.get(key) for key in touched}
        changed = sorted(
            name
            for name, value in operation.base.items()
            if name not in ignored
            and snapshot.get(name) != value
            and name not in operation.text_edits
        )
        # A field given as anchored edits is fresh while its edits still apply
        # to the current text (#1630): applying keeps the change made since.
        unanchored = []
        for name, edits in sorted(operation.text_edits.items()):
            if snapshot.get(name) == operation.base.get(name):
                continue
            try:
                apply_text_edits(_text(snapshot.get(name)), edits)
            except TextEditError as exc:
                changed.append(name)
                unanchored.append(f"{name} {exc}")
        if changed:
            detail = f"{', '.join(sorted(changed))} changed since proposed"
            if unanchored:
                detail += f"; {'; '.join(unanchored)}"
            raise _ApplyFailed(TARGET_CHANGED, detail)

    def _rebase_text_edits(self, operation: ProposedOperation) -> None:
        """
        Apply an update's anchored edits to the target's text as it is now, and
        record that text in `base` and the result in `fields`, so the operation
        says what applying it did. An edit whose anchor is gone (only when
        forced past staleness) leaves the proposed text to overwrite the field.
        """
        current = self._load(operation.kind, operation.target_id)
        snapshot = entity_snapshot(current) if current is not None else {}
        for name, edits in operation.text_edits.items():
            text = _text(snapshot.get(name))
            try:
                operation.fields[name] = apply_text_edits(text, edits)
            except TextEditError:
                continue
            operation.base[name] = snapshot.get(name)

    # ----------------------------------------------------------- reject / revert

    def reject(
        self,
        proposal_id: str,
        operation_ids: Iterable[str],
        note: str | None = None,
        decided_by: str | None = DECIDED_BY_USER,
        reason_code: RejectionReason | None = None,
        review_ms: Mapping[str, int] | None = None,
        annotations: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> ChangeProposal:
        """
        Reject pending or failed operations, with an optional note as the reason.

        Each records a rejected decision by decided_by; None records none, for
        a closing nobody judged (a bundle import superseding an older plan).

        Args:
            reason_code: Why, as a code, for every operation rejected; kept on
                each operation and its decision beside the note
            review_ms: Operation id -> the milliseconds the reviewer spent on
                it, recorded in its decision
            annotations: Operation id -> what the reviewer notes for gold, as
                `apply` takes them, recorded in its decision

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If the proposal is reverted or withdrawn, or
                an operation is already applied, rejected or withdrawn
            ValueError: If an operation id is not in the proposal, or review_ms
                names an operation not being rejected or isn't a non-negative
                integer, or an annotation is invalid (see `apply`), or the
                reason_code is split (only `split` records it); nothing is
                rejected
        """
        if reason_code is not None and RejectionReason(reason_code) is RejectionReason.SPLIT:
            raise ValueError("Only a split rejects with reason_code split: split the element")
        with self._lock(proposal_id):
            return self._reject_unlocked(
                proposal_id, operation_ids, note, decided_by, reason_code, review_ms, annotations
            )

    def _reject_unlocked(
        self,
        proposal_id: str,
        operation_ids: Iterable[str],
        note: str | None,
        decided_by: str | None,
        reason_code: RejectionReason | None,
        review_ms: Mapping[str, int] | None,
        annotations: Mapping[str, Mapping[str, Any]] | None,
        duplicate_of: Mapping[str, str] | None = None,
        comparisons: Mapping[str, dict[str, Any]] | None = None,
    ) -> ChangeProposal:
        """
        `reject`, under the proposal's lock, which the caller holds.

        Args:
            duplicate_of: Operation id -> the individual another proposal's copy
                of it landed as, kept as its result_entity_id ("$ref" uses of it
                resolve there); only with reason_code duplicate
            comparisons: Operation id -> the comparison record its decision keeps
        """
        if reason_code is not None:
            reason_code = RejectionReason(reason_code)
        duplicate_of = duplicate_of or {}
        comparisons = comparisons or {}
        if duplicate_of and reason_code is not RejectionReason.DUPLICATE:
            raise ValueError("Only a duplicate keeps the individual its copy landed as")
        proposal = self._get(proposal_id)
        _refuse_closed(proposal)
        chosen = self._chosen(proposal, operation_ids, "reject")
        times = _checked_review_ms(chosen, review_ms, "rejected")
        notes = self._checked_annotations(chosen, annotations, proposal.taxonomy_id, "rejected")
        schema_changes = self._schema_changes_of(proposal.id, chosen, notes)
        for operation in chosen:
            operation.status = OperationStatus.REJECTED
            operation.reason = note
            operation.reason_code = reason_code
            if operation.id in duplicate_of:
                operation.result_entity_id = duplicate_of[operation.id]
        decisions = []
        if decided_by is not None:
            now = datetime.now(timezone.utc)
            decisions = [
                decision_of(
                    proposal,
                    o,
                    decided_by,
                    now,
                    review_ms=times.get(o.id),
                    annotations=notes.get(o.id),
                    comparison=comparisons.get(o.id),
                )
                for o in chosen
            ]
        self._proposals.save_operations(proposal.id, chosen, decisions)
        self._record_schema_changes(proposal, decisions, schema_changes)
        proposal.settle_status()
        self._proposals.set_status(proposal.id, proposal.status)
        self._reversal_decided(proposal, decided_by or DECIDED_BY_USER)
        return self._get(proposal_id)

    # ---------------------------------------------------- copies across proposals

    def decide_copies(
        self, decisions: Sequence[CopyDecision], decided_by: str = DECIDED_BY_USER
    ) -> list[CopyResult]:
        """
        Decide elements several proposals hold copies of, each once for all of
        them (see CopyDecision), under every proposal's lock (taken in id
        order, so two calls naming the same proposals in another order wait for
        each other rather than deadlock).

        Every named copy must be pending or failed, except a landing copy that
        is already applied: its result is reused. The landing copies of each
        proposal apply in one `apply` (provenance and decisions recorded as
        usual); a copy closes as a duplicate only once its landing copy is
        applied, keeping the individual it landed as as its result_entity_id
        (a failed landing leaves it as it was). A decision without a landing
        copy rejects every copy with its reason_code.

        Returns:
            One result per decision, in order

        Raises:
            ChangeProposalNotFoundError: If a proposal does not exist
            ChangeProposalStateError: If a proposal is reverted or superseded
                by a newer extraction, or a copy is already decided (a landing
                copy may be applied); nothing is changed
            ValueError: If a copy is not in its proposal, or named twice;
                nothing is changed
        """
        refs = [ref for d in decisions for ref in d.refs]
        if len(set(refs)) != len(refs):
            raise ValueError("A copy can only be decided once in a call")
        proposal_ids = sorted({ref.proposal_id for ref in refs})
        with ExitStack() as stack:
            for proposal_id in proposal_ids:
                stack.enter_context(self._lock(proposal_id))
            proposals = {pid: self._get(pid) for pid in proposal_ids}
            self._check_copies(decisions, proposals)

            landing: dict[str, list[CopyDecision]] = {}
            for decision in decisions:
                if decision.land is not None and _operation(proposals, decision.land).status in (
                    OperationStatus.PENDING,
                    OperationStatus.FAILED,
                ):
                    landing.setdefault(decision.land.proposal_id, []).append(decision)
            landing_ids = {
                pid: {d.land.operation_id for d in landed}  # type: ignore[union-attr]
                for pid, landed in landing.items()
            }
            for proposal_id, landed in landing.items():
                ids = [d.land.operation_id for d in landed]  # type: ignore[union-attr]
                comparisons = {
                    d.land.operation_id: d.comparisons[d.land.operation_id]  # type: ignore[union-attr]
                    for d in landed
                    if d.land.operation_id in d.comparisons  # type: ignore[union-attr]
                }
                proposals[proposal_id] = self._apply_unlocked(
                    proposal_id,
                    ids,
                    (),
                    None,
                    None,
                    decided_by,
                    {
                        d.land.operation_id: d.chosen_alternative  # type: ignore[union-attr]
                        for d in landed
                        if d.chosen_alternative is not None
                    },
                    {
                        d.land.operation_id: d.review_ms  # type: ignore[union-attr]
                        for d in landed
                        if d.review_ms is not None
                    },
                    None,
                    comparisons,
                )
            for decision in decisions:
                land = decision.land
                reused = land is not None and land.operation_id not in landing_ids.get(
                    land.proposal_id, set()
                )
                if reused and land.operation_id in decision.comparisons:  # type: ignore[union-attr]
                    # Applied before it was compared: its decision records the comparison too.
                    self._proposals.set_decision_comparison(
                        land.operation_id,  # type: ignore[union-attr]
                        decision.comparisons[land.operation_id],  # type: ignore[union-attr]
                    )
            return [self._close_copies(d, proposals, decided_by) for d in decisions]

    @staticmethod
    def _check_copies(
        decisions: Sequence[CopyDecision], proposals: Mapping[str, ChangeProposal]
    ) -> None:
        """Every proposal stands, and every copy is in it and still undecided."""
        for proposal in proposals.values():
            _refuse_closed(proposal)
            if proposal.superseded_by_extraction:
                raise ChangeProposalStateError(
                    f"Change proposal {proposal.id} was superseded by a newer extraction"
                )
        for decision in decisions:
            for ref in decision.refs:
                operation = _operation(proposals, ref)
                reusable = ref == decision.land and operation.status is OperationStatus.APPLIED
                if operation.decided and not reusable:
                    raise ChangeProposalStateError(
                        f"seq {operation.seq} of change proposal {ref.proposal_id} is already"
                        f" {operation.status.value}"
                    )

    def _close_copies(
        self,
        decision: CopyDecision,
        proposals: dict[str, ChangeProposal],
        decided_by: str,
    ) -> CopyResult:
        """Close a decision's other copies, once its landing copy is applied."""
        by_proposal: dict[str, list[OperationRef]] = {}
        for ref in decision.close:
            by_proposal.setdefault(ref.proposal_id, []).append(ref)
        if decision.land is None:
            first = decision.close[0]
            for proposal_id, closed in by_proposal.items():
                times = (
                    {first.operation_id: decision.review_ms}
                    if decision.review_ms is not None and proposal_id == first.proposal_id
                    else None
                )
                proposals[proposal_id] = self._reject_unlocked(
                    proposal_id,
                    [r.operation_id for r in closed],
                    None,
                    decided_by,
                    decision.reason_code,
                    times,
                    None,
                    comparisons=decision.comparisons,
                )
            return CopyResult(CopyOutcome.REJECTED)
        landed = _operation(proposals, decision.land)
        if landed.status is not OperationStatus.APPLIED:
            return CopyResult(CopyOutcome.FAILED, failure_reason=landed.reason)
        for proposal_id, closed in by_proposal.items():
            proposals[proposal_id] = self._reject_unlocked(
                proposal_id,
                [r.operation_id for r in closed],
                None,
                decided_by,
                RejectionReason.DUPLICATE,
                None,
                None,
                duplicate_of={r.operation_id: landed.result_entity_id for r in closed},  # type: ignore[misc]
                comparisons=decision.comparisons,
            )
        return CopyResult(CopyOutcome.LANDED, entity_id=landed.result_entity_id)

    def reopen(
        self,
        proposal_id: str,
        operation_ids: Iterable[str],
        reopened_by: str = DECIDED_BY_USER,
    ) -> ChangeProposal:
        """
        Reopen decided individual and relationship creates so the reviewer can
        decide them again (accept instead of reject, another class, another
        predicate or end, or reject instead of accept).

        Each goes back to pending as if never decided: what its apply did is
        undone, its decisions are superseded (by reopened_by), so the decision
        it takes next is the one that counts, and the source passages it
        recorded are removed. The applied operations of the proposal that
        depend on one (a relationship naming a reopened individual by "$ref" or
        by the id it created) are reopened with it, since undoing the
        individual would leave them dangling. An applied create's entity is
        deleted by undoing the run's changes to it (RevertService, only those
        entities), so a later revert of the whole proposal skips them; a create
        applied as an existing near match created nothing, so nothing of it is
        undone. A rejected operation changed nothing, so only its decision is
        superseded. A done proposal is open again.

        Reopening an element a reviewer split (rejected with reason_code
        split) undoes the split: its parts and the relationship copies carried
        over to them are withdrawn (UNSPLIT_REASON), what they applied undone
        and their decisions superseded, and the relationships they were
        carried from reopen with the element. A carried relationship can't be
        reopened on its own.

        Returns:
            The proposal with the reopened operations pending

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If the proposal is reverted or landed, an
                operation is still undecided (pending or failed), or an applied
                operation of another kind depends on one; nothing is changed
            ValueError: If an operation id is not in the proposal, or names an
                operation that is not an individual or relationship create
            RevertConflictError, RevertRefusedError: From RevertService, when
                something outside the proposal uses an entity being undone;
                nothing is changed
        """
        with self._lock(proposal_id):
            self._reopen_unlocked(self._get(proposal_id), operation_ids, reopened_by)
            return self._get(proposal_id)

    def _reopen_unlocked(
        self,
        proposal: ChangeProposal,
        operation_ids: Iterable[str],
        reopened_by: str,
        then: Callable[[], None] | None = None,
    ) -> None:
        """
        `reopen`, under the proposal's lock already held. `then` runs inside
        the same transaction once the operations are reopened (a split of a
        decided element, #2137): if it raises, the reopen is rolled back too.
        """
        proposal_id = proposal.id
        _refuse_closed(proposal)
        if proposal.landed is not None:
            raise ChangeProposalStateError(
                f"Change proposal {proposal_id} has landed; its decisions can't change"
            )
        by_id = {o.id: o for o in proposal.operations}
        ids = list(dict.fromkeys(operation_ids))
        unknown = [i for i in ids if i not in by_id]
        if unknown:
            raise ValueError(f"Change proposal {proposal.id} has no operations {unknown}")
        chosen = [by_id[i] for i in ids]
        for operation in chosen:
            if operation.op is not OperationType.CREATE or operation.kind not in (
                K.INDIVIDUAL,
                K.RELATIONSHIP,
            ):
                raise ValueError(
                    f"seq {operation.seq} is a {operation.kind.value} {operation.op.value};"
                    " only an individual or relationship create can be reopened"
                )
        undecided = [
            o.seq
            for o in chosen
            if o.status not in (OperationStatus.APPLIED, OperationStatus.REJECTED)
        ]
        if undecided:
            raise ChangeProposalStateError(
                f"Can't reopen operations of change proposal {proposal.id} that are not"
                f" decided (seq {undecided})"
            )
        carried = [
            o.seq
            for o in chosen
            if o.kind is K.RELATIONSHIP and o.reason_code is RejectionReason.SPLIT
        ]
        if carried:
            raise ChangeProposalStateError(
                f"seq {carried} were carried over to the parts of a split element; reopen"
                " the element to undo the split"
            )
        split = [o for o in chosen if o.reason_code is RejectionReason.SPLIT]
        # The relationships a split carried over reopen with it.
        chosen += [r for o in split for r in _carried_by_split(proposal, o)]
        # What a split made goes, and what it applied is undone (#1679).
        made = {o.id for o in split}
        made |= {r.id for o in split for r in _carried_by_split(proposal, o)}
        unsplit = [o for o in proposal.operations if o.split_from in made]
        _check_unsplit(proposal, unsplit)
        gone = _with_dependents(proposal, unsplit) if unsplit else []
        reopened = _with_dependents(proposal, chosen)
        gone_ids = {o.id for o in gone}
        reopened = [o for o in reopened if o.id not in gone_ids]
        undo = sorted(
            {
                o.result_entity_id
                for o in reopened + gone
                if o.status is OperationStatus.APPLIED and o.result_entity_id and not o.matched
            }
        )

        def close(_result: RevertResult | None) -> None:
            # Inside the revert's transaction: the operations reopen with the undo.
            for operation in reopened + gone:
                operation.status = OperationStatus.PENDING
                operation.reason = None
                operation.reason_code = None
                operation.applied_fields = None
                operation.result_entity_id = None
                operation.resolution = None
                operation.type_change = None
            for operation in gone:
                operation.status = OperationStatus.WITHDRAWN
                operation.reason = UNSPLIT_REASON
            changed = sorted(reopened + gone, key=lambda o: o.seq)
            self._proposals.save_operations(proposal.id, changed)
            self._proposals.supersede_operation_decisions(
                proposal.id,
                [o.id for o in changed],
                datetime.now(timezone.utc),
                reopened_by,
            )
            if self._sources is not None:
                self._sources.delete_for_operations(proposal.id, [o.seq for o in changed])
            if proposal.status is ProposalStatus.DONE:
                self._proposals.set_status(proposal.id, ProposalStatus.OPEN)
                # A reversal decided again no longer stands (#2078)
                self._unmark_reversed_by(proposal.id)
            if then is not None:
                then()

        if undo:
            self._revert.revert_with_summary(proposal.id, on_reverted=close, entity_ids=undo)
        else:
            with self._atomic():
                close(None)

    def propose_reversal(self, proposal_id: str) -> ChangeProposal:
        """
        Revert a decided proposal by proposing its reversal (#1667, #2078): a
        new proposal, built from the run's change events against the state as it
        is now, that does the opposite (see `domain.versioning.reversal`). This
        is the only way to revert a proposal: later proposals build on what it
        applied, so it is never undone in place or reopened. A person decides
        the reversal like any other, one operation at a time or all at once;
        the approval policy never applies it. It is linked to the original (a
        `reverses` link). The original becomes reversed once the reversal takes
        effect: when it is decided with a change applied, or, for an original
        its client landed in its source, when the reversal lands too
        (`mark_landed`).

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If it is still open (decide its pending
                operations first), is already reversed, reverted or withdrawn,
                is itself a reversal, has an open reversal, has events a
                proposal can't undo, or has nothing left to undo
        """
        with self._lock(proposal_id):
            original = self._get(proposal_id)
            if original.status is ProposalStatus.REVERSED:
                raise ChangeProposalStateError(f"Change proposal {proposal_id} is already reversed")
            if original.status in (ProposalStatus.REVERTED, ProposalStatus.WITHDRAWN):
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is {original.status.value}: what it applied"
                    " is already undone"
                )
            if original.status is not ProposalStatus.DONE:
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is still open; decide its pending"
                    " operations before reverting it"
                )
            links = self._proposals.links_of(proposal_id)
            if any(
                link.kind is ProposalLinkKind.REVERSES and link.source_proposal_id == proposal_id
                for link in links
            ):
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is itself a reversal; propose the changes"
                    " again instead of reversing it"
                )
            for link in links:
                if (
                    link.kind is ProposalLinkKind.REVERSES
                    and link.target_proposal_id == proposal_id
                ):
                    reversal = self._get(link.source_proposal_id)
                    if reversal.status is ProposalStatus.OPEN:
                        raise ChangeProposalStateError(
                            f"Change proposal {proposal_id} already has an open reversal,"
                            f" {reversal.id}; decide it first"
                        )

            def current(kind: OperationKind, entity_id: str) -> dict[str, Any] | None:
                found = self._load(kind, entity_id)
                return entity_snapshot(found) if found is not None else None

            plan = plan_reversal(
                self._revert.reversible_events(proposal_id),
                current,
                DATA_FIELD,
                lambda kind: OPERATION_FIELDS[kind].update,
            )
            if plan.unplanned:
                raise ChangeProposalStateError(
                    "Its reversal can't be planned: " + "; ".join(plan.unplanned)
                )
            if not plan.operations:
                raise ChangeProposalStateError(
                    f"Nothing is left to undo of change proposal {proposal_id}"
                )
            taxonomy = self._repo.get_taxonomy(original.taxonomy_id)
            left_out = (
                f" {plan.skipped} changes need no undoing (already undone, or made and removed"
                " again by the proposal)."
                if plan.skipped
                else ""
            )
            reversal = ChangeProposal(
                id=str(uuid4()),
                taxonomy_id=original.taxonomy_id,
                title=f"Reversal of: {original.title}"[:MAX_TITLE_CHARS],
                rationale=f"Undoes change proposal {original.id}.{left_out}",
                source=ProposalSource.USER,
                source_detail="reversal",
                created_at=datetime.now(timezone.utc),
                operations=plan.operations,
                source_revision=taxonomy.source_revision if taxonomy else None,
                client_metadata={**self._recorded_metadata, "reverses": original.id},
                dataset_id=original.dataset_id,
                review_only=True,
            )
            with self._atomic():
                stored = self._proposals.create(reversal)
                self._proposals.add_link(
                    ProposalLink(
                        stored.id, ProposalLinkKind.REVERSES, original.id, reversal.created_at
                    )
                )
            return self._get(stored.id)

    # ---------------------------------------------------- amend and withdraw

    def amend(
        self,
        proposal_id: str,
        replace: Sequence[OperationDraft] = (),
        add: Sequence[OperationDraft] = (),
        remove: Sequence[int] = (),
        dry_run: bool = False,
        title: str | None = None,
        rationale: str | None = None,
        add_bulk: Sequence[BulkDraft] = (),
    ) -> ChangeProposal:
        """
        Change an open proposal in place, as its proposer (#1624): replace
        pending (or failed) operations by seq, add operations, remove pending
        ones, and restate its title and rationale (#2077), so a rebase leaves
        no stale instruction behind. Each replacement and addition is validated and scoped as propose
        does, against the operations the proposal keeps. A replaced operation
        keeps its id, goes back to pending, and records what it replaced in
        amendments (with amended_at); an added one carries amended_at too; a
        removed one is withdrawn, not a decision. The approval policy then runs
        over what changed, as on propose. Applied, rejected and withdrawn
        operations never change.

        Args:
            replace: Whole operations, each by the seq it replaces
            add: Operations with seqs the proposal doesn't have
            remove: Seqs of pending operations to withdraw
            dry_run: Validate only; the amended proposal is returned unstored
            title: Its new title (None: kept); never blank
            rationale: Its new rationale as a whole (None: kept; blank: cleared).
                Neither is a change to review: no operation goes back to pending
            add_bulk: Bulk filters to add (#1468), expanded as in propose into
                operations numbered after every seq the proposal has; the cap
                counts the proposal's operations after expansion, and an
                explicit operation (new or kept) on an individual a filter
                covers is refused

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If it isn't open
            ProposalValidationError: With every problem found; nothing changes
        """
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            if proposal.status is not ProposalStatus.OPEN:
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is {proposal.status.value}; only an open"
                    " proposal can be amended"
                )
            amended, changed = self._amended(
                proposal, replace, add, remove, dry_run, title, rationale, add_bulk
            )
            if dry_run:
                return amended
            replaced = [o for o in amended.operations if o.id in changed and o.amendments]
            removed = [o for o in amended.operations if o.seq in set(remove)]
            added = [o for o in amended.operations if o.id in changed and not o.amendments]
            with self._atomic():
                if (amended.title, amended.rationale) != (proposal.title, proposal.rationale):
                    self._proposals.set_summary(proposal.id, amended.title, amended.rationale)
                if replaced or removed:
                    self._proposals.amend_operations(proposal.id, [*replaced, *removed])
                if amended.dataset_id != proposal.dataset_id:
                    self._proposals.set_dataset(proposal.id, amended.dataset_id)
                if added:
                    self._proposals.add_operations(proposal.id, added)
                if amended.status is not proposal.status:
                    self._proposals.set_status(proposal.id, amended.status)
                if amended.status is ProposalStatus.WITHDRAWN and self._sources is not None:
                    # Every operation removed: withdraw's close-out (nothing was applied)
                    self._sources.delete_for_proposal(proposal.id)
        return self._auto_apply(self._get(proposal_id), only=changed)

    def _amend_bulk(
        self,
        proposal: ChangeProposal,
        dataset_id: str | None,
        replace: Sequence[OperationDraft],
        add: Sequence[OperationDraft],
        removed: set[int],
        add_bulk: Sequence[BulkDraft],
    ) -> list[OperationDraft]:
        """
        What an amendment's bulk filters expand into, after the seqs the
        proposal has (withdrawn ones too) and the amendment's own. Refused
        with every problem found when a filter can't be expanded, the proposal
        would pass MAX_OPERATIONS, or an operation that stays or is added
        names an individual a filter covers.
        """
        errors: list[OperationError] = []
        changed = [*replace, *add]
        first_seq = 1 + max(
            [*(o.seq for o in proposal.operations), *(d.seq for d in changed if _is_seq(d.seq))],
            default=0,
        )
        expanded, covered = self._expand_bulk(
            proposal.taxonomy_id, dataset_id, add_bulk, first_seq, errors
        )
        replaced = {d.seq for d in replace}
        kept = [
            o
            for o in proposal.operations
            if o.seq not in removed
            and o.seq not in replaced
            and o.status is not OperationStatus.WITHDRAWN
        ]
        for draft in changed:
            why = self._covering(draft.target_id, draft.fields, covered)
            if why is not None:
                errors.append(OperationError(draft.seq, "conflicting_op", why))
        for operation in kept:
            why = (
                None
                if operation.decided
                else self._covering(operation.target_id, operation.fields, covered)
            )
            if why is not None:
                errors.append(OperationError(operation.seq, "conflicting_op", why))
        total = len(kept) + len(changed) + len(expanded)
        if expanded and total > MAX_OPERATIONS:
            errors.append(self._too_many(total))
        if errors:
            raise ProposalValidationError(errors)
        return expanded

    def _amended(
        self,
        proposal: ChangeProposal,
        replace: Sequence[OperationDraft],
        add: Sequence[OperationDraft],
        remove: Sequence[int],
        dry_run: bool = False,
        title: str | None = None,
        rationale: str | None = None,
        add_bulk: Sequence[BulkDraft] = (),
    ) -> tuple[ChangeProposal, set[str]]:
        """The proposal as the amendment leaves it, and the ids of the operations it changed."""
        errors: list[OperationError] = []
        if not (replace or add or remove or add_bulk or title is not None or rationale is not None):
            errors.append(
                OperationError(
                    None,
                    "invalid",
                    "An amendment needs at least one of title, rationale, replace, add,"
                    " add_bulk or remove",
                )
            )
        if title is not None and not title.strip():
            errors.append(OperationError(None, "invalid", "A proposal's title can't be blank"))
        by_seq = {o.seq: o for o in proposal.operations}
        replaced = {d.seq: d for d in replace}
        added = {d.seq: d for d in add}
        removed = set(remove)
        mentioned = [*(d.seq for d in replace), *(d.seq for d in add), *remove]
        for seq in sorted({x for x in mentioned if mentioned.count(x) > 1}, key=str):
            errors.append(OperationError(seq, "invalid", f"seq {seq} is named more than once"))
        for seq in [*replaced, *removed]:
            current = by_seq.get(seq) if isinstance(seq, int) else None
            if current is None:
                errors.append(OperationError(seq, "unknown_seq", f"The proposal has no seq {seq}"))
            elif current.decided:
                errors.append(
                    OperationError(
                        seq,
                        "decided",
                        f"seq {seq} is {current.status.value}; only a pending or failed"
                        " operation can change",
                    )
                )
            elif seq in removed and current.status is not OperationStatus.PENDING:
                # The owner's rule: only a pending one is removed (a failed one is decided)
                errors.append(
                    OperationError(
                        seq,
                        "decided",
                        f"seq {seq} is {current.status.value}; only a pending operation is"
                        " removed (replace it, or a reviewer rejects it)",
                    )
                )
        for seq in added:
            if seq in by_seq:
                errors.append(
                    OperationError(seq, "invalid", f"seq {seq} is taken; add with a new seq")
                )
            elif isinstance(seq, bool) or not isinstance(seq, int) or not 0 <= seq <= MAX_SEQ:
                errors.append(
                    OperationError(seq, "invalid", f"seq must be an integer from 0 to {MAX_SEQ}")
                )
        if errors:
            raise ProposalValidationError(errors)

        changed: dict[int, ProposedOperation] = {}
        refs: dict[str, OperationKind] = {}
        created: dict[str, ProposedOperation] = {}
        deleted: dict[str, int] = {}
        planned: dict[str, str | None] = {}
        mapping_plan = _MappingPlan()
        taxonomy_id = proposal.taxonomy_id
        dataset_id = proposal.dataset_id
        drafts = [*replace, *add]
        if dataset_id is None and (
            add_bulk or any(str(getattr(d.kind, "value", d.kind)) in _DATA_KINDS for d in drafts)
        ):
            # A schema-only proposal taking its first data operation: resolved as propose does
            try:
                dataset_id = self._proposal_dataset(taxonomy_id, None, dry_run)
            except _Invalid as exc:
                raise ProposalValidationError([OperationError(None, exc.code, exc.message)])
        if add_bulk:
            added.update(
                {
                    d.seq: d
                    for d in self._amend_bulk(proposal, dataset_id, replace, add, removed, add_bulk)
                }
            )
        for seq in sorted((set(by_seq) - removed) | set(added)):
            draft = replaced.get(seq) or added.get(seq)
            if draft is None:
                kept = by_seq[seq]
                if kept.status is OperationStatus.WITHDRAWN:
                    continue
                # What a kept operation proposes still constrains the changed ones
                # (conflicts are checked over the final list below).
                for check in (
                    lambda: self._check_predicate(kept, taxonomy_id, planned),
                    lambda: self._check_predicate_op(kept, taxonomy_id, planned, deleted),
                    lambda: self._check_mapping_op(kept, taxonomy_id, refs, mapping_plan),
                ):
                    try:
                        check()
                    except _Invalid:
                        pass
                if kept.ref and kept.op is OperationType.CREATE:
                    refs.setdefault(kept.ref, kept.kind)
                    created.setdefault(kept.ref, kept)
                continue
            try:
                operation = self._validated(draft, refs, created)
                self._check_dataset(operation, dataset_id)
                self._check_alternatives(operation, taxonomy_id, dataset_id)
                self._check_resolves_claims(operation, taxonomy_id)
                self._check_predicate(operation, taxonomy_id, planned)
                self._check_predicate_op(operation, taxonomy_id, planned, deleted)
                self._check_mapping_op(operation, taxonomy_id, refs, mapping_plan)
                changed[seq] = operation
                if operation.ref and operation.op is OperationType.CREATE:
                    created.setdefault(operation.ref, operation)
            except _Invalid as exc:
                errors.append(OperationError(seq, exc.code, exc.message))
            if draft.ref and draft.op == OperationType.CREATE:
                try:
                    refs.setdefault(draft.ref, OperationKind(draft.kind))
                except ValueError:
                    pass
        # No two operations of the final list touch one field, or a deleted target,
        # where one of them is what the amendment changes (kept ones at any seq).
        touched: dict[tuple[str, str], int] = {}
        final_deleted: dict[str, int] = {}
        changed_seqs = set(changed)
        for seq in sorted((set(by_seq) - removed) | set(changed)):
            operation = changed.get(seq) or by_seq[seq]
            if operation.status is OperationStatus.WITHDRAWN:
                continue
            conflict = self._conflict(operation, touched, final_deleted)
            if conflict is None:
                continue
            partner, why = conflict
            if seq in changed_seqs:
                # A filter can't leave an individual out, so what a person already
                # decided on it doesn't conflict with the operation the filter made
                decided = by_seq.get(partner)
                if operation.bulk and decided is not None and decided.decided:
                    continue
                errors.append(OperationError(seq, "conflicting_op", why))
            elif partner in changed_seqs:
                errors.append(
                    OperationError(partner, "conflicting_op", f"it conflicts with seq {seq}: {why}")
                )
        # A ref the amendment drops can't still be used by what stays.
        for seq in [*removed, *replaced]:
            old_ref = by_seq[seq].ref
            if not old_ref or old_ref in refs:
                continue
            users = [
                o.seq
                for o in proposal.operations
                if o.seq not in removed
                and o.seq not in replaced
                and not o.decided
                and _uses_ref(o, old_ref)
            ] + [o.seq for o in changed.values() if _uses_ref(o, old_ref)]
            if users:
                errors.append(
                    OperationError(
                        seq,
                        "ref_in_use",
                        f"seq {', '.join(map(str, sorted(users)))} still use ${old_ref}",
                    )
                )
        if errors:
            raise ProposalValidationError(errors)

        now = datetime.now(timezone.utc)
        operations: list[ProposedOperation] = []
        for operation in proposal.operations:
            if operation.seq in replaced:
                new = changed[operation.seq]
                new.id = operation.id
                new.amendments = [*operation.amendments, _version_of(operation, now)]
                new.amended_at = now
                operations.append(new)
            elif operation.seq in removed:
                operations.append(
                    replace_fields(
                        operation, status=OperationStatus.WITHDRAWN, reason=REMOVED_REASON
                    )
                )
            else:
                operations.append(operation)
        for seq in added:
            changed[seq].amended_at = now
            operations.append(changed[seq])
        amended = replace_fields(
            proposal,
            operations=operations,
            dataset_id=dataset_id,
            title=proposal.title if title is None else title.strip(),
            rationale=(proposal.rationale if rationale is None else (rationale.strip() or None)),
        )
        amended.settle_status()
        return amended, {o.id for o in changed.values()}

    def withdraw(
        self,
        proposal_id: str,
        superseded_by: str | None = None,
        note: str | None = None,
        withdrawn_by: str = DECIDED_BY_USER,
    ) -> ChangeProposal:
        """
        Withdraw an open proposal, as its proposer (#1624): undo it whole. What
        it applied is rolled back in one transaction (its decisions superseded),
        its undecided operations are withdrawn (not a decision), and it ends
        withdrawn, never half-applied. With superseded_by, the proposal that
        replaces it is linked to it (supersedes).

        Raises:
            ChangeProposalNotFoundError: If either proposal does not exist
            ChangeProposalStateError: If it isn't open, or names itself
            RevertConflictError, RevertRefusedError: From RevertService when
                what it applied can't be rolled back; nothing is changed
        """
        if superseded_by is not None:
            if superseded_by == proposal_id:
                raise ChangeProposalStateError("A proposal can't supersede itself")
            replacement = self._get(superseded_by)
            if replacement.taxonomy_id != self._get(proposal_id).taxonomy_id:
                raise ChangeProposalStateError(
                    f"Change proposal {superseded_by} is about another taxonomy"
                )
            if replacement.status in (ProposalStatus.WITHDRAWN, ProposalStatus.REVERTED):
                # A withdrawn one can't stand in for it (this also rules out A <-> B)
                raise ChangeProposalStateError(
                    f"Change proposal {superseded_by} is {replacement.status.value}; it"
                    " can't supersede another"
                )
        copies = self._duplicates_of(self._get(proposal_id))
        with ExitStack() as stack:
            for locked in sorted({proposal_id, *copies}):
                stack.enter_context(self._lock(locked))
            proposal = self._get(proposal_id)
            if proposal.status is not ProposalStatus.OPEN:
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is {proposal.status.value}; only an open"
                    " proposal can be withdrawn"
                )
            copies = {
                pid: ids for pid, ids in self._duplicates_of(proposal).items() if pid in copies
            }

            def close_proposal(_result: RevertResult) -> None:
                # Inside the rollback's transaction: the status commits with it.
                now = datetime.now(timezone.utc)
                undecided = proposal.pending
                for operation in undecided:
                    operation.status = OperationStatus.WITHDRAWN
                    operation.reason = WITHDRAWN_REASON
                if undecided:
                    self._proposals.save_operations(proposal.id, undecided)
                self._proposals.supersede_decisions(proposal.id, now, withdrawn_by)
                if self._sources is not None:
                    self._sources.delete_for_proposal(proposal.id)
                self._proposals.set_status(proposal.id, ProposalStatus.WITHDRAWN)
                self._reopen_duplicates(copies, withdrawn_by)
                if superseded_by is not None:
                    self._proposals.add_link(
                        ProposalLink(
                            superseded_by, ProposalLinkKind.SUPERSEDES, proposal.id, now, note
                        )
                    )

            self._revert.revert_with_summary(proposal.id, on_reverted=close_proposal)
        return self._get(proposal_id)

    def close_superseded(
        self, proposal_id: str, superseded_by: str | None = None
    ) -> ChangeProposal:
        """
        End a proposal whose every operation was rejected as superseded
        (a newer import of the same bundle) as withdrawn, not done: it reads as
        superseded. With superseded_by, the proposal that replaces it is linked
        to it (supersedes). Nothing was applied, so there is nothing to roll back.

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If it is not done, has an operation that is
                not rejected, or names itself
        """
        if superseded_by == proposal_id:
            raise ChangeProposalStateError("A proposal can't supersede itself")
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            if proposal.status is not ProposalStatus.DONE or any(
                o.status is not OperationStatus.REJECTED for o in proposal.operations
            ):
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is not one whose operations were all rejected"
                )
            self._proposals.set_status(proposal_id, ProposalStatus.WITHDRAWN)
            if superseded_by is not None:
                self._proposals.add_link(
                    ProposalLink(
                        superseded_by,
                        ProposalLinkKind.SUPERSEDES,
                        proposal_id,
                        datetime.now(timezone.utc),
                    )
                )
        return self._get(proposal_id)

    def links_of(self, proposal_id: str) -> list[ProposalLink]:
        """Every link from or to the proposal (supersedes, reverses), oldest first."""
        return self._proposals.links_of(proposal_id)

    def links_of_many(self, proposal_ids: Sequence[str]) -> dict[str, list[ProposalLink]]:
        """Each proposal's links, as links_of reads them, in one read."""
        return self._proposals.links_of_many(proposal_ids)

    def get_many(
        self, proposal_ids: Sequence[str], with_operations: bool = True
    ) -> dict[str, ChangeProposal]:
        """The proposals that exist, by id, in one read (operations left out when asked)."""
        return self._proposals.get_many(proposal_ids, with_operations)

    def _duplicates_of(self, proposal: ChangeProposal) -> dict[str, list[str]]:
        """
        Other proposals' operations closed as duplicates of what this one landed
        (decide_copies): their result is an individual it created, or their
        decision was taken comparing with it. Proposal id -> operation ids.
        """
        created = {
            o.result_entity_id
            for o in proposal.operations
            if o.status is OperationStatus.APPLIED
            and o.op is OperationType.CREATE
            and o.kind is K.INDIVIDUAL
            and not o.matched
        }
        found: dict[str, list[str]] = {}
        loaded: dict[str, ChangeProposal | None] = {}
        for decision in self._proposals.list_decisions(
            DecisionFilter(taxonomy_id=proposal.taxonomy_id, decision=DecisionKind.REJECTED)
        ):
            if decision.proposal_id == proposal.id or decision.operation_id in found.get(
                decision.proposal_id, ()
            ):
                continue
            compared = (decision.comparison or {}).get("with_proposal_id") == proposal.id
            if not compared and decision.result_entity_id not in created:
                continue
            if decision.proposal_id not in loaded:
                loaded[decision.proposal_id] = self._proposals.get(decision.proposal_id)
            other = loaded[decision.proposal_id]
            operation = next(
                (o for o in (other.operations if other else ()) if o.id == decision.operation_id),
                None,
            )
            if operation is not None and _closed_as_duplicate(operation):
                found.setdefault(decision.proposal_id, []).append(operation.id)
        return found

    def _reopen_duplicates(self, copies: Mapping[str, list[str]], reverted_by: str) -> None:
        """
        Reopen copies closed as duplicates of what a revert undid: pending
        again, their decisions superseded, their proposal open.
        """
        now = datetime.now(timezone.utc)
        for proposal_id, operation_ids in copies.items():
            proposal = self._get(proposal_id)
            reopened = [
                o for o in proposal.operations if o.id in operation_ids and _closed_as_duplicate(o)
            ]
            for operation in reopened:
                operation.status = OperationStatus.PENDING
                operation.result_entity_id = None
                operation.reason = None
                operation.reason_code = None
            if not reopened:
                continue
            self._proposals.save_operations(proposal_id, reopened)
            self._proposals.supersede_operation_decisions(
                proposal_id, [o.id for o in reopened], now, reverted_by
            )
            if proposal.status is ProposalStatus.DONE:
                self._proposals.set_status(proposal_id, ProposalStatus.OPEN)

    # ------------------------------------------------------------------ landing

    def mark_landed(self, proposal_id: str, revision: SourceRevision) -> ChangeProposal:
        """
        Record that the client landed the decided proposal in its source at this
        revision. Marking it again with the same revision changes nothing; another
        revision replaces the landing (a re-landing records its latest commit).

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ChangeProposalStateError: If it is still open (only a decided
                proposal can land) or reverted
            ValueError: If the revision has no commit
        """
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            if proposal.status is not ProposalStatus.DONE:
                raise ChangeProposalStateError(
                    f"Change proposal {proposal_id} is {proposal.status.value}; only a"
                    " done proposal can be marked landed"
                )
            if proposal.landed is not None and proposal.landed.revision == revision:
                return proposal
            self._proposals.set_landed(
                proposal_id, Landing(revision=revision, landed_at=datetime.now(timezone.utc))
            )
            self._reversal_landed(proposal_id)
            return self._get(proposal_id)

    def _reversal_landed(self, reversal_id: str) -> None:
        """
        A reversal landed in its source: an original its client landed there
        too is reversed now (#1667), whether the reversal applied all of its
        changes or only some.
        """
        self._reverse_originals(reversal_id, landed=True, by=DECIDED_BY_USER)

    def _reversal_decided(self, proposal: ChangeProposal, by: str) -> None:
        """
        A reversal just decided with a change applied undoes an original that
        never landed in a source (#2078): nothing else will bring its changes
        back. An original its client landed waits for the reversal to land.
        """
        if proposal.status is ProposalStatus.DONE and any(
            o.status is OperationStatus.APPLIED for o in proposal.operations
        ):
            self._reverse_originals(proposal.id, landed=False, by=by)

    def _reverse_originals(self, reversal_id: str, landed: bool, by: str) -> None:
        """
        Mark reversed each done proposal the reversal reverses that has (or,
        with landed False, hasn't) landed. What it applied no longer stands, as
        when it was withdrawn: its applied decisions are superseded in gold and
        the passages it recorded as provenance are dropped.
        """
        for link in self._proposals.links_of(reversal_id):
            if link.kind is not ProposalLinkKind.REVERSES or link.source_proposal_id != reversal_id:
                continue
            original = self._proposals.get(link.target_proposal_id)
            if original is None or original.status is not ProposalStatus.DONE:
                continue
            if (original.landed is not None) is not landed:
                continue
            with self._atomic():
                self._proposals.set_status(original.id, ProposalStatus.REVERSED)
                self._proposals.supersede_decisions(original.id, datetime.now(timezone.utc), by)
                if self._sources is not None:
                    self._sources.delete_for_proposal(original.id)

    def clear_landing(self, proposal_id: str) -> ChangeProposal:
        """
        Forget that the proposal landed (a person correcting a wrong mark).

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
        """
        with self._lock(proposal_id):
            proposal = self._get(proposal_id)
            if proposal.landed is None:
                return proposal
            self._proposals.set_landed(proposal_id, None)
            self._unmark_reversed_by(proposal_id)
            return self._get(proposal_id)

    def _unmark_reversed_by(self, reversal_id: str) -> None:
        """
        A reversal no longer stands (its landing cleared, #1667, or a change of
        it reopened, #2078): the proposal it reversed is done again. Its
        superseded decisions and dropped provenance stay as they are.
        """
        for link in self._proposals.links_of(reversal_id):
            if link.kind is not ProposalLinkKind.REVERSES or link.source_proposal_id != reversal_id:
                continue
            original = self._proposals.get(link.target_proposal_id)
            if original is not None and original.status is ProposalStatus.REVERSED:
                self._proposals.set_status(original.id, ProposalStatus.DONE)

    def _mirrored(self, taxonomy_id: str) -> bool:
        taxonomy = self._repo.get_taxonomy(taxonomy_id)
        return taxonomy is not None and taxonomy.mirrored

    # ------------------------------------------------------------------ helpers

    def list_decisions(
        self, filters: DecisionFilter, limit: int | None = None, offset: int = 0
    ) -> list[ProposalDecision]:
        """
        Decisions matching the filters, oldest first (limit None: all).

        Raises:
            EntityNotFoundError: If filters name a taxonomy that does not exist
        """
        self._check_taxonomy(filters)
        return self._proposals.list_decisions(filters, limit, offset)

    def count_decisions(self, filters: DecisionFilter) -> int:
        """Count decisions matching the filters (EntityNotFoundError as list_decisions)."""
        self._check_taxonomy(filters)
        return self._proposals.count_decisions(filters)

    def decisions_of(self, proposal_id: str) -> dict[str, ProposalDecision]:
        """Operation id -> its latest decision, superseded or not."""
        return latest_decisions(self._proposals, proposal_id)

    def _check_taxonomy(self, filters: DecisionFilter) -> None:
        if filters.taxonomy_id is not None and self._repo.get_taxonomy(filters.taxonomy_id) is None:
            raise EntityNotFoundError("Taxonomy", filters.taxonomy_id)

    def get(self, proposal_id: str) -> ChangeProposal:
        """
        The proposal, by its id or by the start of it (4 or more characters, as the
        UI shows it), or ChangeProposalNotFoundError. A start several proposals share
        is not found either: the error says to pass the full id.
        """
        proposal = self._proposals.get(proposal_id)
        if proposal is not None:
            return proposal
        prefix = id_prefix_of(proposal_id)
        if prefix is None:
            raise ChangeProposalNotFoundError(proposal_id, _FULL_ID_HINT)
        found = [
            p
            for p in self._proposals.list_proposals(
                ProposalFilter(query=prefix), limit=MAX_PREFIX_CANDIDATES, with_operations=False
            )
            if p.id.lower().startswith(prefix)
        ]
        if len(found) == 1:
            return self._get(found[0].id)
        if found:
            raise ChangeProposalNotFoundError(
                proposal_id, f"{len(found)} proposals start with it; {_FULL_ID_HINT}"
            )
        raise ChangeProposalNotFoundError(proposal_id, _FULL_ID_HINT)

    def _lock(self, proposal_id: str) -> threading.Lock:
        """
        The lock that serializes apply, reject and revert of one proposal
        (in-process). Only an existing proposal gets one, so the map holds at
        most one lock per proposal decided on in this process.

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
        """
        self._get(proposal_id)
        with self._locks_guard:
            return self._locks.setdefault(proposal_id, threading.Lock())

    def list_proposals(
        self,
        taxonomy_id: str | None = None,
        status: ProposalStatus | None = None,
        source: ProposalSource | None = None,
        limit: int = 50,
        offset: int = 0,
        landed: bool | None = None,
        implementation_id: str | None = None,
        dataset_id: str | None = None,
        source_id: str | None = None,
        pipeline_type: str | None = None,
        query: str | None = None,
        with_operations: bool = True,
    ) -> list[ChangeProposal]:
        """
        Proposals, newest first, optionally filtered (see ProposalFilter).
        landed False lists the proposals with something their client hasn't
        landed yet: never one with no applied operation, a re-import or a
        dataset proposal (#1634). implementation_id and pipeline_type list
        those whose origin names that pipeline implementation (e.g.
        "gold_check") or type. query matches words in the title and rationale,
        or the start of the id (see ProposalFilter). with_operations False leaves the operations out
        (read operation_tallies for their counts).
        """
        filters = ProposalFilter(
            taxonomy_id=taxonomy_id,
            status=status,
            source=source,
            landed=landed,
            implementation_id=implementation_id,
            dataset_id=dataset_id,
            source_id=source_id,
            pipeline_type=pipeline_type,
            query=query,
        )
        return self._proposals.list_proposals(filters, limit, offset, with_operations)

    def count_proposals(
        self,
        taxonomy_id: str | None = None,
        status: ProposalStatus | None = None,
        source: ProposalSource | None = None,
        landed: bool | None = None,
        implementation_id: str | None = None,
        dataset_id: str | None = None,
        source_id: str | None = None,
        pipeline_type: str | None = None,
        query: str | None = None,
    ) -> int:
        """How many proposals match the filters (as list_proposals reads them)."""
        return self._proposals.count_proposals(
            ProposalFilter(
                taxonomy_id=taxonomy_id,
                status=status,
                source=source,
                landed=landed,
                implementation_id=implementation_id,
                dataset_id=dataset_id,
                source_id=source_id,
                pipeline_type=pipeline_type,
                query=query,
            )
        )

    def operation_tallies(self, proposal_ids: Sequence[str]) -> dict[str, list[OperationCount]]:
        """Each proposal's operations counted by op, kind, status and scope, without loading them."""
        return self._proposals.operation_tallies(proposal_ids)

    def stale_operation_ids(self, proposal: ChangeProposal) -> set[str]:
        """
        Ids of the pending or failed operations that applying now would fail as
        stale: the target is gone, or a field it touches changed since proposed.
        Creates are never stale, nor is an update of a class the proposal creates
        (its base is read when it applies; #1983).
        """
        stale: set[str] = set()
        for operation in proposal.pending:
            if operation.op is OperationType.CREATE or _is_ref(operation.target_id):
                continue
            try:
                self._check_fresh(operation, forced=False)
            except _ApplyFailed:
                stale.add(operation.id)
        return stale

    def in_use_blockers(self, proposal: ChangeProposal) -> dict[str, DeleteBlockers]:
        """
        For each pending or failed relationship-type (property) delete whose type
        relationships still use: those relationships, with each end's classes,
        and the other types every one of them fits (never a type another
        awaiting operation of the proposal deletes). Relationships an awaiting
        relationship delete of the proposal removes don't count (a bundle
        import deletes them before their type), so a delete they all cover has
        none; applying it waits until those relationship deletes are applied
        or rejected, so it acts on the same relationships review showed.
        Applying a blocked delete as proposed fails; it needs a
        resolution (see `apply`). The same for each pending or failed property
        update that retargets its type (another pair of domain and range
        classes) while relationships use it.
        """
        return self.in_use(proposal, with_usage=False)[0]

    def mapping_uses(
        self,
        proposal: ChangeProposal,
        with_fixes: bool = True,
        mapping_id: str | None = None,
        owner_proposals: dict[str, list[ChangeProposal]] | None = None,
    ) -> dict[str, list[MappingUse]]:
        """
        For each pending or failed operation that would orphan a mapping rule
        (#1753): the rules (and mappings' settings) that name what it removes,
        on either taxonomy: a delete of a class (or its attributes), predicate,
        relationship type or attribute, or an attribute update that stops
        allowing a value a rule's guard tests. Applying one fails
        (mapping_in_use) while any rule still names the entity.

        A use is marked fixed_by_seq when another pending operation of the
        proposal deletes or updates that rule (or its mapping) so it no longer
        names the entity; that operation must apply first. Rules of another
        taxonomy are never fixed by a proposal on this one.

        A use nothing fixes yet carries suggested_fixes (#1871): the edits that
        would stop the rule naming the entity, each a ready mapping_rule or
        mapping operation (see `domain.mapping.fixes`). A fix for a rule of this
        taxonomy has the seq it takes, one per rule: the highest free seq ahead
        of the first change that names it (and after the create of a successor
        it names), else the next free seq after the proposal's last: applied
        with the change, it still runs first (see `_fixes_first`). A fix leaves
        out everything the proposal's deletes remove, not only what its own change removes. A rule of another
        taxonomy gets no seq: its fix is proposed on the taxonomy that owns it.

        A class, predicate or relationship-type delete (a merge, split or
        rename too) gets a retarget per replacement candidate (#1867): the
        successor it names, a class's parent, a same-named entity on the
        taxonomy (see `domain.versioning.rule_replacements`), each with its
        basis; every rule update carries its effect, what the rule would then
        match in its source taxonomy's data. None is picked for the user.
        with_fixes False leaves the suggested fixes out, for a caller that only
        needs which operations are blocked. mapping_id keeps only the uses of
        that mapping, so the fixes of other mappings' rules are not worked out.
        owner_proposals caches the open proposals read per owning taxonomy (for
        fixed_elsewhere, #1866): a caller reading many proposals passes one dict.
        """
        if self._mappings is None:
            return {}
        found: dict[str, list[MappingUse]] = {}
        taken = {o.seq for o in proposal.operations}
        successors = {
            str(o.target_id): o.proposed_replacement_id
            for o in proposal.pending
            if o.op is OperationType.DELETE and o.proposed_replacement_id
        }
        ref_seqs = {
            f"{_REF_PREFIX}{o.ref}": o.seq for o in proposal.operations if o.ref is not None
        }
        # Everything the proposal's deletes remove, so a fix for one delete's use
        # doesn't still name what another delete removes (the same rule may be
        # named by both), and one rule's fixes share one seq, ahead of the first change
        gone = [e for o in proposal.pending for e in self._removed_entities(o)]
        seqs: dict[str, int] = {}
        effects: dict[str, RuleEffect | None] = {}
        if owner_proposals is None:
            owner_proposals = {}
        for operation in sorted(proposal.pending, key=lambda o: o.seq):
            uses = self._operation_mapping_uses(operation, operation.fields)
            if mapping_id is not None:
                uses = [u for u in uses if u.mapping_id == mapping_id]
            if not uses:
                continue
            removed = self._removed_values(operation, operation.fields)
            marked = [replace(u, fixed_by_seq=self._fixed_by(proposal, u, removed)) for u in uses]
            if not with_fixes:
                found[operation.id] = marked
                continue
            candidates = replacements_for(
                self._repo, proposal, operation, gone, successors.get(str(operation.target_id))
            )
            suggested: list[MappingUse] = []
            for use in marked:
                if use.fixed_by_seq is not None:
                    suggested.append(use)
                    continue
                elsewhere = self._fixed_elsewhere(
                    proposal.taxonomy_id, use, removed, owner_proposals
                )
                if elsewhere is not None:
                    suggested.append(replace(use, fixed_elsewhere=elsewhere))
                    continue
                fixes = self._suggested_fixes(
                    proposal, use, gone, removed, successors, candidates, effects
                )
                if use.owner_taxonomy_id == proposal.taxonomy_id and fixes:
                    target = use.rule_id or f"settings:{use.mapping_id}"
                    if target not in seqs:
                        after = max(
                            (ref_seqs.get(r, -1) for f in fixes for r in f.successor_refs),
                            default=-1,
                        )
                        seqs[target] = _free_seq(taken, after, operation.seq)
                        taken.add(seqs[target])
                    fixes = [replace(f, seq=seqs[target]) for f in fixes]
                fixes = [replace(f, before_seq=operation.seq) for f in fixes]
                suggested.append(replace(use, suggested_fixes=tuple(fixes)))
            found[operation.id] = suggested
        return found

    def _fixed_elsewhere(
        self,
        taxonomy_id: str,
        use: MappingUse,
        removed: Collection[str] | None,
        owner_proposals: dict[str, list[ChangeProposal]],
    ) -> FixElsewhere | None:
        """
        For a rule of another taxonomy: the open proposal there (newest first)
        with an undecided operation that stops the rule naming the entity, the
        one that must land first (#1866). Computed, never stored. owner_proposals
        caches the open proposals read per owning taxonomy within one read.
        """
        if use.owner_taxonomy_id == taxonomy_id:
            return None
        if use.owner_taxonomy_id not in owner_proposals:
            owner_proposals[use.owner_taxonomy_id] = self._proposals.list_proposals(
                ProposalFilter(taxonomy_id=use.owner_taxonomy_id, status=ProposalStatus.OPEN),
                limit=MAX_AT_RISK_PROPOSALS,
            )
        for other in owner_proposals[use.owner_taxonomy_id]:
            for operation in sorted(other.pending, key=lambda o: o.seq):
                if _stops_naming(operation, use, removed):
                    return FixElsewhere(
                        proposal_id=other.id,
                        proposal_title=other.title,
                        proposal_status=other.status.value,
                        seq=operation.seq,
                        operation_status=operation.status.value,
                    )
        return None

    def propose_rule_fixes(
        self,
        taxonomy_id: str,
        operations: Sequence[OperationDraft],
        blocked_proposal_id: str | None = None,
        blocked_change: str | None = None,
        into_proposal_id: str | None = None,
        new_proposal: bool = False,
    ) -> tuple[ChangeProposal, bool]:
        """
        Propose fixes to mapping rules on the taxonomy that owns them, for a
        change on another taxonomy they block (#1866). Where they go: the open
        proposal into_proposal_id names (on that taxonomy), or a new proposal
        when new_proposal is set; otherwise the taxonomy's one open proposal, or
        a new proposal when it has none. With several open and neither given,
        the caller is asked to choose (rule_fix_choose_proposal). Fixes added
        to an open proposal take its next free seqs. A new proposal's rationale
        names the blocked proposal (or, for a change not yet proposed,
        blocked_change). Nothing links the two: a blocked change reads the
        proposal that fixes its rule from the open proposals on the owning
        taxonomy (see `mapping_uses`). The seqs the drafts carry are ignored.

        Returns:
            The proposal the fixes went to, and whether it was created

        Raises:
            ProposalValidationError: When an operation is not an update or
                delete of a mapping or mapping rule, or fails validation;
                into_proposal_id names a proposal that is not open on the
                taxonomy; or several are open and neither into_proposal_id nor
                new_proposal says which (rule_fix_choose_proposal)
            ChangeProposalNotFoundError: If blocked_proposal_id or
                into_proposal_id names no proposal
        """
        if not operations:
            raise ProposalValidationError(
                [OperationError(None, RULE_FIX_INVALID, "Give at least one rule fix")]
            )
        problems = [
            OperationError(
                i,
                RULE_FIX_INVALID,
                "Only an update or delete of a mapping or mapping rule fixes a rule",
            )
            for i, o in enumerate(operations)
            if OperationKind(o.kind) not in (K.MAPPING, K.MAPPING_RULE)
            or OperationType(o.op) not in (OperationType.UPDATE, OperationType.DELETE)
        ]
        blocked = self._get(blocked_proposal_id) if blocked_proposal_id else None
        if blocked is not None and blocked.taxonomy_id == taxonomy_id:
            problems.append(
                OperationError(
                    None,
                    RULE_FIX_INVALID,
                    "The blocked proposal is on this taxonomy: add the fixes to it instead",
                )
            )
        target: ChangeProposal | None = None
        if into_proposal_id is not None and new_proposal:
            problems.append(
                OperationError(
                    None, RULE_FIX_INVALID, "Give into_proposal_id or new_proposal, not both"
                )
            )
        elif into_proposal_id is not None:
            target = self._get(into_proposal_id)
            if target.taxonomy_id != taxonomy_id or target.status is not ProposalStatus.OPEN:
                problems.append(
                    OperationError(
                        None,
                        RULE_FIX_INVALID,
                        f"Proposal {into_proposal_id} is not open on taxonomy {taxonomy_id}",
                    )
                )
        if problems:
            raise ProposalValidationError(problems)
        if target is None and not new_proposal:
            open_ones = self._proposals.list_proposals(
                ProposalFilter(taxonomy_id=taxonomy_id, status=ProposalStatus.OPEN), limit=2
            )
            if len(open_ones) > 1:
                raise ProposalValidationError(
                    [
                        OperationError(
                            None,
                            RULE_FIX_CHOOSE_PROPOSAL,
                            f"Several proposals are open on taxonomy {taxonomy_id}: say which"
                            " one the fixes join (into_proposal_id), or start a new one"
                            " (new_proposal)",
                        )
                    ]
                )
            target = open_ones[0] if open_ones else None
        if target is not None:
            start = max((o.seq for o in target.operations), default=-1) + 1
            drafts = [replace(o, seq=start + i) for i, o in enumerate(operations)]
            _logger.info(
                "Adding %d mapping-rule fix(es) to open proposal %s on taxonomy %s",
                len(drafts),
                target.id,
                taxonomy_id,
            )
            return self.amend(target.id, add=drafts), False
        if blocked is not None:
            what = f"proposal '{blocked.title}' ({blocked.id})"
            title = f"Fix mapping rules for '{blocked.title}'"
        else:
            what = blocked_change or "a change on another taxonomy"
            title = "Fix mapping rules that block a change on another taxonomy"
        rationale = (
            f"Fixes the mapping rules that block {what}: it can't apply while a rule of this"
            " taxonomy names what it removes. Apply this first."
        )
        drafts = [replace(o, seq=i) for i, o in enumerate(operations)]
        created = self.propose(
            taxonomy_id, title, drafts, source=ProposalSource.USER, rationale=rationale
        )
        _logger.info(
            "Proposed %d mapping-rule fix(es) on taxonomy %s as proposal %s, for %s",
            len(drafts),
            taxonomy_id,
            created.id,
            what,
        )
        return created, True

    def mapping_rules_at_risk(self, mapping_id: str) -> list[RuleAtRisk]:
        """
        The rules of a mapping (and its settings) that an open proposal's
        pending or failed operation would orphan (#1868): a delete of what a
        rule names (a class's attributes go with it), or an attribute update
        that stops allowing a value a rule's guard tests. Read before the
        proposal is applied, so the mapping's owner can fix the rule first.
        By proposal (newest first), then operation seq.

        Only the open proposals with an undecided operation on an entity the
        mapping names, or on the class or relationship type that owns an
        attribute it names, are read (mapping_uses on each). A use nothing in
        its proposal fixes yet carries the suggested fixes, with the seq each
        takes in that proposal when the rule is on the proposal's taxonomy.

        Raises:
            MappingNotFoundError: if there is no such mapping
        """
        if self._mappings is None:
            return []
        mapping = self._mappings.get_mapping(mapping_id)
        if mapping is None:
            raise MappingNotFoundError(f"Mapping {mapping_id} not found")
        refs = [*mapping.references]
        for rule in self._mappings.list_rules(mapping_id):
            refs.extend(rule.references)
        targets = {r.entity_id for r in refs if not _is_ref(r.entity_id)}
        for ref in refs:
            if ref.kind is EntityKind.ATTRIBUTE:
                attribute = self._repo.get_attribute_definition(ref.entity_id)
                owner = attribute and (attribute.class_id or attribute.property_definition_id)
                if owner:
                    targets.add(owner)
        if not targets:
            return []
        proposals = self._proposals.list_proposals(
            ProposalFilter(status=ProposalStatus.OPEN, target_ids=frozenset(targets)),
            limit=MAX_AT_RISK_PROPOSALS,
        )
        found: list[RuleAtRisk] = []
        # One read of each owning taxonomy's open proposals for the whole list
        owner_proposals: dict[str, list[ChangeProposal]] = {}
        for proposal in proposals:
            by_id = {o.id: o for o in proposal.operations}
            uses = self.mapping_uses(
                proposal, mapping_id=mapping_id, owner_proposals=owner_proposals
            )
            summary = replace(proposal, operations=[])
            for operation in sorted(proposal.pending, key=lambda o: o.seq):
                for use in uses.get(operation.id, []):
                    found.append(RuleAtRisk(summary, by_id[operation.id], use))
        return found

    def _suggested_fixes(
        self,
        proposal: ChangeProposal,
        use: MappingUse,
        gone: Collection[str],
        removed: Collection[str] | None,
        successors: Mapping[str, str],
        candidates: Sequence[Replacement] = (),
        effects: dict[str, RuleEffect | None] | None = None,
    ) -> list[SuggestedFix]:
        """
        The fixes for one use (see `domain.mapping.fixes.suggest_fixes`), each
        rule update with its effect (effects caches them within one read, by
        rule kind, source taxonomy and params).
        """
        assert self._mappings is not None
        if use.rule_id is not None:
            rule = self._mappings.get_rule(use.rule_id)
            current = rule.params if rule is not None else None
        else:
            mapping = self._mappings.get_mapping(use.mapping_id)
            current = mapping.settings if mapping is not None else None
        if use.owner_taxonomy_id != proposal.taxonomy_id:
            # A "$ref" names a create of this proposal, which the owner's proposal can't see
            successors = {k: v for k, v in successors.items() if not _is_ref(v)}
            candidates = [
                c for c in candidates if not any(_is_ref(v) for v in c.substitutions.values())
            ]
        fixes = suggest_fixes(use, current, gone, removed or None, successors, candidates)
        rule_kind = use.rule_kind
        if rule_kind is None:
            return fixes
        cache = effects if effects is not None else {}

        def effect(params: Mapping[str, Any]) -> RuleEffect | None:
            key = json.dumps([rule_kind.value, use.owner_taxonomy_id, params], sort_keys=True)
            if key not in cache:
                cache[key] = rule_effect(self._repo, rule_kind, params, use.owner_taxonomy_id)
            return cache[key]

        return [
            replace(f, effect=effect(f.fields["params"])) if f.op == "update" else f for f in fixes
        ]

    def _removed_entities(self, operation: ProposedOperation) -> list[str]:
        """What a delete removes that a rule can name: its target and a class's attributes."""
        if operation.op is OperationType.DELETE and operation.kind in _MAPPED_KINDS:
            return [str(operation.target_id), *self._parts_of(operation)]
        return []

    def _fixes_first(
        self, proposal: ChangeProposal, chosen: list[ProposedOperation]
    ) -> list[ProposedOperation]:
        """
        The chosen operations in the order they apply: seq order, except for a
        mapping-rule fix that comes after the change it unblocks (#1753, #1865).
        A fix takes a seq ahead of its change when one is free; when none is, it
        takes a later one, and here it runs just ahead of that change instead,
        so no seq moves (clients such as DR join decisions to their plans by
        seq) and nothing else changes place. A fix that names something the
        proposal creates after the change can't run ahead of it: then the
        change runs just after that fix.
        """
        if self._mappings is None or not any(
            o.kind in (K.MAPPING, K.MAPPING_RULE) and o.op is not OperationType.CREATE
            for o in chosen
        ):
            return chosen
        made_at = {f"{_REF_PREFIX}{o.ref}": o.seq for o in chosen if o.ref is not None}
        # op id -> (seq it runs at, -1 just ahead of / 1 just after that seq)
        placed: dict[str, tuple[int, int]] = {}
        for change in sorted(chosen, key=lambda o: o.seq):
            uses = [
                u
                for u in self._operation_mapping_uses(change, change.fields)
                if u.owner_taxonomy_id == proposal.taxonomy_id
            ]
            if not uses:
                continue
            removed = self._removed_values(change, change.fields)
            for fix in chosen:
                if fix.seq <= change.seq or fix.id in placed:
                    continue
                if not any(_stops_naming(fix, use, removed) for use in uses):
                    continue
                if max((made_at.get(r, -1) for r in _refs_named(fix)), default=-1) > change.seq:
                    after = max(placed.get(change.id, (change.seq, 0))[0], fix.seq)
                    placed[change.id] = (after, 1)
                else:
                    placed[fix.id] = (change.seq, -1)
        if not placed:
            return chosen
        _logger.info(
            "Proposal %s applies %d operation(s) out of seq order so mapping-rule fixes "
            "run ahead of the changes they unblock",
            proposal.id,
            len(placed),
        )
        return sorted(chosen, key=lambda o: (*placed.get(o.id, (o.seq, 0)), o.seq))

    def _fixed_by(
        self, proposal: ChangeProposal, use: MappingUse, removed: Collection[str] | None
    ) -> int | None:
        """The seq of the first pending operation that stops the rule naming the entity."""
        if use.owner_taxonomy_id != proposal.taxonomy_id:
            return None
        for operation in proposal.pending:
            if _stops_naming(operation, use, removed):
                return operation.seq
        return None

    def _operation_mapping_uses(
        self, operation: ProposedOperation, fields: Mapping[str, Any]
    ) -> list[MappingUse]:
        """The mapping rules an operation as given would orphan (see `mapping_uses`)."""
        if self._mappings is None or not isinstance(operation.target_id, str):
            return []
        if _is_ref(operation.target_id):
            return []
        removed = self._removed_values(operation, fields)
        if operation.op is OperationType.DELETE and operation.kind in _MAPPED_KINDS:
            entity_ids = [operation.target_id, *self._parts_of(operation)]
            removed = None
        elif removed:
            entity_ids = [operation.target_id]
        else:
            return []
        uses: list[MappingUse] = []
        for entity_id in entity_ids:
            uses.extend(self._mappings.uses_of(entity_id, removed))
        return uses

    def _parts_of(self, operation: ProposedOperation) -> list[str]:
        """The attributes that go with a class or relationship type when it is deleted."""
        target = str(operation.target_id)
        if operation.kind is K.CLASS:
            attributes = self._repo.list_attribute_definitions(class_id=target, limit=None)
        elif operation.kind is K.PROPERTY:
            attributes = self._repo.list_attribute_definitions(
                property_definition_id=target, limit=None
            )
        else:
            return []
        return [a.id for a in attributes]

    def _removed_values(
        self, operation: ProposedOperation, fields: Mapping[str, Any]
    ) -> set[str] | None:
        """
        The allowed values an attribute update takes away (an empty set when it
        takes none); None for any other operation.
        """
        if operation.kind is not K.ATTRIBUTE or operation.op is not OperationType.UPDATE:
            return None
        if "allowed_values" not in fields:
            return set()
        current = self._repo.get_attribute_definition(str(operation.target_id))
        proposed = fields["allowed_values"]
        if current is None or not isinstance(proposed, list) or not proposed:
            return set()  # an attribute with no allowed values allows any
        return set(current.allowed_values or []) - set(proposed)

    def _check_mapping_uses(
        self, operation: ProposedOperation, fields: Mapping[str, Any], taxonomy_id: str
    ) -> None:
        """
        Fail a delete, or an allowed-value removal, that a mapping rule still
        names, with the order to fix the rules in (#1753). Checked as the
        operation applies, so a rule fix applied earlier in the same call lets
        it through.
        """
        uses = self._operation_mapping_uses(operation, fields)
        if not uses:
            return
        removed_values = self._removed_values(operation, fields)
        owner_proposals: dict[str, list[ChangeProposal]] = {}
        uses = [
            replace(
                u,
                fixed_elsewhere=self._fixed_elsewhere(
                    taxonomy_id, u, removed_values, owner_proposals
                ),
            )
            for u in uses
        ]
        entity = self._load(operation.kind, operation.target_id)
        name = getattr(entity, "identifier", None) or getattr(entity, "title", None)
        label = f"{operation.kind.value} {name or operation.target_id}"
        if operation.op is OperationType.UPDATE:
            removed = ", ".join(sorted(self._removed_values(operation, fields) or ()))
            label = f"the allowed value(s) {removed} of {label}"
        _logger.info(
            "Mapping rules block %s %s of %s: %s",
            operation.op.value,
            label,
            operation.target_id,
            ", ".join(sorted({u.rule_id or u.mapping_id for u in uses})),
        )
        raise _ApplyFailed(MAPPING_IN_USE, mapping_refusal(uses, taxonomy_id, label))

    def domain_range_mismatches(self, proposal: ChangeProposal) -> dict[str, str]:
        """
        The pending and failed relationship creates whose ends don't fit their
        type's domain and range (#1574): operation id -> why ("target is
        Place, not Room"). Applying one fails (domain_range_mismatch:
        OntologyService.create_relationship refuses it), and the approval
        policy never auto-applies one.

        Fitting is inheritance-aware and open where untyped (see
        `domain.ontology.relationship_fit`). An end the proposal creates is
        judged by its create's classes, or by the entity it made once applied.
        What the proposal may still change isn't flagged (see `_fit_review`),
        nor what isn't known before applying: a type or class the proposal
        creates, an end that is gone.
        """
        return self._fit_review(proposal)[0]

    def _fit_review(self, proposal: ChangeProposal) -> tuple[dict[str, str], set[str]]:
        """
        (mismatches, deferred) of the proposal's pending and failed
        relationship creates. Deferred are those whose verdict another
        awaiting operation of the proposal may change: an update of its type's
        domain or range, of an end individual's classes, or of the parent of a
        class in an end's class chain or of the type's domain or range class.
        Neither is auto-applied: a deferred create waits for its change, which
        applies before it only when both are applied in seq order.
        """
        retyped: set[Any] = set()
        reclassed: set[Any] = set()
        reparented: set[Any] = set()
        for o in proposal.pending:
            if o.kind is K.PROPERTY and o.op is OperationType.UPDATE:
                if {"domain_class_id", "range_class_id"} & o.fields.keys():
                    retyped.add(o.target_id)
            elif o.kind is K.INDIVIDUAL and o.op is OperationType.UPDATE:
                if "class_ids" in o.fields:
                    reclassed.add(o.target_id)
            elif o.kind is K.CLASS and o.op in (OperationType.UPDATE, OperationType.MOVE):
                if "parent_class_id" in o.fields:
                    reparented.add(o.target_id)
        fit = RelationshipFit(self._repo)
        types: dict[str, PropertyDefinition | None] = {}
        creates = {o.ref: o for o in proposal.operations if o.ref}
        mismatches: dict[str, str] = {}
        deferred: set[str] = set()
        for operation in proposal.operations:
            fields = operation.fields
            property_id = fields.get("property_definition_id")
            if (
                operation.kind is not K.RELATIONSHIP
                or operation.op is not OperationType.CREATE
                or operation.status not in (OperationStatus.PENDING, OperationStatus.FAILED)
                or not isinstance(property_id, str)
                or _is_ref(property_id)
            ):
                continue
            if property_id not in types:
                types[property_id] = self._repo.get_property_definition(property_id)
            prop = types[property_id]
            if prop is None:
                continue
            source_classes, target_classes = (
                self._planned_classes(fields.get(n), creates, fit) for n in _ENDS
            )
            if source_classes is None or target_classes is None:
                continue
            chain = {
                a
                for classes in (source_classes, target_classes)
                for c in classes
                for a in fit.ancestors_of(c)
            }
            if (
                property_id in retyped
                or reclassed & {fields.get(n) for n in _ENDS}
                or reparented & (chain | {prop.domain_class_id, prop.range_class_id})
            ):
                deferred.add(operation.id)
                continue
            misfit = fit.misfit(prop, source_classes, target_classes)
            if misfit is not None:
                mismatches[operation.id] = misfit
        return mismatches, deferred

    def _planned_classes(
        self, end: Any, creates: Mapping[str, ProposedOperation], fit: RelationshipFit
    ) -> tuple[str, ...] | None:
        """
        A relationship end's classes as they will be: an existing individual's
        or class's, or those of an individual the proposal creates (once
        applied, of the entity it made). None when that isn't known yet.
        """
        if not isinstance(end, str) or not end:
            return None
        if not _is_ref(end):
            return fit.end_class_ids(end)
        create = creates.get(end[1:])
        if create is None:
            return None
        if (
            create.status is OperationStatus.APPLIED or _closed_as_duplicate(create)
        ) and create.result_entity_id:
            # A copy closed as a duplicate resolves to the individual it landed as.
            return fit.end_class_ids(create.result_entity_id)
        class_ids = create.fields.get("class_ids") if create.kind is K.INDIVIDUAL else None
        if not isinstance(class_ids, list) or not class_ids:
            return None
        if any(not isinstance(c, str) or _is_ref(c) for c in class_ids):
            return None  # a class the proposal creates: its parents aren't known yet
        return tuple(class_ids)

    def type_usage(self, proposal: ChangeProposal) -> dict[str, DeleteBlockers]:
        """
        For each pending or failed property update that keeps its type's pair
        (a rename or reverse, which needs no resolution) while relationships use
        the type: those relationships and the types they all fit, as
        `in_use_blockers` lists them. A reviewer's edit that retargets such an
        update instead needs a resolution of them.
        """
        return self.in_use(proposal)[1]

    def in_use(
        self, proposal: ChangeProposal, with_usage: bool = True
    ) -> tuple[dict[str, DeleteBlockers], dict[str, DeleteBlockers]]:
        """
        `in_use_blockers` and (unless with_usage is False) `type_usage` in one
        pass: each update's target is loaded once, and one inspector (with its
        caches of types and classes) serves every operation.
        """
        deletes, retargets, keeps = [], [], []
        for o in proposal.pending:
            if o.kind is not K.PROPERTY:
                continue
            if o.op is OperationType.DELETE and o.target_id:
                deletes.append(o)
            elif o.op is OperationType.UPDATE:
                if self._retargets(o):
                    retargets.append(o)
                elif with_usage and o.target_id:
                    keeps.append(o)
        inspector = InUseInspector(self._repo)
        return (
            self._blockers_of(proposal, deletes + retargets, inspector),
            self._blockers_of(proposal, keeps, inspector),
        )

    @staticmethod
    def _covered(proposal: ChangeProposal) -> dict[str, int]:
        """
        Relationship id -> seq of the awaiting relationship delete of the
        proposal that removes it. Blockers leave these relationships out, so
        applying a type operation they use waits until those deletes are
        applied or rejected (`_check_uncovered`): both see the same set.
        """
        return {
            str(o.target_id): o.seq
            for o in proposal.pending
            if o.kind is K.RELATIONSHIP and o.op is OperationType.DELETE and o.target_id
        }

    def _blockers_of(
        self,
        proposal: ChangeProposal,
        operations: list[ProposedOperation],
        inspector: InUseInspector,
    ) -> dict[str, DeleteBlockers]:
        """The relationships using each operation's type, and the types they all fit."""
        if not operations:
            return {}
        deleted = {
            o.id: str(o.target_id)
            for o in proposal.pending
            if o.kind is K.PROPERTY and o.op is OperationType.DELETE and o.target_id
        }
        covered = self._covered(proposal)
        found: dict[str, DeleteBlockers] = {}
        for operation in operations:
            target_id = str(operation.target_id)
            others = set(deleted.values()) - {target_id}
            blockers = inspector.blockers(target_id, excluded=others, covered=covered)
            if blockers is None:
                continue
            named = self._replacement_property_id(proposal, operation)
            if named is not None:
                # The proposer's named replacement goes first, when it fits.
                blockers = replace(
                    blockers,
                    replacements=tuple(
                        sorted(blockers.replacements, key=lambda r: r.property_id != named)
                    ),
                )
            found[operation.id] = blockers
        return found

    def _retargets(self, operation: ProposedOperation) -> bool:
        """Whether a property update, as proposed, gives its type another pair of classes."""
        target = self._load(K.PROPERTY, operation.target_id)
        if target is None:
            return False
        current = (target.domain_class_id, target.range_class_id)
        proposed = (
            operation.fields.get("domain_class_id", current[0]),
            operation.fields.get("range_class_id", current[1]),
        )
        return compare_pair(current, proposed) is PairMatch.DIFFERENT

    def replacement_checks(self, proposal: ChangeProposal) -> dict[str, ReplacementCheck]:
        """
        For each property delete that names its replacement: the replacement and
        how its domain and range compare with the deleted type's (as proposed,
        from its base): the same pair, reversed, or a different pair; missing
        once the replacement is gone, or its create rejected.

        The replacement is judged as it will be once the proposal applies: an
        awaiting update of it in the same proposal overlays its domain, range,
        identifier and title; a "$ref" replacement is read from its create's
        fields until that is applied; one the proposal deletes is read from that
        delete's base. The comparison is exact, as DR's pairOf: an untyped
        deleted type (no domain or range) against a typed replacement, or a
        superclass or subclass of either end, is a different pair.

        A replacement the proposal also deletes (an awaiting or applied delete)
        is followed through each delete's own replacement to the end of the
        chain, or round a cycle (see ReplacementCheck.chain).
        """
        creates = {o.ref: o for o in proposal.operations if o.ref}
        deletes = {
            o.target_id: o
            for o in proposal.operations
            if o.kind is K.PROPERTY
            and o.op is OperationType.DELETE
            and o.target_id
            and o.status is not OperationStatus.REJECTED
        }
        checks: dict[str, ReplacementCheck] = {}
        for operation in proposal.operations:
            replacement_id = operation.proposed_replacement_id
            if not replacement_id or operation.kind is not K.PROPERTY:
                continue
            deleted = (operation.base.get("domain_class_id"), operation.base.get("range_class_id"))
            deleted_domain = self._class_end(deleted[0], creates)
            deleted_range = self._class_end(deleted[1], creates)
            values = self._replacement_values(proposal, replacement_id, creates, deletes)
            chain, cycle = self._replacement_chain(proposal, operation, creates, deletes)
            if values is None:
                checks[operation.id] = ReplacementCheck(
                    replacement_id,
                    None,
                    None,
                    None,
                    PairMatch.MISSING,
                    deleted_domain=deleted_domain,
                    deleted_range=deleted_range,
                )
                continue
            pair = (values.get("domain_class_id"), values.get("range_class_id"))
            checks[operation.id] = ReplacementCheck(
                replacement_id,
                values.get("id"),
                values.get("identifier"),
                values.get("title"),
                compare_pair(deleted, pair),
                deleted_domain=deleted_domain,
                deleted_range=deleted_range,
                domain=self._class_end(pair[0], creates),
                range=self._class_end(pair[1], creates),
                chain=chain,
                cycle=cycle,
            )
        return checks

    @staticmethod
    def _replacement_property_id(
        proposal: ChangeProposal, operation: ProposedOperation
    ) -> str | None:
        """The id of the type a delete names as its replacement ("$ref": once applied)."""
        replacement_id = operation.proposed_replacement_id
        if replacement_id and _is_ref(replacement_id):
            create = next((o for o in proposal.operations if o.ref == replacement_id[1:]), None)
            applied = create is not None and create.status is OperationStatus.APPLIED
            return create.result_entity_id if applied else None  # type: ignore[union-attr]
        return replacement_id

    def _replacement_values(
        self,
        proposal: ChangeProposal,
        replacement_id: str,
        creates: dict[str, ProposedOperation],
        deletes: dict[Any, ProposedOperation],
    ) -> dict[str, Any] | None:
        """
        A replacement's id, identifier, title, domain and range once the
        proposal applies; None when it is gone (or its create rejected).
        """
        if _is_ref(replacement_id):
            create = creates.get(replacement_id[1:])
            if create is None or create.status is OperationStatus.REJECTED:
                return None
            if create.status is not OperationStatus.APPLIED:
                return {**create.fields, "id": None}
            replacement_id = str(create.result_entity_id)
        found = self._load(K.PROPERTY, replacement_id)
        if found is not None:
            values = {
                "id": found.id,
                "identifier": found.identifier,
                "title": found.title,
                "domain_class_id": found.domain_class_id,
                "range_class_id": found.range_class_id,
            }
        elif replacement_id in deletes:
            # Deleted by this proposal already: as it was when proposed.
            values = {**deletes[replacement_id].base, "id": None}
        else:
            return None
        for update in proposal.pending:
            if update.op is OperationType.UPDATE and update.target_id == replacement_id:
                values.update(
                    {
                        name: update.fields[name]
                        for name in ("identifier", "title", "domain_class_id", "range_class_id")
                        if name in update.fields
                    }
                )
        return values

    def _replacement_chain(
        self,
        proposal: ChangeProposal,
        operation: ProposedOperation,
        creates: dict[str, ProposedOperation],
        deletes: dict[Any, ProposedOperation],
    ) -> tuple[tuple[ChainLink, ...], bool]:
        """
        When the proposal also deletes the delete's replacement: each
        replacement in turn, following each delete's own replacement, to one
        it doesn't delete (or none), and whether the chain comes back round to a
        type already in it. Empty when the replacement stays.
        """
        current = operation.proposed_replacement_id
        if current not in deletes:
            return (), False
        seen = {operation.target_id}
        links: list[ChainLink] = []
        while current is not None:
            deleter = deletes.get(current)
            values = self._replacement_values(proposal, current, creates, {})
            if deleter is not None:
                identifier = deleter.base.get("identifier")
            else:
                identifier = values.get("identifier") if values else None
            links.append(
                ChainLink(current, identifier, deleter.seq if deleter is not None else None)
            )
            if deleter is None:
                return tuple(links), False
            seen.add(current)
            current = deleter.proposed_replacement_id
            if current in seen:
                return tuple(links), True
        return tuple(links), False

    def _class_end(self, class_id: Any, creates: dict[str, ProposedOperation]) -> ClassEnd:
        """A domain or range class with its title ("$ref": its create's title)."""
        if not isinstance(class_id, str):
            return ClassEnd(None, None)
        if _is_ref(class_id):
            create = creates.get(class_id[1:])
            title = create.fields.get("title") if create is not None else None
            return ClassEnd(class_id, title if isinstance(title, str) else class_id)
        cls = self._repo.get_class(class_id)
        return ClassEnd(class_id, cls.title if cls is not None else class_id)

    def _get(self, proposal_id: str) -> ChangeProposal:
        proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise ChangeProposalNotFoundError(proposal_id)
        return proposal

    @staticmethod
    def _chosen(
        proposal: ChangeProposal, operation_ids: Iterable[str], action: str
    ) -> list[ProposedOperation]:
        by_id = {o.id: o for o in proposal.operations}
        ids = list(dict.fromkeys(operation_ids))
        unknown = [i for i in ids if i not in by_id]
        if unknown:
            raise ValueError(f"Change proposal {proposal.id} has no operations {unknown}")
        chosen = sorted((by_id[i] for i in ids), key=lambda o: o.seq)
        decided = [o.seq for o in chosen if o.decided]
        if decided:
            raise ChangeProposalStateError(
                f"Can't {action} operations of change proposal {proposal.id} that are "
                f"already applied, rejected or withdrawn (seq {decided})"
            )
        return chosen

    def _load(self, kind: OperationKind, entity_id: str | None) -> Any:
        getter: Callable[[str], Any] = {
            K.TAXONOMY: self._repo.get_taxonomy,
            K.SCHEME: self._repo.get_concept_scheme,
            K.CLASS: self._repo.get_class,
            K.PROPERTY: self._repo.get_property_definition,
            K.ATTRIBUTE: self._repo.get_attribute_definition,
            K.INDIVIDUAL: self._repo.get_individual,
            K.RELATIONSHIP: self._repo.get_relationship,
            K.PREDICATE: self._repo.get_predicate,
            K.MAPPING: self._mappings.get_mapping if self._mappings else _nothing,
            K.MAPPING_RULE: self._mappings.get_rule if self._mappings else _nothing,
            K.LITMUS_TEST: self._litmus.get_test if self._litmus else _nothing,
            K.LITMUS_ATTACHMENT: self._litmus.get_attachment if self._litmus else _nothing,
            K.LITMUS_EXAMPLE: self._litmus.get_example if self._litmus else _nothing,
        }[kind]
        if not isinstance(entity_id, str):
            return None
        return getter(entity_id)

    # ----------------------------------------------------------------- dispatch

    def _dispatch(
        self,
        operation: ProposedOperation,
        fields: dict[str, Any],
        proposal: ChangeProposal,
        op: OperationType,
    ) -> str:
        """
        Make the change through OntologyService; returns the entity id made or changed.

        `op` is what to do: the operation's own op, or an update when a
        reviewer's edit turned a delete into one. `proposal` is the one being
        applied, as `apply` loaded it: its id is the run, and its taxonomy and
        dataset are read from it, never from the repository again (a read per
        operation loads every operation each time).
        """
        kind, target = operation.kind, operation.target_id
        svc = self._ontology
        values = {
            name: value if name == DATA_FIELD else decode_field(name, value)
            for name, value in fields.items()
        }

        if kind in (K.MAPPING, K.MAPPING_RULE):
            return self._dispatch_mapping(kind, op, target, values, proposal)
        if kind in _LITMUS_KINDS:
            return self._dispatch_litmus(kind, op, target, values, proposal)

        if op is OperationType.MERGE:
            assert target is not None  # a merge names its survivor
            svc.merge_individuals(target, list(values["merged_ids"]))
            return target

        if op is OperationType.DELETE:
            delete = {
                K.TAXONOMY: svc.delete_taxonomy,
                K.SCHEME: svc.delete_scheme,
                K.CLASS: svc.delete_class,
                K.PROPERTY: svc.delete_property_definition,
                K.ATTRIBUTE: svc.delete_attribute_definition,
                K.INDIVIDUAL: svc.delete_individual,
                K.RELATIONSHIP: svc.delete_relationship,
                K.PREDICATE: svc.delete_predicate,
            }[kind]
            assert target is not None  # a delete names its target
            delete(target)
            return target

        if (kind in (K.PROPERTY, K.PREDICATE) and op is OperationType.CREATE) or (
            kind is K.PROPERTY and op is OperationType.UPDATE
        ):
            # A predicate goes in the proposal's taxonomy's catalog; a relationship
            # type with neither a domain nor a range finds its predicate there.
            values["taxonomy_id"] = proposal.taxonomy_id

        if op is OperationType.CREATE:
            return self._create(kind, values, proposal.id, proposal.dataset_id)

        assert target is not None  # every other operation names its target
        if op is OperationType.MOVE:
            if kind is K.SCHEME:
                return svc.update_concept_scheme(target, taxonomy_id=values["taxonomy_id"]).id
            if kind is K.RELATIONSHIP:
                return self._move_relationship(target, values)
            return self._move_class(target, values)

        return self._update(kind, target, values)

    def _dispatch_mapping(
        self,
        kind: OperationKind,
        op: OperationType,
        target: str | None,
        values: dict[str, Any],
        proposal: ChangeProposal,
    ) -> str:
        """Make a mapping or mapping rule change through MappingService."""
        mappings = self._mappings
        if mappings is None:
            raise ValueError("This server has no mappings to change")
        try:
            if kind is K.MAPPING:
                if op is OperationType.CREATE:
                    return mappings.create_mapping(
                        source_taxonomy_id=proposal.taxonomy_id, **values
                    ).id
                if op is OperationType.DELETE:
                    mappings.delete_mapping(target)  # type: ignore[arg-type]
                    return target  # type: ignore[return-value]
                return mappings.update_mapping(target, **values).id  # type: ignore[arg-type]
            if op is OperationType.CREATE:
                return mappings.create_rule(**values).id
            if op is OperationType.DELETE:
                mappings.delete_rule(target)  # type: ignore[arg-type]
                return target  # type: ignore[return-value]
            if op is OperationType.MOVE:
                return mappings.move_rule(target, values["position"]).id  # type: ignore[arg-type]
            return mappings.update_rule(target, **values).id  # type: ignore[arg-type]
        except MappingError as exc:
            raise ValueError(str(exc)) from exc

    def _dispatch_litmus(
        self,
        kind: OperationKind,
        op: OperationType,
        target: str | None,
        values: dict[str, Any],
        proposal: ChangeProposal,
    ) -> str:
        """Make a litmus test, attachment or example change through LitmusService."""
        litmus = self._litmus
        if litmus is None:
            raise ValueError("This server has no litmus tests to change")
        try:
            if kind is K.LITMUS_TEST:
                if op is OperationType.CREATE:
                    return litmus.create_test(taxonomy_id=proposal.taxonomy_id, **values).id
                if op is OperationType.DELETE:
                    litmus.delete_test(target)  # type: ignore[arg-type]
                    return target  # type: ignore[return-value]
                return litmus.update_test(target, **values).id  # type: ignore[arg-type]
            if kind is K.LITMUS_ATTACHMENT:
                if op is OperationType.CREATE:
                    return litmus.create_attachment(**values).id
                if op is OperationType.DELETE:
                    litmus.delete_attachment(target)  # type: ignore[arg-type]
                    return target  # type: ignore[return-value]
                return litmus.update_attachment(target, **values).id  # type: ignore[arg-type]
            if op is OperationType.CREATE:
                return litmus.create_example(**values).id
            if op is OperationType.DELETE:
                litmus.delete_example(target)  # type: ignore[arg-type]
                return target  # type: ignore[return-value]
            return litmus.update_example(target, **values).id  # type: ignore[arg-type]
        except LitmusError as exc:
            raise ValueError(str(exc)) from exc

    def _create(
        self, kind: OperationKind, v: dict[str, Any], run_id: str, dataset_id: str | None = None
    ) -> str:
        svc = self._ontology
        if kind is K.TAXONOMY:
            return svc.create_taxonomy(**v).id
        if kind is K.SCHEME:
            return svc.create_scheme(**v).id
        if kind is K.CLASS:
            return svc.create_class(**v, source_run_id=run_id).id
        if kind is K.PROPERTY:
            return svc.create_property_definition(**v, source_run_id=run_id).id
        if kind is K.PREDICATE:
            return svc.create_predicate(**v).id
        if kind is K.ATTRIBUTE:
            v["datatype"] = getattr(v["datatype"], "value", v["datatype"])
            v.setdefault("class_id", None)  # an edge attribute names its type instead
            return svc.create_attribute_definition(**v, source_run_id=run_id).id
        if kind is K.INDIVIDUAL:
            if DATA_FIELD in v:
                v[DATA_FIELD] = self._data_for(v["class_ids"], v[DATA_FIELD], [])
            return svc.create_individual(**v, source_run_id=run_id, dataset_id=dataset_id).id
        return svc.create_relationship(**v, source_run_id=run_id).id

    def _update(self, kind: OperationKind, target: str, v: dict[str, Any]) -> str:
        svc = self._ontology
        cleared = {name: "" for name, value in v.items() if value is None}
        if kind is K.TAXONOMY:
            return svc.update_taxonomy(target, **{**v, **cleared}).id
        if kind is K.SCHEME:
            return svc.update_concept_scheme(target, **{**v, **cleared}).id
        if kind is K.CLASS:
            for name in ("distinguish_from", "evidence_signals"):
                if name in cleared:
                    cleared[name] = []  # type: ignore[assignment]
            return svc.update_class(target, **{**v, **cleared}).id
        if kind is K.ATTRIBUTE:
            if "allowed_values" in cleared:
                cleared["allowed_values"] = []  # type: ignore[assignment]
            if v.get("datatype") is not None:
                v["datatype"] = getattr(v["datatype"], "value", v["datatype"])
            return svc.update_attribute_definition(target, **{**v, **cleared}).id
        if kind is K.INDIVIDUAL:
            return self._update_individual(target, v)
        if kind is K.RELATIONSHIP:
            return svc.update_relationship(target, v["attributes"]).id
        if kind is K.PREDICATE:
            return svc.update_predicate(target, **{**v, **cleared}).id
        return self._update_property(target, v)

    def _update_property(self, target: str, v: dict[str, Any]) -> str:
        kwargs: dict[str, Any] = {}
        for name in ("identifier", "title", "external_references", "derived", "taxonomy_id"):
            if name in v:
                kwargs[name] = v[name]
        if "description" in v:
            kwargs["description"] = v["description"] if v["description"] is not None else ""
        for name in ("canonical_predicate", "is_relevant", "domain_class_id", "range_class_id"):
            if name in v:
                kwargs[name] = v[name]
                kwargs[f"update_{name}"] = True
        structure = {name: v[name] for name in _STRUCTURE_FIELDS if name in v}
        if structure:
            kwargs["structure"] = structure
        return self._ontology.update_property_definition(target, **kwargs).id

    def _update_individual(self, target: str, v: dict[str, Any]) -> str:
        svc = self._ontology
        text: dict[str, Any] = {
            name: v[name]
            for name in ("title", "external_references", "alternative_labels")
            if name in v
        }
        if "description" in v:
            text["description"] = v["description"] if v["description"] is not None else ""
        if DATA_FIELD in v:
            # Checked first, against the classes it will have, so a misfit changes nothing.
            individual = svc.get_individual(target)
            classes = list(v.get("class_ids") or individual.class_ids)
            text[DATA_FIELD] = self._data_for(classes, v[DATA_FIELD], individual.data_properties)
        if text:
            svc.update_individual(target, **text)
        if "class_ids" in v:
            wanted: list[str] = list(v["class_ids"])
            current = svc.get_individual(target).class_ids
            # Add before removing, so the individual always keeps a class.
            for class_id in wanted:
                if class_id not in current:
                    svc.add_class_to_individual(target, class_id)
            for class_id in list(current):
                if class_id not in wanted:
                    svc.remove_class_from_individual(target, class_id)
            if svc.get_individual(target).class_ids != wanted:
                svc.reorder_individual_classes(target, wanted)
        return target

    def _move_relationship(self, target: str, v: dict[str, Any]) -> str:
        """
        Move a relationship's ends, as creating it would check them: both
        exist, differ, fit its type and make no triple already there.
        """
        relationship = self._repo.get_relationship(target)
        if relationship is None:
            raise EntityNotFoundError("Relationship", target)
        source = v.get("source_id") or relationship.source_id
        end = v.get("target_id") or relationship.target_id
        if source == end:
            raise ValueError("A relationship cannot have the same source and target")
        prop = self._repo.get_property_definition(relationship.property_definition_id)
        if prop is None:
            raise EntityNotFoundError("PropertyDefinition", relationship.property_definition_id)
        fit = RelationshipFit(self._repo)
        source_classes, target_classes = fit.end_class_ids(source), fit.end_class_ids(end)
        if source_classes is None or target_classes is None:
            raise EntityNotFoundError("Entity", source if source_classes is None else end)
        misfit = fit.misfit(prop, source_classes, target_classes)
        if misfit is not None:
            raise DomainRangeMismatchError(prop.identifier, misfit)
        if any(
            r.id != target
            for r in self._repo.list_relationships(
                source_id=source, target_id=end, property_id=prop.id, limit=None
            )
        ):
            raise ValueError(
                f"A {prop.identifier} relationship from {source} to {end} is already there"
            )
        return self._ontology.repoint_relationship(target, source_id=source, target_id=end).id

    def _move_class(self, target: str, v: dict[str, Any]) -> str:
        """Scheme first (move_class needs the parent in the class's current scheme), then parent."""
        svc = self._ontology
        if "concept_scheme_id" in v:
            svc.move_class_to_scheme(target, v["concept_scheme_id"])
            try:
                svc.move_class(target, v.get("parent_class_id"))
            except (OntologyError, ValueError) as exc:
                raise ValueError(
                    f"moved to scheme {v['concept_scheme_id']} but not to parent "
                    f"{v.get('parent_class_id')}: {exc}; revert the proposal to undo"
                ) from exc
            return target
        return svc.move_class(target, v["parent_class_id"]).id


def _nothing(_entity_id: str) -> None:
    """A getter for a kind this service has no store for."""
    return None


def _closed_as_duplicate(operation: ProposedOperation) -> bool:
    """Rejected as a copy of another proposal's operation, which landed as result_entity_id."""
    return (
        operation.status is OperationStatus.REJECTED
        and operation.reason_code is RejectionReason.DUPLICATE
        and operation.result_entity_id is not None
    )


def _operation(proposals: Mapping[str, ChangeProposal], ref: OperationRef) -> ProposedOperation:
    """The operation a reference names, in proposals as read."""
    operation = next(
        (o for o in proposals[ref.proposal_id].operations if o.id == ref.operation_id), None
    )
    if operation is None:
        raise ValueError(f"Change proposal {ref.proposal_id} has no operation {ref.operation_id}")
    return operation


def _check_ref_target(operation: ProposedOperation, refs: Mapping[str, OperationKind]) -> None:
    """
    An operation that targets "$ref" is a class update of an earlier class create
    in the proposal, setting only its distinguish_from (#1983): two classes the
    proposal creates can then name each other. Anything else goes in the create.
    """
    target = str(operation.target_id)
    if operation.kind is not K.CLASS or operation.op is not OperationType.UPDATE:
        raise _Invalid(
            "invalid",
            f"Only a class update can target {target}, a create of this proposal;"
            " put the change in the create",
        )
    ref_kind = refs.get(target[1:])
    if ref_kind is None:
        raise _Invalid("unknown_ref", f"target_id {target} names no create earlier in the proposal")
    if ref_kind is not K.CLASS:
        raise _Invalid("invalid", f"target_id {target} is a {ref_kind.value}, not a class")
    others = sorted(set(operation.fields) - {"distinguish_from"})
    if others or not operation.fields:
        raise _Invalid(
            "invalid",
            f"An update of {target}, a class this proposal creates, sets only"
            f" distinguish_from; put {others or 'the change'} in its create",
        )
    entries = operation.fields["distinguish_from"]
    if isinstance(entries, list) and any(
        isinstance(e, dict) and e.get("class_id") == target for e in entries
    ):
        raise _Invalid("invalid", f"{target} can't distinguish itself from itself")


def _check_individual_edit(label: str, fields: Mapping[str, Any]) -> None:
    """
    An individual create's edit sets only a non-empty title, class_ids and/or
    data_properties (checked against the classes when it applies).
    """
    unknown = sorted(set(fields) - _INDIVIDUAL_EDIT_FIELDS)
    if unknown:
        raise ValueError(
            f"{label}: an individual create's edit sets only title, class_ids and "
            f"data_properties, not {unknown}"
        )
    _check_data_edit_shape(label, fields)
    title = fields.get("title", "-")
    if not isinstance(title, str) or not title.strip():
        raise ValueError(f"{label}: an edited title must be non-empty text")
    class_ids = fields.get("class_ids", ["-"])
    if (
        not isinstance(class_ids, list)
        or not class_ids
        or not all(isinstance(c, str) and c for c in class_ids)
    ):
        raise ValueError(f"{label}: edited class_ids must be a non-empty list of class ids")
    refs = sorted(c for c in fields.get("class_ids", []) if _is_ref(c))
    if refs:
        raise ValueError(f"{label}: an edit can't point at a $ref ({refs})")


def _check_individual_update_edit(label: str, fields: Mapping[str, Any]) -> None:
    """
    An individual update's edit sets only data_properties (checked against the
    individual's classes when it applies).
    """
    unknown = sorted(set(fields) - _INDIVIDUAL_UPDATE_EDIT_FIELDS)
    if unknown:
        raise ValueError(
            f"{label}: an individual update's edit sets only data_properties, not {unknown}"
        )
    _check_data_edit_shape(label, fields)


def _check_data_edit_shape(label: str, fields: Mapping[str, Any]) -> None:
    """An edit's data_properties, if it has them, is an object of attribute identifier to value."""
    if DATA_FIELD not in fields:
        return
    values = fields[DATA_FIELD]
    if not isinstance(values, dict) or not all(isinstance(k, str) and k for k in values):
        raise ValueError(
            f"{label}: edited data_properties must be an object of attribute identifier to value"
        )


def _split_titles(parts: Sequence[str]) -> list[str]:
    """A split's part titles: at least two, none blank, none repeated (trimmed)."""
    if isinstance(parts, str) or not all(isinstance(p, str) for p in parts):
        raise ValueError("A split's parts are a list of titles")
    titles = [p.strip() for p in parts]
    if len(titles) < 2:
        raise ValueError("A split needs at least two parts")
    if not all(titles):
        raise ValueError("Every part of a split needs a title")
    if len(set(titles)) != len(titles):
        raise ValueError("A split's parts need different titles")
    return titles


def _check_splits(original: ProposedOperation) -> None:
    """
    Only an individual create that doesn't restore a deleted one can be split.

    Raises:
        ValueError: If not
    """
    if original.op is not OperationType.CREATE or original.kind is not K.INDIVIDUAL:
        raise ValueError(
            f"seq {original.seq} is a {original.kind.value} {original.op.value};"
            " only an individual create can be split"
        )
    if original.restore:
        raise ValueError(f"seq {original.seq} restores a deleted individual as it was")


def _split_relationships(
    proposal: ChangeProposal, original: ProposedOperation
) -> list[ProposedOperation]:
    """The undecided relationship creates naming an operation by "$ref", in seq order."""
    if not original.ref:
        return []
    named = f"{_REF_PREFIX}{original.ref}"
    return [
        o
        for o in proposal.operations
        if o.kind is K.RELATIONSHIP
        and o.op is OperationType.CREATE
        and not o.decided
        and any(o.fields.get(end) == named for end in _ENDS)
    ]


def _split_carry(
    relationships: Sequence[ProposedOperation],
    carry: Mapping[str, Sequence[int]] | None,
    count: int,
) -> dict[str, list[int]]:
    """Relationship id -> the parts it is carried to: as `carry` says, else every part."""
    carry = dict(carry or {})
    ids = {r.id for r in relationships}
    misplaced = sorted(i for i in carry if i not in ids)
    if misplaced:
        raise ValueError(f"Not relationships of the element being split: {misplaced}")
    targets: dict[str, list[int]] = {}
    for relationship in relationships:
        chosen = carry.get(relationship.id)
        if chosen is None:
            targets[relationship.id] = list(range(count))
            continue
        if not chosen or not all(isinstance(i, int) and not isinstance(i, bool) for i in chosen):
            raise ValueError(
                f"seq {relationship.seq} must be carried to a non-empty list of part indexes"
            )
        if any(not 0 <= i < count for i in chosen) or len(set(chosen)) != len(chosen):
            raise ValueError(f"seq {relationship.seq} is carried to a part that isn't there")
        targets[relationship.id] = sorted(chosen)
    return targets


def _carried_by_split(
    proposal: ChangeProposal, original: ProposedOperation
) -> list[ProposedOperation]:
    """
    The relationship creates a split of `original` rejected, carrying them to
    its parts: each has a copy naming one of those parts. A relationship that
    names `original` but that the split of its other end carried is not one.
    """
    if not original.ref:
        return []
    named = f"{_REF_PREFIX}{original.ref}"
    parts = {
        f"{_REF_PREFIX}{o.ref}"
        for o in proposal.operations
        if o.split_from == original.id and o.ref
    }
    carried = {
        o.split_from
        for o in proposal.operations
        if o.split_from and any(o.fields.get(end) in parts for end in _ENDS)
    }
    return [
        o
        for o in proposal.operations
        if o.kind is K.RELATIONSHIP
        and o.op is OperationType.CREATE
        and o.reason_code is RejectionReason.SPLIT
        and o.id in carried
        and any(o.fields.get(end) == named for end in _ENDS)
    ]


def _check_unsplit(proposal: ChangeProposal, unsplit: Sequence[ProposedOperation]) -> None:
    """
    Refuse to undo a split while what it made was split again, or is still
    named by "$ref" by an undecided operation it didn't make (#1679).

    Raises:
        ChangeProposalStateError: If so
    """
    ids = {o.id for o in unsplit}
    sources = {o.split_from for o in proposal.operations if o.split_from}
    resplit = sorted(o.seq for o in unsplit if o.id in sources)
    if resplit:
        raise ChangeProposalStateError(
            f"seq {resplit} were split again since; undo that split first"
        )
    users = sorted(
        o.seq
        for o in proposal.operations
        if o.id not in ids and not o.decided and any(u.ref and _uses_ref(o, u.ref) for u in unsplit)
    )
    if users:
        raise ChangeProposalStateError(
            f"seq {users} use the parts of the split; decide or remove them first"
        )


def _free_ref(stem: str, used: set[str]) -> str:
    """The first of stem_1, stem_2, ... no operation uses yet, marked used."""
    n = 1
    while f"{stem}_{n}" in used:
        n += 1
    ref = f"{stem}_{n}"
    used.add(ref)
    return ref


def _owner_is_new(fields: Mapping[str, Any]) -> bool:
    """Whether an attribute create's owner (class or relationship type) is a "$ref"."""
    return _is_ref(fields.get("class_id")) or _is_ref(fields.get("property_definition_id"))


def _with_dependents(
    proposal: ChangeProposal, chosen: list[ProposedOperation]
) -> list[ProposedOperation]:
    """
    The chosen operations and every applied operation of the proposal that
    depends on one of them, in seq order: one naming it by "$ref", or naming
    the entity it created by id.

    Raises:
        ChangeProposalStateError: If a dependent is not an individual or
            relationship create (reopening it would undo more than a review
            decision)
    """

    def names(value: Any, operation: ProposedOperation) -> bool:
        values = value if isinstance(value, list) else [value]
        for item in values:
            if not isinstance(item, str):
                continue
            if operation.ref and item == f"{_REF_PREFIX}{operation.ref}":
                return True
            if (
                operation.status is OperationStatus.APPLIED
                and not operation.matched
                and operation.result_entity_id
                and item == operation.result_entity_id
            ):
                return True
        return False

    found = {o.id: o for o in chosen}
    grew = True
    while grew:
        grew = False
        for candidate in proposal.operations:
            if candidate.id in found or candidate.status is not OperationStatus.APPLIED:
                continue
            fields = {**candidate.fields, **(candidate.applied_fields or {})}
            if not any(
                name in ID_FIELDS and names(value, o)
                for name, value in fields.items()
                for o in list(found.values())
            ):
                continue
            if candidate.op is not OperationType.CREATE or candidate.kind not in (
                K.INDIVIDUAL,
                K.RELATIONSHIP,
            ):
                raise ChangeProposalStateError(
                    f"seq {candidate.seq} ({candidate.kind.value} {candidate.op.value}) is applied"
                    " and uses an operation being reopened; it can't be reopened with it"
                )
            found[candidate.id] = candidate
            grew = True
    return sorted(found.values(), key=lambda o: o.seq)


def _check_relationship_edit(label: str, fields: Mapping[str, Any]) -> None:
    """A relationship create's edit sets only its type and ends, each an id."""
    unknown = sorted(set(fields) - _RELATIONSHIP_EDIT_FIELDS)
    if unknown:
        raise ValueError(
            f"{label}: a relationship create's edit sets only property_definition_id,"
            f" source_id and target_id, not {unknown}"
        )
    for name, value in fields.items():
        if not isinstance(value, str) or not value:
            raise ValueError(f"{label}: an edited {name} must be an id")


def _checked_review_ms(
    chosen: list[ProposedOperation], review_ms: Mapping[str, int] | None, action: str
) -> dict[str, int]:
    """
    Review times for operations in this call, each a non-negative integer.

    Raises:
        ValueError: Naming the first misplaced or invalid one
    """
    times = dict(review_ms or {})
    ids = {o.id for o in chosen}
    misplaced = sorted(i for i in times if i not in ids)
    if misplaced:
        raise ValueError(f"review_ms for operations not being {action}: {misplaced}")
    for operation_id, value in times.items():
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_REVIEW_MS:
            raise ValueError(
                f"review_ms for {operation_id} must be a non-negative integer of at most"
                f" {MAX_REVIEW_MS}, not {value!r}"
            )
    return times


def _check_uncovered(
    relationship_ids: Iterable[str],
    covered: Mapping[str, int] | None,
    needs_resolution: bool,
) -> None:
    """
    Fail a relationship-type delete, retarget or reverse while relationships
    using the type still await the proposal's own relationship deletes. Review
    leaves those relationships out (see `_covered`), so the apply must not act
    on them either: the reviewed set and the applied set stay the same.

    Args:
        relationship_ids: The relationships using the type now
        covered: Relationship id -> seq of the awaiting delete that removes it
        needs_resolution: Whether the others (not covered) need a resolution
            this apply lacks, so the message says that too
    """
    covered = covered or {}
    ids = list(relationship_ids)
    seqs = sorted({covered[i] for i in ids if i in covered})
    if not seqs:
        return
    listed = ", ".join(str(s) for s in seqs)
    message = (
        f"relationships using the type are deleted by seq {listed} of this proposal,"
        " not applied yet; apply or reject those first"
    )
    others = sum(1 for i in ids if i not in covered)
    if others and needs_resolution:
        message += f"; the other {others} relationship(s) using it need a resolution too"
    raise _ApplyFailed(UNRESOLVABLE, message)


def _recorded(
    resolution: InUseResolution, resolved: list[ResolvedEdge], replacement: Any, swap: bool
) -> InUseResolution:
    """A resolution as applied: the replacement and the relationships moved or deleted."""
    return InUseResolution(
        strategy=resolution.strategy,
        replacement_property_id=replacement.id if replacement else None,
        replacement_identifier=replacement.identifier if replacement else None,
        reversed=swap,
        edges=resolved,
    )
