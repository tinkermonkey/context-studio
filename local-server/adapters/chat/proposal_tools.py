"""
Proposal tools for the chat assistant and the MCP server: propose changes to a
taxonomy, then follow them.

An agent proposes; a person reviews. These tools can only make and read change
proposals. Accepting, rejecting, applying or reverting operations, and setting a
taxonomy's approval policy or mirrored flag, are a person's decisions in the app
and are never offered as tools. Two exceptions, MCP only, decide nothing:
`mark_proposal_landed` (a client mirroring a taxonomy reports that it wrote a
decided proposal into its source) and `flag_schema_change` (a reviewer working
through an agent records that a decided element needs the schema to change).

`build_proposal_tools` is instantiated once per caller with its ProposalSource
(chat or MCP). Every result names its proposals with kind "proposal", so chat
answers can link them as `entity:proposal/<id>` and MCP results end with their
review page links. Results are compact JSON capped at MAX_PROPOSAL_CHARS: when a
result is longer, whole entries are dropped and the result says so.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable, Optional, Sequence

from pydantic import TypeAdapter

from adapters.chat.tools import (
    ToolArgumentError,
    ToolBase,
    dumps,
    error_outcome,
    int_arg,
    optional_str,
    required_str,
)
from adapters.serialization.views import proposal_response
from domain.chat.value_objects import EntityRef, ToolOutcome
from domain.ontology.value_objects import SourceRevision
from domain.versioning.exceptions import (
    ChangeProposalNotFoundError,
    ChangeProposalStateError,
    OperationError,
    ProposalValidationError,
    RevertConflictError,
    RevertRefusedError,
)
from domain.versioning.proposal_service import (
    ID_FIELDS,
    MAX_SEQ,
    OPERATION_FIELDS,
    ProposalService,
)
from domain.versioning.proposals import (
    MAX_OPERATIONS,
    MOVE_FIELDS,
    BulkAction,
    BulkDraft,
    ChangeProposal,
    OperationDraft,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
    ProposalStatus,
)
from domain.versioning.gold import SCHEMA_CHANGE, SchemaChange
from domain.versioning.provenance import MAX_OFFSET

_logger = logging.getLogger(__name__)

SOURCE_REVISION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "repo": {"type": "string", "description": "The source repository"},
        "commit": {"type": "string", "description": "The commit"},
        "spec_version": {"type": "string", "description": "The source's version label"},
    },
    "additionalProperties": False,
}

PROPOSAL_KIND = "proposal"
# A propose or get_proposal result longer than this pages its operations.
MAX_PROPOSAL_CHARS = 16000
# A result too large even with one entry has its texts cut to this length.
CLIPPED_TEXT_CHARS = 300
DEFAULT_LIMIT = 20
MAX_LIMIT = 50
# An in-use blocker lists at most this many relationships and move targets; the review
# page has all.
MAX_BLOCKER_EDGES = 10
# Dropped from get_proposal's operations first when a result is too large; fields and
# applied_fields stay, and the operations page instead.
BULKY_OPERATION_KEYS = ("base", "evidence")


def proposal_ref(proposal: ChangeProposal) -> EntityRef:
    """The link reference for a proposal: its review page."""
    return EntityRef(id=proposal.id, kind=PROPOSAL_KIND, title=proposal.title)


def _counts(proposal: ChangeProposal) -> dict[str, int]:
    """Operations per status: every status present, withdrawn only when there are some."""
    counts = {s.value: 0 for s in OperationStatus}
    for operation in proposal.operations:
        counts[operation.status.value] += 1
    if not counts[OperationStatus.WITHDRAWN.value]:
        # Listed only when the proposer withdrew some (#1624)
        del counts[OperationStatus.WITHDRAWN.value]
    return counts


def _view(service: ProposalService, proposal: ChangeProposal, dry_run: bool = False) -> dict:
    """
    The proposal as REST returns it (the same serializer, so the two can't
    drift) less its counts, compacted: nulls and empty lists or objects are left out, and each
    in-use blocker lists at most MAX_BLOCKER_EDGES relationships and move
    targets (edges_total and replacements_total say how many there are), and
    dry_run appears only when true.
    """
    view = _compact(proposal_response(service, proposal, dry_run=dry_run).model_dump(mode="json"))
    # The tools give their own counts, by status (_counts); the REST grouping would replace them.
    view.pop("counts", None)
    if not view.get("dry_run"):
        view.pop("dry_run", None)
    for operation in view["operations"]:
        blockers = operation.get("blockers") or {}
        for key in ("edges", "replacements"):
            if len(blockers.get(key, ())) > MAX_BLOCKER_EDGES:
                blockers[f"{key}_total"] = len(blockers[key])
                blockers[key] = blockers[key][:MAX_BLOCKER_EDGES]
    return view


def _compact(value: Any) -> Any:
    """The value without None, empty lists or empty objects, at any depth."""
    if isinstance(value, dict):
        kept = {k: _compact(v) for k, v in value.items()}
        return {k: v for k, v in kept.items() if v is not None and v != [] and v != {}}
    if isinstance(value, list):
        return [_compact(v) for v in value]
    return value


def _capped(
    payload: dict[str, Any],
    list_key: str,
    note: Callable[[int], str],
    total: Optional[int] = None,
    offset: int = 0,
    whole_texts: str = "the review page shows them whole",
) -> tuple[str, list[Any]]:
    """
    Serialize a result within MAX_PROPOSAL_CHARS; returns the content and the
    entries of its list that were kept.

    Whole entries are dropped from the end of the list first, never the last
    one, so paging with offset always advances. If that is not enough, every
    text longer than CLIPPED_TEXT_CHARS is cut and the result says so.

    Args:
        payload: The result
        list_key: The list to cut
        note: What to do about the cut entries, given how many were kept
        total: How many entries there are in all, when the list is one page
            of them (default: the list's length)
        offset: Where the list starts among them, for a page
        whole_texts: Where the cut texts can be read whole, for the clip note
    """
    total = len(payload[list_key]) + offset if total is None else total

    def fit(current: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        items = list(current[list_key])
        content = dumps(current)
        while len(items) > 1 and len(content) > MAX_PROPOSAL_CHARS:
            items = items[: max(len(items) * 3 // 4, 1)]
            shown = f"{offset + 1}-{offset + len(items)}" if offset else str(len(items))
            truncated = f"showing {shown} of {total}; {note(len(items))}"
            current = {**current, list_key: items, "truncated": truncated}
            content = dumps(current)
        return content, current

    content, fitted = fit(payload)
    if len(content) > MAX_PROPOSAL_CHARS:
        clipped = _clipped(payload)
        clipped["clipped"] = (
            f"texts longer than {CLIPPED_TEXT_CHARS} characters are cut; {whole_texts}"
        )
        content, fitted = fit(clipped)
    return content, list(fitted[list_key])


def _clipped(value: Any) -> Any:
    """The value with every text longer than CLIPPED_TEXT_CHARS cut, marked with an ellipsis."""
    if isinstance(value, str) and len(value) > CLIPPED_TEXT_CHARS:
        return value[:CLIPPED_TEXT_CHARS] + "…"
    if isinstance(value, dict):
        return {k: _clipped(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_clipped(v) for v in value]
    return value


def _field_guide() -> str:
    """What each kind of operation may set, from the service's own validation tables."""
    lines = []
    for kind in OperationKind:
        spec = OPERATION_FIELDS[kind]
        create = [f"{f}*" for f in sorted(spec.required)] + sorted(spec.create - spec.required)
        parts = [f"create {', '.join(create)}"]
        if spec.update:
            parts.append(f"update {', '.join(sorted(spec.update))}")
        if spec.clearable:
            parts.append(f"null clears {', '.join(sorted(spec.clearable))}")
        if kind in MOVE_FIELDS:
            parts.append(f"move {', '.join(sorted(MOVE_FIELDS[kind]))}")
        lines.append(f"- {kind.value}: {'; '.join(parts)}")
    return "\n".join(lines)


_EVIDENCE_SCHEMA = {
    "type": "array",
    "description": (
        "Supporting quotes or links, or passages in a source (source_id with start and end);"
        " an applied individual, relationship or class operation records each source passage"
        " as the entity's provenance"
    ),
    "items": {
        "type": "object",
        "properties": {
            "quote": {"type": "string", "description": "A quote from a source"},
            "url": {"type": "string", "description": "Where it comes from"},
            "entity_id": {"type": "string", "description": "A workspace entity it rests on"},
            "source_id": {"type": "string", "description": "A source the passage is in"},
            "page": {
                "type": ["integer", "null"],
                "minimum": 0,
                "maximum": MAX_OFFSET,
                "description": "The passage's page in the source, if it has pages",
            },
            "start": {
                "type": "integer",
                "minimum": 0,
                "maximum": MAX_OFFSET,
                "description": "The passage's start offset in the source's text",
            },
            "end": {
                "type": "integer",
                "minimum": 0,
                "maximum": MAX_OFFSET,
                "description": "The passage's end offset (exclusive, not before start)",
            },
        },
    },
}

_ALTERNATIVES_SCHEMA = {
    "type": "array",
    "description": (
        "Individual create only: individuals already in the dataset this one may be (near"
        " matches). A reviewer may choose one instead of creating it; operations that use"
        ' its "$<ref>" then point at the existing individual'
    ),
    "items": {
        "type": "object",
        "properties": {
            "kind": {"type": "string", "enum": ["existing"]},
            "entity_id": {"type": "string", "description": "The existing individual"},
            "similarity": {"type": "number", "minimum": 0, "maximum": 1},
        },
        "required": ["kind", "entity_id"],
        "additionalProperties": False,
    },
}

OPERATION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "seq": {
            "type": "integer",
            "minimum": 0,
            "maximum": MAX_SEQ,
            "description": "Unique position in the proposal; operations apply in seq order",
        },
        "op": {"type": "string", "enum": [t.value for t in OperationType]},
        "kind": {"type": "string", "enum": [k.value for k in OperationKind]},
        "target_id": {
            "type": "string",
            "description": (
                "The existing entity (update, move, delete); omit for a create. A class"
                ' update setting only distinguish_from may target "$<ref>" of an earlier'
                " class create, so two new classes can name each other"
            ),
        },
        "ref": {
            "type": "string",
            "description": (
                'Create only: a name for the new entity, so later operations can use "$<ref>"'
                " in an id field"
            ),
        },
        "fields": {
            "type": "object",
            "description": (
                "Create: every field (* required); update: only the changed ones; move: the"
                " new parent or scheme, or a relationship's new source_id and target_id;"
                " delete: none. An update may give description,"
                " vision or standard_reference as anchored edits instead of the whole text:"
                ' {"edits": [{"after":'
                ' anchor, "insert": text}, {"replace": anchor, "with": text}, {"delete":'
                " anchor}]}, applied in order, each anchor appearing exactly once"
            ),
        },
        "rationale": {"type": "string", "description": "Why this change"},
        "notes": {
            "type": "string",
            "description": (
                "Free-text notes to keep with this change (e.g. a maintainer's notes); never"
                " applied to the entity"
            ),
        },
        "evidence": _EVIDENCE_SCHEMA,
        "alternatives": _ALTERNATIVES_SCHEMA,
        "probability": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
            "description": (
                "Your confidence in this change, 0 to 1. An operation without one never"
                " auto-applies under a taxonomy's approval policy, whatever its minimum"
                " (0 included), pipelines' operations too; a person decides it"
            ),
        },
        "resolves_claim_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": (
                "Ids of the taxonomy's claims (list_claims) this change resolves: once it"
                " applies they read resolved, with this proposal named. While it is pending,"
                " rejected or withdrawn they stay open"
            ),
        },
        "replacement": {
            "type": "string",
            "description": (
                "Property, class or predicate delete only: the relationship type, class or"
                ' predicate that replaces the deleted one, by id, identifier or "$<ref>" of an'
                " earlier create of the same kind. Name it whenever another type expresses the"
                " deleted one; review flags a relationship type replacement that links a"
                " different pair of classes. A predicate delete needs one while relationship"
                " types still use the predicate: they move to it"
            ),
        },
    },
    "required": ["seq", "op", "kind"],
    "additionalProperties": False,
}
# The keys an operation takes; anything else is refused, never dropped (#1962).
OPERATION_KEYS = frozenset(OPERATION_SCHEMA["properties"])

BULK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "op": {
            "type": "string",
            "enum": [a.value for a in BulkAction],
            "description": (
                "delete: delete every individual of the class; move: replace the class by"
                " to_class_id in each one's class_ids"
            ),
        },
        "class_id": {
            "type": "string",
            "description": "The class whose direct members match (not its subclasses')",
        },
        "to_class_id": {"type": "string", "description": "A move only: the class they take"},
        "rationale": {
            "type": "string",
            "description": "Why; kept on every operation the filter expands into",
        },
    },
    "required": ["op", "class_id"],
    "additionalProperties": False,
}
BULK_KEYS = frozenset(BULK_SCHEMA["properties"])
BULK_DESCRIPTION = (
    "Bulk filters: delete or move every individual of a class with one entry instead of one"
    " operation each. It matches the class's direct members in the proposal's dataset, and is"
    " expanded into ordinary delete (or class_ids update) operations numbered after the"
    " others' seqs: the set is frozen when you propose, and anything changed or deleted"
    " afterwards is stale, as for any operation. The expanded operations count toward the"
    f" {MAX_OPERATIONS}-operation limit, and review lists them under one header. An operation"
    " of your own on an individual a filter covers is refused (conflicting_op); leave it to"
    " the filter or narrow the filter. dry_run shows what a filter expands into."
)


# What to do once a proposal's operations are decided (#2023); the server's
# instructions and get_proposal say it the same way
SPLIT_REASONS_STEP = (
    " Once its operations are decided, split its reasons into claims: run_refinement with"
    ' pipeline "notes_to_claims" and scope {"proposal_id": <this id>} (it reads the'
    " operations' notes, the reviewers' reasons and the advocates' concerns), follow it with"
    " get_run, then"
    ' run_refinement with pipeline "claim_triage" and scope {"proposal_id": <this id>,'
    ' "untriaged": true}; list_claims with proposal_id then lists them with their triage.'
    " A claim split from a person's own decision reason waits for their verdict on the"
    " Claims page: never record one for them."
)


class _ProposalTool(ToolBase):
    """Base for proposal tools: a missing proposal is an error outcome."""

    def __init__(self, service: ProposalService, source: ProposalSource) -> None:
        self._service = service
        self._source = source

    def _run_safely(self, args: dict[str, Any]) -> ToolOutcome:
        try:
            return super()._run_safely(args)
        except ChangeProposalNotFoundError as exc:
            return error_outcome(f"{exc}.", "Proposal not found")


class ProposeChangesTool(_ProposalTool):
    """Propose a set of changes to one taxonomy, for a person to review."""

    name = "propose_changes"
    description = (
        "Propose changes to one taxonomy. You cannot change the workspace directly: a"
        " person reviews the proposal in Context Studio and accepts or rejects each"
        " operation; the taxonomy's approval policy may apply some at once. Read the"
        " taxonomy's vision (get_entity on it) first and judge each change against it."
        " Look up every id you use; never guess one. The whole proposal is validated"
        " first: if any operation is invalid nothing is stored and the result lists"
        " each problem by seq (stored false), so fix them and send all the operations"
        " again. Otherwise each operation comes back applied (by policy), pending or"
        " failed, with its scope (editorial, additive or breaking). A relationship-type"
        " delete whose type relationships still use has blockers: those relationships"
        " (edges), the types they could all move to (replacements) or why none fits"
        " (move_unavailable_reason); a reviewer must resolve them before it applies."
        " A delete naming its replacement has replacement_check (see get_proposal)."
        " A relationship create whose source or target doesn't fit its type's domain or"
        " range (an individual of a subclass fits) has domain_range_mismatch saying why;"
        " it never applies as is: pick a fitting type or ends, or leave it out."
        " With dry_run true nothing is stored or applied: you get the same check, each"
        " operation's scope, stale flag, blockers, replacement check and auto_apply"
        " (eligible to auto-apply: the approval policy would apply it at once and no"
        " blockers stop it; applying can still fail), then propose for real.\n"
        "Kind property is a relationship type (property definition); attribute is a"
        " data attribute of a class; relationship links two classes or individuals."
        " A property's canonical_predicate must be one of its taxonomy's predicates"
        " (list_predicates; the taxonomy of its domain class, else its range class,"
        " else the proposal's) or one a predicate create earlier in the proposal adds,"
        " and can't be cleared. Kind predicate is a relation verb in the proposal's"
        " taxonomy's catalog: its identifier (e.g. part_of, navigates-to) never changes;"
        " to rename one, create the new one and delete the old with it as replacement."
        " A predicate's inverse (the verb read the other way, e.g. has_part; null"
        " clears it) and its OWL characteristics (transitive, symmetric, reflexive,"
        " functional: true or false) are its own fields. A client's other predicate"
        " fields (DR's category and archimate_alignment) stay in its reference's"
        " metadata.\n"
        "Fields per kind (* required on create):\n"
        f"{_field_guide()}\n"
        "A relationship update sets only its attributes; to change its ends, delete it"
        " and create another. A DR relationship type (a property with a"
        " documentation_robotics external reference) keeps its spec strength and"
        " evidence lines in that reference's metadata:"
        ' {"strength", "evidence": [...]}. Give them on a create; to'
        " change them, update external_references, which replaces the whole list, so"
        " send every reference and every metadata key. A relationship type's structure"
        " is its own fields: min_per_source, max_per_source and max_per_target (null:"
        " no limit; DR's cardinality maps to them: many-to-one is max_per_source 1,"
        " one-to-many max_per_target 1, one-to-one both), hierarchy (no cycles) and"
        " symmetric (both need the same domain and range). Its edge attributes (values"
        " its relationships carry, such as a quantity) are attribute operations with"
        " property_definition_id instead of class_id; a relationship's attributes must"
        " fit them (datatype, allowed values, required). An individual's data_properties"
        " map attribute identifiers (of its classes, inherited ones included) to values"
        " of the attribute's datatype (a number is an integer or decimal, a date is"
        ' "YYYY-MM-DD" text); on an update, only those given change and null'
        " removes one. To merge duplicate individuals, propose op merge on kind individual:"
        ' target_id is the survivor, fields {"merged_ids": [the others]}; applying it moves'
        " their relationships, sources, external references and attribute values (the"
        " survivor's win) to the survivor, which also takes a description it lacks, keeps"
        " their titles as its alternative_labels and deletes them. A person reviews it; reverting it proposes a reversal that restores them."
        " A class's operational definition: distinguish_from is"
        ' [{"class_id": a class of the taxonomy (or "$<ref>" of an earlier class create in'
        ' the same proposal), "when": when to use it instead}]; for two new classes that'
        ' name each other, create both, then update the first by target_id "$<ref>"'
        " with only distinguish_from; evidence_signals a list of"
        " text, standard_reference text; null"
        " clears each. Id fields"
        f' ({", ".join(sorted(ID_FIELDS))}) take an existing id or "$<ref>" of an'
        " earlier create in the same proposal.\n"
        "Kind mapping reads the proposal's taxonomy (its source) as another taxonomy"
        " (target_taxonomy_id, e.g. the DR spec as C4); settings are"
        ' {"merge_by_name": [target class ids], "fold_depth": n}. Kind mapping_rule is one'
        " rule of a mapping: kind is element, identity, containment, placement, fold,"
        " relationship or derived (fixed once created), position (in fields, like every field) its place from 0 among the mapping's"
        " rules of that kind (element rules apply first match wins: give it to put a rule"
        " ahead of another; omit it to add at the end; a move changes only position), and params by kind, every id an existing id of"
        " the side named (source: the proposal's taxonomy; target: the mapping's) or a"
        ' "$<ref>": element {source_class, target_class, when?: {attribute, in | not_in:'
        " [values its allowed_values hold]}, set?: [{attribute (target), value | from"
        " (source attribute) | from_name: true, suffix?}], match?: a skos match};"
        " identity {predicate, target_class}; containment {relationship_type (a source"
        " property), parent: source|target, mode: strict|shared}; placement {relationship_type (a source"
        " property: the hosting link), host: source|target (the end that hosts), target_class (the"
        " class of each instance: one per host)}; fold {predicate,"
        " folded: source|target, classes?, set?}; relationship {predicate,"
        " target_relation (a target predicate), direction: keep|flip, label?}; derived"
        " {via_classes, from and to: {predicate, via_end: source|target,"
        " target_classes?}, target_relation, label}. curation is"
        " {justification (a SEMAPV term), confidence 0-1, author_id, reviewer_id,"
        " mapping_date, comment}. A rule's description, label or curation change is"
        " editorial, a new rule additive, anything else breaking.\n"
        "A delete of a class, predicate, relationship type or attribute that a mapping rule"
        " names, or an attribute update that stops allowing a value a rule's guard tests,"
        " has mapping_in_use: the rules (on either taxonomy) and the order to fix them in."
        " It never applies while a rule names the entity (mapping_in_use). Rules of this"
        " taxonomy: update or delete them in the same proposal, with a lower seq than the"
        " change. Rules of another taxonomy (the mapping's owner, e.g. C4's rules naming a"
        " DR class): this proposal can't change them, so first propose the rule fix on the"
        " owning taxonomy and let it land, then apply this change again (or propose it"
        " again). Each use in mapping_in_use that nothing in the proposal fixes yet has"
        " suggested_fixes: ready operations (retarget to a replacement candidate,"
        " narrow the guard, drop the parts that name it, edit the settings, or delete the"
        " rule). Each retarget names one candidate, with its basis (successor: the"
        " replacement the delete names; parent: the deleted class's parent; same_name: an"
        " entity named alike) and its effect (what the rule would then match: a count and a"
        " sample of individuals or relationships); choose with the user, never for them. Add one with amend_proposal (add: [its operation]) and apply it before the"
        " change; for another taxonomy's rule (in_this_proposal false) propose its operation"
        " there (a new proposal, or that taxonomy's open one). A use an open proposal on the"
        " owning taxonomy already fixes has fixed_elsewhere instead (that proposal, its"
        " status, and the fixing seq with its status): it must land first."
        " check_mapping lists what is wrong with a stored mapping.\n"
        "Kind litmus_test is a yes/no question that tells apart classes extraction confuses"
        " (identifier unique in the taxonomy). It starts as draft; state may be set to draft"
        " or retired, never kept, which only measuring it against its examples sets."
        " Kind litmus_attachment puts a test on a class, predicate, individual or"
        " relationship of the proposal's taxonomy (entity_kind, entity_id, which may be a"
        " $ref to a create of that kind) with a polarity: toward (a yes points to it) or"
        " away; a test sits on an entity once. Kind litmus_example is a snippet, its"
        " expected_answer (true or false), a one-line reason and an origin (gold, reviewer"
        " or draft). list_litmus_tests and get_litmus_test read them.\n"
        "To change part of a long text in an update, send anchored edits instead of the"
        " whole text. They work on description (any kind), vision (a taxonomy) and"
        " standard_reference (a class), and on no other field:"
        ' "vision": {"edits": [{"after": anchor, "insert": text},'
        ' {"replace": anchor, "with": text}, {"delete": anchor}]}. They apply in order;'
        " each anchor must appear exactly once in the text it is applied to, or the"
        " operation is refused (anchor_not_found, anchor_not_unique). Accepting applies"
        " them to the text as it is then, keeping changes made since; the operation is"
        " stale only if an anchor no longer matches.\n"
        f"At most {MAX_OPERATIONS} operations per proposal (what bulk filters expand into"
        " counts). For a larger pass, export"
        " the taxonomy's bundle (GET /api/v1/interchange/bundles/{taxonomy_id}), edit"
        " it and import it (POST /api/v1/interchange/bundles): the import proposes"
        " every change it plans as one proposal.\n"
        "To delete or move every individual of a class, send a bulk filter instead of one"
        " operation per individual."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "The taxonomy the changes are about"},
            "dataset": {
                "type": "string",
                "description": (
                    "The dataset (identifier or id) its individual and relationship"
                    " operations are in. Needed only when the taxonomy has several datasets"
                    " (see list_datasets); every individual they reference must be in it"
                ),
            },
            "supersedes": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Ids of your open proposals on the same taxonomy this one replaces:"
                    " once it is stored each is withdrawn (what it applied rolled back)"
                    " and linked to it as superseded"
                ),
            },
            "review_only": {
                "type": "boolean",
                "description": (
                    "Keep the taxonomy's approval policy off it: nothing auto-applies, a"
                    " person decides every operation (default false)"
                ),
            },
            "title": {"type": "string", "description": "A short summary of the proposal"},
            "rationale": {
                "type": "string",
                "description": (
                    "Why these changes, as a whole, in markdown (code spans, lists,"
                    " emphasis, links): the review page renders it above the operations"
                ),
            },
            "operations": {
                "type": "array",
                "maxItems": MAX_OPERATIONS,
                "items": OPERATION_SCHEMA,
                "description": "The operations; at least one, counting what 'bulk' expands into",
            },
            "bulk": {"type": "array", "items": BULK_SCHEMA, "description": BULK_DESCRIPTION},
            "dry_run": {
                "type": "boolean",
                "description": "Validate and preview only; store and apply nothing",
            },
            "source_revision": {
                **SOURCE_REVISION_SCHEMA,
                "description": (
                    "For a taxonomy that mirrors your source (a spec in your repository):"
                    " the revision you drafted the proposal against. Without it, the"
                    " revision the taxonomy was last imported at is recorded."
                ),
            },
        },
        "required": ["taxonomy_id", "title", "operations"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = required_str(args, "taxonomy_id")
        title = required_str(args, "title")
        rationale = optional_str(args, "rationale")
        dry_run = args.get("dry_run", False)
        review_only = args.get("review_only", False)
        if not isinstance(review_only, bool):
            raise ToolArgumentError("'review_only' must be true or false")
        if not isinstance(dry_run, bool):
            raise ToolArgumentError("'dry_run' must be true or false")
        raw = args.get("operations", [])
        bulk = _bulk_drafts(args.get("bulk"))
        if not isinstance(raw, list) or not (1 if not bulk else 0) <= len(raw) <= MAX_OPERATIONS:
            raise ToolArgumentError(
                f"'operations' must be a list of {1 if not bulk else 0} to {MAX_OPERATIONS} items"
            )

        revision = _revision(args.get("source_revision"), "source_revision")
        drafts, errors = _drafts(raw)
        if errors:
            return _not_stored(errors, drafts, checked=False)
        supersedes = _ids(args, "supersedes")
        for old_id in supersedes:
            try:
                why = _foreign(self._service.get(old_id), self._source)
            except ChangeProposalNotFoundError:
                continue  # propose reports it, with everything else wrong
            if why is not None:
                return _not_stored([OperationError(None, "not_yours", why)], drafts)
        try:
            proposal = self._service.propose(
                taxonomy_id,
                title,
                drafts,
                self._source,
                rationale=rationale,
                dry_run=dry_run,
                source_revision=revision,
                dataset_id=optional_str(args, "dataset"),
                review_only=review_only,
                supersedes=supersedes,
                bulk=bulk,
            )
        except ProposalValidationError as exc:
            return _not_stored(exc.errors, drafts)
        except Exception:  # noqa: BLE001 - the agent gets an answer, the log the detail
            _logger.exception("propose_changes could not store a proposal")
            return error_outcome(
                f"The proposal could not be {'checked' if dry_run else 'stored'} because of"
                " a server error.",
                "Proposal not checked" if dry_run else "Proposal not stored",
            )
        try:
            view = _view(self._service, proposal, dry_run=dry_run)
        except Exception:  # noqa: BLE001 - stored already: never invite a duplicate
            _logger.exception("propose_changes could not describe proposal %s", proposal.id)
            if dry_run:
                return error_outcome(
                    "The dry run passed validation, but its details could not be read"
                    " because of a server error.",
                    "Dry run details unavailable",
                )
            return _stored(proposal, None)
        return _dry_run(view) if dry_run else _stored(proposal, view)


def _without_bulky(operation: dict[str, Any]) -> dict[str, Any]:
    """An operation view less base and evidence, in its amendments too."""
    kept = {k: v for k, v in operation.items() if k not in BULKY_OPERATION_KEYS}
    if "amendments" in kept:
        kept["amendments"] = [
            {k: v for k, v in a.items() if k not in BULKY_OPERATION_KEYS}
            for a in kept["amendments"]
        ]
    return kept


def _foreign(proposal: ChangeProposal, source: ProposalSource) -> str | None:
    """
    Why a client of one source can't amend, withdraw or supersede this proposal:
    clients drive their own proposals, so an agent never rolls back a pipeline's
    or a person's. None when it can.
    """
    if proposal.source is source:
        return None
    return (
        f"Proposal {proposal.id} was proposed by {proposal.source.value}, not {source.value};"
        " you can amend, withdraw or supersede only proposals you made"
    )


def _ids(args: dict[str, Any], key: str) -> list[str]:
    """A list of ids from tool input (empty when absent)."""
    value = args.get(key) or []
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ToolArgumentError(f"'{key}' must be a list of ids")
    return value


class AmendProposalTool(_ProposalTool):
    """The proposer changes its own open proposal in place (#1624)."""

    name = "amend_proposal"
    description = (
        "Change your open proposal in place instead of proposing it again: replace"
        " pending (or failed) operations by seq, add operations, remove pending ones,"
        " restate its title or rationale (say what a rebase changed there, not in an"
        " operation's rationale)."
        " A replace item gives seq and what changes (e.g. just fields); anything it"
        " leaves out is kept from the operation it replaces, and its fields merge key by"
        " key over the operation's. Only your own proposals (this client's source). Each changed operation is"
        " validated and scoped as in propose_changes, goes back to pending, and keeps"
        " what it replaced (get_proposal shows amended_at and amendments, so the"
        " reviewer reads it again). remove takes pending operations only; a removed one"
        " is withdrawn. Applied, rejected and withdrawn operations never change. dry_run checks without changing anything."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "The proposal's id"},
            "title": {"type": "string", "description": "Its new title (left out: kept)"},
            "rationale": {
                "type": "string",
                "description": (
                    "Its new rationale as a whole (left out: kept; empty: cleared). Neither"
                    " title nor rationale sends an operation back for review"
                ),
            },
            "replace": {
                "type": "array",
                "items": {"type": "object"},
                "description": (
                    "Operations by seq, as in propose_changes; keys left out are"
                    " kept from the operation being replaced"
                ),
            },
            "add": {
                "type": "array",
                "items": {"type": "object"},
                "description": "New operations with seqs the proposal doesn't have",
            },
            "remove": {
                "type": "array",
                "items": {"type": "integer"},
                "description": "Seqs of pending operations to withdraw (not failed ones)",
            },
            "add_bulk": {
                "type": "array",
                "items": BULK_SCHEMA,
                "description": (
                    BULK_DESCRIPTION + " They are numbered after every seq the proposal has, and"
                    " the limit counts the proposal's operations after they expand."
                ),
            },
            "dry_run": {"type": "boolean", "description": "Validate only (default false)"},
        },
        "required": ["proposal_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        dry_run = args.get("dry_run", False)
        if not isinstance(dry_run, bool):
            raise ToolArgumentError("'dry_run' must be true or false")
        title = args.get("title")
        rationale = args.get("rationale")
        if title is not None and not isinstance(title, str):
            raise ToolArgumentError("'title' must be a string")
        if rationale is not None and not isinstance(rationale, str):
            raise ToolArgumentError("'rationale' must be a string")
        remove = args.get("remove") or []
        if not isinstance(remove, list) or not all(
            isinstance(s, int) and not isinstance(s, bool) for s in remove
        ):
            raise ToolArgumentError("'remove' must be a list of seqs")
        try:
            proposal = self._service.get(proposal_id)
        except ChangeProposalNotFoundError as exc:
            return error_outcome(str(exc), "Proposal not found")
        why = _foreign(proposal, self._source)
        if why is not None:
            return error_outcome(why, "Proposal not amended")
        current = {o.seq: o for o in proposal.operations}
        raw_replace = args.get("replace") or []
        raw_add = args.get("add") or []
        if not isinstance(raw_replace, list) or not isinstance(raw_add, list):
            raise ToolArgumentError("'replace' and 'add' must be lists of operations")
        replace, replace_errors = _drafts(
            [_merged(item, current.get(item.get("seq"))) for item in raw_replace]
            if all(isinstance(i, dict) for i in raw_replace)
            else raw_replace
        )
        add, add_errors = _drafts(raw_add)
        add_bulk = _bulk_drafts(args.get("add_bulk"))
        if replace_errors or add_errors:
            return _not_amended([*replace_errors, *add_errors])
        try:
            amended = self._service.amend(
                proposal_id,
                replace=replace,
                add=add,
                remove=remove,
                dry_run=dry_run,
                title=title,
                rationale=rationale,
                add_bulk=add_bulk,
            )
        except ProposalValidationError as exc:
            return _not_amended(exc.errors)
        except ChangeProposalStateError as exc:
            return error_outcome(str(exc), "Proposal not amended")
        view = _view(self._service, amended, dry_run=dry_run)
        return _dry_run(view) if dry_run else _stored(amended, view)


def _merged(item: dict[str, Any], operation: Any) -> dict[str, Any]:
    """
    A replace item over the operation it replaces: what it leaves out is kept,
    and its fields merge key by key over the operation's (to drop a field, the
    REST amend takes whole operations).
    """
    if operation is None:
        return item
    # A field proposed as anchored edits is kept as its edits, so they are
    # applied again to the current text, not frozen as the text they made.
    proposed = {
        **operation.fields,
        **{name: {"edits": edits} for name, edits in operation.text_edits.items()},
    }
    kept = {
        "op": operation.op.value,
        "kind": operation.kind.value,
        "target_id": operation.target_id,
        "ref": operation.ref,
        "fields": proposed,
        "rationale": operation.rationale,
        "notes": operation.notes,
        "evidence": operation.evidence,
        "probability": operation.probability,
        "replacement": operation.proposed_replacement_id,
        "alternatives": operation.alternatives,
        "resolves_claim_ids": operation.resolves_claim_ids,
    }
    merged = {**kept, **item}
    if isinstance(item.get("fields"), dict):
        merged["fields"] = {**proposed, **item["fields"]}
    return merged


def _not_amended(errors: Sequence[OperationError]) -> ToolOutcome:
    """A refused amendment: every problem, by seq."""
    payload = {
        "amended": False,
        "errors": [{"seq": e.seq, "code": e.code, "message": e.message} for e in errors],
        "next": "Nothing changed. Fix these and call amend_proposal again.",
    }
    content, _ = _capped(payload, "errors", lambda _: "fix these and resend to see the rest")
    return ToolOutcome(content=content, summary=f"Proposal not amended: {len(errors)} problems")


class WithdrawProposalTool(_ProposalTool):
    """The proposer withdraws its own open proposal (#1624)."""

    name = "withdraw_proposal"
    description = (
        "Withdraw your open proposal when you no longer stand behind it, so the"
        " reviewer doesn't have to reject it: what it applied is rolled back, its"
        " undecided operations are withdrawn, and it ends withdrawn. Name the"
        " proposal that replaces it in superseded_by to link the two (or pass"
        " supersedes to propose_changes, which does both in one call). Refused for a"
        " proposal that isn't open, one another source made (only your own), or when"
        " what it applied can't be rolled back."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "The proposal's id"},
            "superseded_by": {
                "type": "string",
                "description": "The proposal that replaces it",
            },
            "note": {"type": "string", "description": "Why, kept on the link"},
        },
        "required": ["proposal_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        try:
            why = _foreign(self._service.get(proposal_id), self._source)
        except ChangeProposalNotFoundError as exc:
            return error_outcome(str(exc), "Proposal not found")
        if why is not None:
            return error_outcome(why, "Proposal not withdrawn")
        try:
            proposal = self._service.withdraw(
                proposal_id,
                superseded_by=optional_str(args, "superseded_by"),
                note=optional_str(args, "note"),
                withdrawn_by=self._source.value,
            )
        except ChangeProposalNotFoundError as exc:
            return error_outcome(str(exc), "Proposal not found")
        except (ChangeProposalStateError, RevertConflictError, RevertRefusedError) as exc:
            return error_outcome(str(exc), "Proposal not withdrawn")
        return ToolOutcome(
            content=dumps(_proposal_summary(proposal)),
            summary=f"Proposal withdrawn: {proposal.title}",
            entities=(proposal_ref(proposal),),
        )


def _bulk_drafts(raw: Any) -> list[BulkDraft]:
    """Bulk filters from tool input (none when absent)."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ToolArgumentError("'bulk' must be a list of filters")
    filters: list[BulkDraft] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ToolArgumentError(f"bulk[{index}] is not an object")
        unknown = sorted(set(item) - BULK_KEYS)
        if unknown:
            raise ToolArgumentError(
                f"bulk[{index}] has keys a filter doesn't take: {unknown}; its keys are"
                f" {sorted(BULK_KEYS)}"
            )
        filters.append(
            BulkDraft(
                op=item.get("op", ""),
                class_id=item.get("class_id", ""),
                to_class_id=item.get("to_class_id"),
                rationale=item.get("rationale"),
            )
        )
    return filters


def _drafts(raw: Sequence[Any]) -> tuple[list[OperationDraft], list[OperationError]]:
    """
    Operation drafts from tool input, and the problems the service can't report
    itself (an item that isn't an object, a missing seq, a non-text ref).
    """
    drafts: list[OperationDraft] = []
    errors: list[OperationError] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(OperationError(None, "invalid", f"operations[{index}] is not an object"))
            continue
        seq = item.get("seq")
        if isinstance(seq, bool) or not isinstance(seq, int):
            errors.append(
                OperationError(None, "invalid", f"operations[{index}] needs an integer seq")
            )
            continue
        unknown = sorted(set(item) - OPERATION_KEYS)
        if unknown:
            errors.append(
                OperationError(
                    seq,
                    "invalid",
                    f"operations[{index}] has keys an operation doesn't take: {unknown};"
                    f" an operation's keys are {sorted(OPERATION_KEYS)}, and what the"
                    " entity gets (a rule's position included) goes in fields",
                )
            )
            continue
        bad_text = [
            k
            for k in ("ref", "rationale", "notes", "replacement")
            if item.get(k) is not None and not isinstance(item.get(k), str)
        ]
        if bad_text:
            errors.append(OperationError(seq, "invalid", f"{', '.join(bad_text)} must be text"))
            continue
        drafts.append(
            OperationDraft(
                seq=seq,
                op=item.get("op", ""),
                kind=item.get("kind", ""),
                target_id=item.get("target_id"),
                ref=item.get("ref"),
                fields=item.get("fields") or {},
                rationale=item.get("rationale"),
                notes=item.get("notes"),
                evidence=item.get("evidence") or [],
                probability=item.get("probability"),
                replacement=item.get("replacement"),
                alternatives=item.get("alternatives") or [],
                resolves_claim_ids=item.get("resolves_claim_ids") or [],
            )
        )
    return drafts, errors


def _not_stored(
    errors: Sequence[OperationError], drafts: Sequence[OperationDraft], checked: bool = True
) -> ToolOutcome:
    """
    A rejected proposal: every problem, so the agent can fix them and resend.

    Args:
        errors: The problems found
        drafts: The operations that could be read
        checked: Whether the service validated the drafts; when the input
            itself was malformed they are listed as unchecked instead of valid
    """
    invalid = [
        {"seq": e.seq, "status": "invalid", "code": e.code, "message": e.message}
        for e in errors
        if e.seq is not None
    ]
    general = [{"code": e.code, "message": e.message} for e in errors if e.seq is None]
    others = sorted({d.seq for d in drafts} - {e.seq for e in errors})
    payload: dict[str, Any] = {
        "stored": False,
        "id": None,
        "errors": general,
        "operations": invalid,
        ("valid_seqs" if checked else "unchecked_seqs"): others,
        "next": (
            "Nothing was stored. Fix the errors and invalid operations, then call"
            " propose_changes again with all the operations."
        ),
    }
    content, _ = _capped(payload, "operations", lambda _: "fix these and resend to see the rest")
    return ToolOutcome(content=content, summary=f"Proposal not stored: {len(errors)} problems")


# What propose_changes reports of each operation (get_proposal has the rest).
_OUTCOME_KEYS = (
    "seq",
    "status",
    "scope",
    "result_entity_id",
    "reason",
    "blockers",
    "domain_range_mismatch",
    "mapping_in_use",
)
_DRY_RUN_KEYS = (
    "seq",
    "op",
    "kind",
    "scope",
    "auto_apply",
    "stale",
    "blockers",
    "domain_range_mismatch",
    "mapping_in_use",
)


def _outcomes(view: dict[str, Any], keys: Sequence[str]) -> list[dict[str, Any]]:
    """Each operation of a proposal view, by the given keys and its replacement check."""
    return [{k: o[k] for k in (*keys, "replacement_check") if k in o} for o in view["operations"]]


def _stored(proposal: ChangeProposal, view: Optional[dict[str, Any]]) -> ToolOutcome:
    """
    A stored proposal: each operation's status, scope and blockers, and what
    happens next. Without a view (it could not be read), each operation's
    status and scope only, and a note that the details are unavailable.
    """
    counts = _counts(proposal)
    if view is not None:
        operations = _outcomes(view, _OUTCOME_KEYS)
    else:
        operations = [
            {"seq": o.seq, "status": o.status.value, "scope": o.scope.value}
            for o in proposal.operations
        ]
    payload: dict[str, Any] = {
        "stored": True,
        "id": proposal.id,
        "kind": PROPOSAL_KIND,
        "title": proposal.title,
        "taxonomy_id": proposal.taxonomy_id,
        "dataset_id": proposal.dataset_id,
        "status": proposal.status.value,
        "counts": counts,
        "operations": operations,
        "next": _next_step(counts),
    }
    if view is None:
        payload["details_unavailable"] = (
            "The proposal is stored; its blockers and checks could not be read. Do not"
            " propose it again: get_proposal shows them."
        )
    content, _ = _capped(
        payload, "operations", lambda kept: f"get_proposal with offset {kept} shows the rest"
    )
    return ToolOutcome(
        content=content,
        summary=_summary("Proposed", proposal.title, counts),
        entities=(proposal_ref(proposal),),
    )


def _dry_run(view: dict[str, Any], tool: str = "propose_changes") -> ToolOutcome:
    """A dry run: what proposing would do, with nothing stored; `tool` stores it for real."""
    operations = _outcomes(view, _DRY_RUN_KEYS)
    auto = sum(1 for o in operations if o.get("auto_apply"))
    blocked = sum(1 for o in operations if "blockers" in o)
    notes = [
        f"Nothing was stored. Proposed, {auto} would apply at once under the approval"
        f" policy and {len(operations) - auto} would wait for review."
    ]
    if blocked:
        notes.append(f"{blocked} blocked by relationships still using the type.")
    mapped = sum(1 for o in operations if "mapping_in_use" in o)
    if mapped:
        notes.append(
            f"{mapped} would be refused at apply while mapping rules name what they remove"
            " (see mapping_in_use for the order to fix them in)."
        )
    notes.append(f"Call {tool} again without dry_run to store it.")
    payload: dict[str, Any] = {
        "stored": False,
        "dry_run": True,
        "id": None,
        "title": view["title"],
        "taxonomy_id": view["taxonomy_id"],
        "dataset_id": view.get("dataset_id"),
        "operations": operations,
        "next": " ".join(notes),
    }
    note = "the rest validated; split the proposal to see them"
    if len(dumps(payload)) > MAX_PROPOSAL_CHARS:
        payload = _dry_run_digest(payload)
        note = "attention_seqs lists every operation that needs attention"
    content, _ = _capped(payload, "operations", lambda _: note)
    return ToolOutcome(content=content, summary=f"Dry run “{view['title']}”: {auto} would apply")


def _needs_attention(operation: dict[str, Any]) -> bool:
    """
    A dry-run operation that is blocked, stale, a relationship that doesn't
    fit its type, or names a replacement that isn't the same pair of classes or
    that the proposal also deletes.
    """
    check = operation.get("replacement_check") or {}
    flagged = check and (
        check.get("pair") != "same" or check.get("replacement_deleted") or check.get("cycle")
    )
    return bool(
        operation.get("blockers")
        or operation.get("stale")
        or operation.get("domain_range_mismatch")
        or operation.get("mapping_in_use")
        or flagged
    )


def _dry_run_digest(payload: dict[str, Any]) -> dict[str, Any]:
    """
    A dry run too large to list whole: the operations that need attention in
    full, and every other one by seq, split by whether it would auto-apply.
    """
    operations = payload["operations"]
    attention = [o for o in operations if _needs_attention(o)]
    plain = [o for o in operations if not _needs_attention(o)]
    return {
        **payload,
        "operations": attention,
        "attention_seqs": [o["seq"] for o in attention],
        "auto_apply_seqs": [o["seq"] for o in plain if o.get("auto_apply")],
        "review_seqs": [o["seq"] for o in plain if not o.get("auto_apply")],
        "digest": (
            "too many operations to list whole: operations details those blocked, stale,"
            " not fitting their type or with a flagged replacement (attention_seqs lists"
            " them all); the rest validated and are listed by seq"
        ),
    }


def _next_step(counts: dict[str, int]) -> str:
    notes = []
    if counts["applied"]:
        notes.append(f"{counts['applied']} applied under the taxonomy's approval policy.")
    if counts["pending"]:
        notes.append(
            f"{counts['pending']} pending: a person reviews them in Context Studio, and"
            " none of them changes the workspace until accepted. Follow up with get_proposal."
        )
    if counts["failed"]:
        notes.append(f"{counts['failed']} failed to apply; the reason says why.")
    return " ".join(notes)


def _summary(label: str, title: str, counts: dict[str, int]) -> str:
    parts = [f"{n} {status}" for status, n in counts.items() if n]
    return f"{label} “{title}”: {', '.join(parts)}"


class GetProposalTool(_ProposalTool):
    """One proposal with each operation's status and stale flag."""

    name = "get_proposal"
    description = (
        "Get one change proposal by id: its status (open while any operation awaits a"
        " decision, done, reverted, or reversed by a landed reversal proposal) and each"
        " operation's seq, op, kind, target,"
        " fields, status (pending, applied, rejected or failed), scope and stale flag."
        " A stale operation's target changed or is gone since it was proposed: a"
        " reviewer may still apply it, or you can propose the change again against the"
        " current values. A property delete that names its replacement has"
        " replacement_check: its pair is same, reversed or different (the replacement"
        " links a different pair of classes than the deleted type, so it can't take over"
        " its relationships), or missing; replacement_deleted means the proposal deletes"
        " the replacement too (chain follows each delete's replacement; cycle means the"
        " deletes name each other and none survives). A pending relationship-type delete"
        " still in use has blockers, and a relationship create that doesn't fit its"
        " type has domain_range_mismatch, and a delete that a mapping rule names has"
        " mapping_in_use (see propose_changes). Each operation also has its"
        " base (the touched values when proposed; a delete's whole entity), rationale,"
        " notes, evidence (source passages carry source_id, page, start and end) and"
        " probability; no_passage is true on an extraction's operation that cites no"
        " passage in its source. An individual create may list alternatives (near matches: existing"
        " individuals with title and similarity), and matched is true once it was applied as"
        " one of them. A pending or failed individual create also has possible_duplicates:"
        " individuals in its dataset now that it may duplicate (how each matched and where"
        " it came from), evidence for the reviewer, who decides; once decided, applied_fields (a reviewer's edit),"
        " resolution (what happened to a delete's relationships) and reason. Empty"
        " values are left out. A large proposal leaves out base and evidence, keeps"
        " fields, and pages its operations: pass the offset its truncated note gives."
        " When advocates gave opinions, an operation has panel, one line on each"
        " advocate's latest opinion (e.g. 2 support, 1 concern (1 stale)), and the"
        " proposal has panel for opinions on it as a whole; get_opinions has them in full."
        + SPLIT_REASONS_STEP
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {
                "type": "string",
                "description": "Proposal id, or its first 4 or more characters if they are unique",
            },
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Operations to skip, for a proposal too large for one result",
            },
        },
        "required": ["proposal_id"],
    }

    def __init__(
        self,
        service: ProposalService,
        source: ProposalSource,
        panel: Optional[Callable[[str], dict[Optional[int], str]]] = None,
    ) -> None:
        """
        Args:
            panel: Proposal id -> the advocates' panel line per seq (None for
                the whole proposal); without it there are none
        """
        super().__init__(service, source)
        self._panel = panel

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal = self._service.get(required_str(args, "proposal_id"))
        offset = int_arg(args, "offset", 0, 0, len(proposal.operations))
        view = _view(self._service, proposal)
        if self._panel is not None:
            panel = self._panel(proposal.id)
            if None in panel:
                view["panel"] = panel[None]
            for operation in view["operations"]:
                if operation["seq"] in panel:
                    operation["panel"] = panel[operation["seq"]]
        payload: dict[str, Any] = {
            **_proposal_summary(proposal),
            **{k: v for k, v in view.items() if k != "operations"},
            "offset": offset,
            "operations": view["operations"][offset:],
        }
        content = dumps(payload)
        if len(content) > MAX_PROPOSAL_CHARS:
            # The bulky values go first (the review page shows them), then whole operations.
            payload["operations"] = [_without_bulky(o) for o in payload["operations"]]
            payload["fields_omitted"] = (
                f"{' and '.join(BULKY_OPERATION_KEYS)} are left out to fit (the review page"
                " shows them); fields and applied_fields are kept"
            )
            total = len(view["operations"])

            def note(kept: int) -> str:
                return f"pass offset {offset + kept} for the rest"

            content, kept = _capped(payload, "operations", note, total, offset)
            if len(content) > MAX_PROPOSAL_CHARS:
                # One operation's own fields are too large: they go too.
                payload["operations"] = [
                    {k: v for k, v in o.items() if k not in ("fields", "applied_fields")}
                    for o in kept
                ]
                payload["fields_omitted_seqs"] = [o["seq"] for o in kept]
                if offset + len(kept) < total:
                    payload["truncated"] = (
                        f"showing {offset + 1}-{offset + len(kept)} of {total};"
                        f" {note(len(kept))}"
                    )
                content, _ = _capped(payload, "operations", note, total, offset)
        return ToolOutcome(
            content=content,
            summary=_summary("Proposal", proposal.title, payload["counts"]),
            entities=(proposal_ref(proposal),),
        )


def _timestamp(value: datetime) -> str:
    """A timestamp as REST writes it (UTC as Z), so list_proposals and get_proposal agree."""
    return TypeAdapter(datetime).dump_python(value, mode="json")


def _proposal_summary(proposal: ChangeProposal) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "id": proposal.id,
        "kind": PROPOSAL_KIND,
        "title": proposal.title,
        "taxonomy_id": proposal.taxonomy_id,
        "dataset_id": proposal.dataset_id,
        "source": proposal.source.value,
        "created_at": _timestamp(proposal.created_at),
        "status": proposal.status.value,
        "counts": _counts(proposal),
    }
    if proposal.landed is not None:
        summary["landed"] = {
            **{k: v for k, v in proposal.landed.revision.to_dict().items() if v is not None},
            "landed_at": _timestamp(proposal.landed.landed_at),
        }
    return summary


class ListProposalsTool(_ProposalTool):
    """Proposals, newest first."""

    name = "list_proposals"
    description = (
        "List change proposals, newest first, optionally for one taxonomy and with one"
        " status (open: awaiting decisions; done: every operation applied or rejected;"
        " reverted; reversed: undone by a landed reversal proposal) and source (pipeline:"
        " from extract_source and other runs; mcp, chat,"
        " bundle, user). Each has its id, title, source, operation counts by status and,"
        " once its client landed it in the taxonomy's source, landed (repo, commit,"
        " spec_version, landed_at). landed false with status done lists what is still"
        " to land: decided proposals with applied operations not yet landed, never a"
        " re-import (source bundle) or a proposal about a dataset. Done proposals with"
        " applied operations are the"
        " record of what changed in a taxonomy; read one with get_proposal."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "Only proposals about this taxonomy"},
            "status": {"type": "string", "enum": [s.value for s in ProposalStatus]},
            "source": {
                "type": "string",
                "enum": [s.value for s in ProposalSource],
                "description": "Only proposals from this source (pipeline: extraction runs)",
            },
            "landed": {
                "type": "boolean",
                "description": (
                    "Only proposals landed (true) in the source, or (false) with"
                    " something to land that is not landed yet: never a re-import or a"
                    " proposal about a dataset, whatever its status"
                ),
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": MAX_LIMIT,
                "description": f"Maximum results (default {DEFAULT_LIMIT}, max {MAX_LIMIT})",
            },
            "offset": {"type": "integer", "minimum": 0, "description": "Proposals to skip"},
        },
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = optional_str(args, "taxonomy_id")
        status = _status(optional_str(args, "status"))
        source = _source(optional_str(args, "source"))
        limit = int_arg(args, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        offset = int_arg(args, "offset", 0, 0, 1_000_000)
        landed = args.get("landed")
        if landed is not None and not isinstance(landed, bool):
            raise ToolArgumentError("'landed' must be true or false")
        proposals = self._service.list_proposals(
            taxonomy_id=taxonomy_id,
            status=status,
            source=source,
            limit=limit,
            offset=offset,
            landed=landed,
        )
        total = self._service.count_proposals(
            taxonomy_id=taxonomy_id, status=status, source=source, landed=landed
        )
        payload = {
            "items": [_proposal_summary(p) for p in proposals],
            "total": total,
            "offset": offset,
        }
        content, items = _capped(
            payload, "items", lambda kept: f"pass offset {offset + kept} for the rest"
        )
        shown = {item["id"] for item in items}
        return ToolOutcome(
            content=content,
            summary=f"{len(proposals)} of {total} proposals",
            entities=tuple(proposal_ref(p) for p in proposals if p.id in shown),
        )


class MarkProposalLandedTool(_ProposalTool):
    """A client reports that it landed a decided proposal in its source."""

    name = "mark_proposal_landed"
    description = (
        "Record that you landed a decided (done) proposal in the taxonomy's source: the"
        " repository, the commit that holds the change, and the spec version. Call it"
        " from your landing step after writing the proposal's changes into your source;"
        " it changes nothing in the taxonomy. The same revision again changes nothing;"
        " another revision replaces the landing. An open, reverted, withdrawn or reversed"
        " proposal can't be marked landed. list_proposals with status done and landed false lists what is"
        " still to land."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "Proposal id"},
            "repo": {"type": "string", "description": "The source repository"},
            "commit": {"type": "string", "description": "The commit that holds the change"},
            "spec_version": {"type": "string", "description": "The source's version label"},
        },
        "required": ["proposal_id", "commit"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        revision = _revision(
            {k: args.get(k) for k in ("repo", "commit", "spec_version") if args.get(k) is not None},
            "the revision",
        )
        try:
            proposal = self._service.mark_landed(proposal_id, revision)  # type: ignore[arg-type]
        except ChangeProposalStateError as exc:
            return error_outcome(str(exc), "Proposal not marked landed")
        except ValueError as exc:
            raise ToolArgumentError(str(exc)) from None
        return ToolOutcome(
            content=dumps(_proposal_summary(proposal)),
            summary=f"Proposal marked landed: {proposal.title}",
            entities=(proposal_ref(proposal),),
        )


class FlagSchemaChangeTool(_ProposalTool):
    """An agent records that the schema needs to change for a decided operation (#2131)."""

    name = "flag_schema_change"
    description = (
        "Record a review's finding that the schema needs to change for an operation"
        " already decided (applied or rejected): what needs to change, the classes,"
        " predicates or attributes it names, the change it suggests, and how the"
        " element would be typed once it lands (intended_class, a class by name that"
        " may not exist yet). The decision stands: the element stays decided under"
        " today's schema. The finding becomes your claim on the taxonomy (note_source"
        " agent, note_agent the agent you name; see list_claims), linked from the"
        " decision, and write-gold carries it into gold."
        " Flagging the same operation again replaces it. A mistaken flag is closed by"
        " judging its claim 'not a defect', which is kept as the outcome."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "proposal_id": {"type": "string", "description": "The proposal's id"},
            "seq": {"type": "integer", "description": "The decided operation's seq"},
            "text": {"type": "string", "description": "What needs to change, and why"},
            "affected": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Classes, predicates or attributes it names, by id or identifier",
            },
            "proposed_change": {"type": "string", "description": "The change it suggests"},
            "intended_class": {
                "type": "string",
                "description": "How the element would be typed once the change lands",
            },
            "agent": {
                "type": "string",
                "description": (
                    "Who you are (your client's name, e.g. Claude Code): the claim's"
                    " note_agent. Defaults to the connection (mcp)"
                ),
            },
        },
        "required": ["proposal_id", "seq", "text"],
        "additionalProperties": False,
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        proposal_id = required_str(args, "proposal_id")
        seq = args.get("seq")
        if isinstance(seq, bool) or not isinstance(seq, int):
            raise ToolArgumentError("'seq' must be an integer: the decided operation's seq")
        affected = args.get("affected") or []
        if not isinstance(affected, list):
            raise ToolArgumentError("'affected' must be a list of ids or identifiers")
        try:
            change = SchemaChange.from_json(
                {
                    "text": args.get("text"),
                    "affected_ids": affected,
                    "proposed_change": optional_str(args, "proposed_change"),
                    "intended_class": optional_str(args, "intended_class"),
                }
            )
        except ValueError as exc:
            raise ToolArgumentError(str(exc)) from None
        try:
            proposal = self._service.get(proposal_id)
        except ChangeProposalNotFoundError as exc:
            return error_outcome(str(exc), "Proposal not found")
        operation = next((o for o in proposal.operations if o.seq == seq), None)
        if operation is None:
            raise ToolArgumentError(f"proposal {proposal_id} has no operation with seq {seq}")
        try:
            decision = self._service.flag_schema_change(
                proposal_id,
                operation.id,
                change,
                flagged_by=optional_str(args, "agent") or self._source.value,
            )
        except ChangeProposalStateError as exc:
            return error_outcome(str(exc), "Schema change not recorded")
        except ValueError as exc:
            raise ToolArgumentError(str(exc)) from None
        link = (decision.annotations or {}).get(SCHEMA_CHANGE, {})
        return ToolOutcome(
            content=dumps({"proposal_id": proposal.id, "seq": seq, "schema_change": link}),
            summary=f"Schema change recorded on seq {seq} of {proposal.title}",
            entities=(proposal_ref(proposal),),
        )


def _revision(value: Any, name: str) -> Optional[SourceRevision]:
    """A source revision argument ({repo, commit, spec_version}), or None when absent."""
    if value is None:
        return None
    try:
        return SourceRevision.from_dict(value)
    except ValueError as exc:
        raise ToolArgumentError(f"{name}: {exc}") from None


def _status(value: Optional[str]) -> Optional[ProposalStatus]:
    if value is None:
        return None
    try:
        return ProposalStatus(value)
    except ValueError:
        choices = ", ".join(s.value for s in ProposalStatus)
        raise ToolArgumentError(f"'status' must be one of {choices}") from None


def _source(value: Optional[str]) -> Optional[ProposalSource]:
    if value is None:
        return None
    try:
        return ProposalSource(value)
    except ValueError:
        choices = ", ".join(s.value for s in ProposalSource)
        raise ToolArgumentError(f"'source' must be one of {choices}") from None


def build_proposal_tools(
    service: ProposalService,
    source: ProposalSource,
    panel: Optional[Callable[[str], dict[Optional[int], str]]] = None,
) -> list[ToolBase]:
    """
    The proposal tools, in the order offered to the model: propose, then follow.

    Args:
        service: Makes and reads proposals
        source: Recorded on every proposal these tools make (chat or MCP)
        panel: The advocates' panel line per operation, for get_proposal
            (adapters.chat.advocate_tools.PanelSummary)
    """
    return [
        ProposeChangesTool(service, source),
        GetProposalTool(service, source, panel),
        ListProposalsTool(service, source),
    ]
