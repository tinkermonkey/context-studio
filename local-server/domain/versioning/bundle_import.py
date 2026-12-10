"""
Import a bundle as a change proposal: one write path for bundles, agents and people.

The bundle is planned against the workspace (`domain.interchange.bundle`) and the
plan proposed with source=bundle, so an import is reviewable, dry-runnable and
revertible. The taxonomy's approval policy auto-applies what it allows; with
`apply`, every non-breaking operation is applied as well. Breaking operations
(deletes among them) always wait for review.

A bundle that matches the workspace plans nothing, and no proposal is made.
With `review_only` the proposal is kept from the approval policy (a person decides
every operation); it cannot be combined with `apply`.
The source revision a v3 bundle names (`revision`) is recorded on its proposal,
dry runs included; without one the proposal takes the taxonomy's, as any does.
A bundle whose taxonomy does not exist yet has it created first, directly (a
proposal is about an existing taxonomy); reverting the proposal leaves that
empty taxonomy in place. A dry run of such a bundle (#1844) does the same inside
one transaction that is then rolled back, so the whole import, the new taxonomy
included, is validated and nothing is written.

A new import supersedes only what it replaces (#2088). Among the taxonomy's open
proposals from earlier imports of the same bundle source (their source_detail is
"bundle:<source>"), an undecided operation is rejected only when the new plan has
an operation on the same entity: the new proposal repeats it. Every other
operation stays open for its reviewer, so two bundles of one source that cover
different entities (DR posts one per mapping) don't close each other. An import
whose plan is empty means the bundle now matches the workspace, so it rejects
every undecided operation of the same source and dataset: applying one would undo
what the bundle says. A dry run reports what it would supersede, and so does the
answer to a real run. An earlier proposal left with nothing but rejected
operations ends withdrawn, linked to the proposal that replaced it, not done.

An import goes into one dataset of the taxonomy (#1487): the one named, else
the one the bundle names in its `dataset`, else the taxonomy's only one. It
plans only that dataset's individuals, and supersedes only earlier imports into
the same dataset (or ones made before datasets, which named none).
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from domain.interchange.bundle import BundleError, BundlePlan, check_bundle_header, plan_bundle
from domain.versioning.gold import DECIDED_BY_BUNDLE
from domain.versioning.proposals import (
    ChangeProposal,
    ChangeScope,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
    ProposedOperation,
)

if TYPE_CHECKING:
    from domain.mapping.ports import MappingRepository
    from domain.ontology.ports import OntologyRepository
    from domain.ontology.services import OntologyService
    from domain.ports import TransactionScope
    from domain.versioning.proposal_service import ProposalService

# Why a new import rejects what is undecided in an earlier import's open proposal:
# a newer proposal of the same bundle replaces it, or the bundle now matches.
SUPERSEDED_PREFIX = "superseded by bundle proposal "
SUPERSEDED_REASON = SUPERSEDED_PREFIX + "{}"
MATCHED_PREFIX = "superseded: the "
MATCHED_REASON = MATCHED_PREFIX + "{!r} bundle now matches the workspace"
_PAGE = 200


class _RollBackDryRun(Exception):
    """Carries a dry run's result out of the transaction it rolls back."""

    def __init__(self, result: BundleImportResult) -> None:
        super().__init__("dry run: roll back")
        self.result = result


@dataclass(frozen=True)
class Supersession:
    """
    What a bundle import supersedes in one earlier proposal.

    Attributes:
        proposal: The earlier proposal, as it was before the import
        operations: Its undecided operations the import rejects
        closes_all: Whether that leaves it with nothing applied and nothing
            undecided, so it ends withdrawn
    """

    proposal: ChangeProposal
    operations: list[ProposedOperation]
    closes_all: bool


@dataclass
class BundleImportResult:
    """
    What a bundle import planned and proposed.

    Attributes:
        plan: The planned operations and per-kind counts
        proposal: The proposal (unstored on a dry run), or None when the plan is
            empty, or when a dry run would first create the taxonomy and the
            service has no transaction scope to validate it in
        dry_run: Whether nothing was stored
        taxonomy_created: Whether the import created the taxonomy (on a dry run:
            would create it)
        supersedes: The earlier proposals' undecided operations the import
            rejected (on a dry run: would reject)
    """

    plan: BundlePlan
    proposal: ChangeProposal | None
    dry_run: bool
    taxonomy_created: bool
    supersedes: list[Supersession] = field(default_factory=list)


class BundleImportService:
    """Plan a bundle and propose it as one change proposal."""

    def __init__(
        self,
        proposals: ProposalService,
        ontology_service: OntologyService,
        ontology_repo: OntologyRepository,
        mappings: MappingRepository | None = None,
        transaction_scope: TransactionScope | None = None,
    ) -> None:
        """
        Args:
            mappings: Reads the stored mappings, so a bundle's `mappings` are
                planned against them; without it a bundle that carries some is refused
            transaction_scope: Joins every repository write the import makes; a
                dry run of a bundle for a new taxonomy runs the real import in it
                and rolls it back. Without one, that dry run plans the bundle but
                cannot validate the proposal (there is no taxonomy to check it against)
        """
        self._mappings = mappings
        self._scope = transaction_scope
        self._proposals = proposals
        self._ontology = ontology_service
        self._repo = ontology_repo
        # Imports plan against the workspace as it stands: one at a time.
        self._lock = threading.Lock()

    def import_bundle(
        self,
        bundle: dict[str, Any],
        apply: bool = False,
        dry_run: bool = False,
        file_name: str | None = None,
        dataset: str | None = None,
        apply_breaking: bool = False,
        review_only: bool = False,
    ) -> BundleImportResult:
        """
        Plan a bundle and propose the plan.

        Args:
            bundle: The bundle dict
            apply: Also apply every non-breaking operation the policy did not
            dry_run: Plan and validate only; store and change nothing
            file_name: The file the bundle came from, named in the proposal's rationale
            dataset: The dataset (identifier or id) to import the data into; else
                the one the bundle names, else the taxonomy's only one
            apply_breaking: With apply, apply the breaking operations too. Only
                for an import whose taxonomy nothing depends on yet, such as a
                demo dataset loading a taxonomy it creates: a required attribute
                created with its class is scored breaking, though no individual
                can yet be missing it
            review_only: Keep the approval policy off the proposal: a person decides
                every operation. Contradicts `apply`, which decides them

        Returns:
            The plan and the proposal (None when there is nothing to propose)

        Raises:
            BundleError: If the bundle is malformed or conflicts with the workspace,
                or `review_only` is asked together with `apply`
            ProposalValidationError: If the plan does not validate; nothing is stored
        """
        if review_only and apply:
            raise BundleError(
                "review_only and apply contradict each other: a review-only proposal is decided"
                " by a person, apply decides every non-breaking operation; ask for one"
            )
        check_bundle_header(bundle)
        named = dataset or (bundle.get("dataset") or {}).get("identifier")
        with self._lock:
            dataset_id = self._dataset_id(bundle, named, create=not dry_run)
            plan = plan_bundle(self._repo, bundle, dataset_id, self._mappings)
            if dry_run:
                if plan.taxonomy_id is None and self._scope is not None:
                    return self._dry_run_new_taxonomy(bundle, plan, named, file_name, review_only)
                proposal = None
                if plan.taxonomy_id is not None and plan.operations:
                    proposal = self._propose(
                        plan, file_name, dataset_id, dry_run=True, review_only=review_only
                    )
                supersedes = (
                    plan_supersession(
                        self._proposals, plan.taxonomy_id, plan.source, plan.operations, dataset_id
                    )
                    if plan.taxonomy_id is not None
                    else []
                )
                return BundleImportResult(
                    plan, proposal, True, plan.taxonomy_id is None, supersedes
                )

            created_taxonomy_id = None
            if plan.taxonomy_id is None:
                spec = plan.taxonomy
                created_taxonomy_id = self._ontology.create_taxonomy(
                    title=spec["title"],
                    description=spec.get("description"),
                    identifier=spec["identifier"],
                    vision=spec.get("vision"),
                ).id
            try:
                if created_taxonomy_id is not None:
                    dataset_id = self._dataset_id(bundle, named, create=True)
                    plan = plan_bundle(self._repo, bundle, dataset_id, self._mappings)
                proposal = (
                    self._propose(plan, file_name, dataset_id, review_only=review_only)
                    if plan.operations
                    else None
                )
            except Exception:
                # Whatever went wrong, a first import leaves no empty taxonomy behind.
                if created_taxonomy_id is not None:
                    self._ontology.delete_taxonomy(created_taxonomy_id)
                raise
            # Even an empty plan supersedes: older proposals would undo the bundle.
            supersedes = supersede_earlier_imports(
                self._proposals,
                plan.taxonomy_id,  # type: ignore[arg-type]
                plan.source,
                proposal,
                dataset_id=(proposal.dataset_id if proposal is not None else None) or dataset_id,
            )
            if proposal is not None and apply:
                chosen = [
                    o.id
                    for o in proposal.pending
                    if apply_breaking or o.scope is not ChangeScope.BREAKING
                ]
                if chosen:
                    proposal = self._proposals.apply(
                        proposal.id, chosen, decided_by=DECIDED_BY_BUNDLE
                    )
            return BundleImportResult(
                plan, proposal, False, created_taxonomy_id is not None, supersedes
            )

    def _dry_run_new_taxonomy(
        self,
        bundle: dict[str, Any],
        planned: BundlePlan,
        named: str | None,
        file_name: str | None,
        review_only: bool = False,
    ) -> BundleImportResult:
        """
        A dry run of a bundle whose taxonomy doesn't exist: create the taxonomy
        and its dataset, plan and validate the proposal against them, then roll
        everything back. The result's plan and proposal name the taxonomy id the
        rolled-back import made, which no longer exists.
        """
        assert self._scope is not None
        try:
            with self._scope.atomic():
                spec = planned.taxonomy
                self._ontology.create_taxonomy(
                    title=spec["title"],
                    description=spec.get("description"),
                    identifier=spec["identifier"],
                    vision=spec.get("vision"),
                )
                dataset_id = self._dataset_id(bundle, named, create=True)
                plan = plan_bundle(self._repo, bundle, dataset_id, self._mappings)
                proposal = (
                    self._propose(
                        plan, file_name, dataset_id, dry_run=True, review_only=review_only
                    )
                    if plan.operations
                    else None
                )
                raise _RollBackDryRun(BundleImportResult(plan, proposal, True, True))
        except _RollBackDryRun as done:
            return done.result

    def _dataset_id(self, bundle: dict[str, Any], named: str | None, create: bool) -> str | None:
        """
        The id of the dataset the import goes into: the one named (identifier or
        id) in the bundle's taxonomy, else its only one; None when the taxonomy
        doesn't exist yet, or names none and has none or several. With `create`,
        a dataset named for a taxonomy that has none yet is made.

        Raises:
            BundleError: If the taxonomy has datasets but not the one named
        """
        taxonomy = self._repo.get_by_identifier(str(bundle["taxonomy"].get("identifier")))
        if taxonomy is None:
            return None
        datasets = self._ontology.list_datasets(taxonomy.id)
        if named is None:
            return datasets[0].id if len(datasets) == 1 else None
        found = next((d for d in datasets if named in (d.id, d.identifier)), None)
        if found is not None:
            return found.id
        if not datasets:
            if not create:
                return None  # a dry run: the real import makes it
            title = (bundle.get("dataset") or {}).get("title") or named
            return self._ontology.create_dataset(taxonomy.id, named, title).id
        listed = ", ".join(d.identifier for d in datasets) or "none"
        raise BundleError(f"No dataset {named!r} in taxonomy {taxonomy.title!r} (it has: {listed})")

    def _propose(
        self,
        plan: BundlePlan,
        file_name: str | None,
        dataset_id: str | None = None,
        dry_run: bool = False,
        review_only: bool = False,
    ) -> ChangeProposal:
        counts = ", ".join(
            f"{kind}: {c.created} created, {c.updated} updated, {c.deleted} deleted"
            for kind, c in plan.counts.items()
            if c.created or c.updated or c.deleted
        )
        origin = f" from {file_name}" if file_name else ""
        return self._proposals.propose(
            plan.taxonomy_id,  # type: ignore[arg-type]
            f"Import bundle {plan.source}: {plan.taxonomy['title']}",
            plan.operations,
            ProposalSource.BUNDLE,
            rationale=f"Make the workspace match the {plan.source!r} bundle{origin} ({counts}).",
            source_detail=bundle_source_detail(plan.source),
            dry_run=dry_run,
            dataset_id=dataset_id,
            source_revision=plan.revision,
            review_only=review_only,
        )


def plan_supersession(
    proposals: ProposalService,
    taxonomy_id: str,
    source: str,
    operations: Sequence[Any],
    dataset_id: str | None = None,
    exclude_id: str | None = None,
) -> list[Supersession]:
    """
    What a new import of this source would supersede (see the module docstring):
    the undecided operations of the taxonomy's open proposals from earlier
    imports of the same source that the new `operations` repeat, or all of them
    when there are none. Other bundle-source proposals are left, and so is an
    import into another dataset (one made before datasets named none is not).
    An operation is repeated when the new plan has one on the same entity; a
    create that another undecided operation of its proposal points at ("$ref")
    takes that operation with it, which could not apply without it.
    """
    detail = bundle_source_detail(source)
    replaced = {key for o in operations for key in _entity_keys(o)}
    result = []
    for other in _open_bundle_proposals(proposals, taxonomy_id):
        if other.source_detail != detail or not other.pending or other.id == exclude_id:
            continue
        # Another dataset's import is left alone (one made before datasets named none).
        if other.dataset_id is not None and other.dataset_id != dataset_id:
            continue
        chosen = [
            o
            for o in other.pending
            if not operations or any(key in replaced for key in _entity_keys(o))
        ]
        refs = {f"${o.ref}" for o in chosen if o.ref}
        chosen += [
            o for o in other.pending if o not in chosen and refs.intersection(_pointed_at(o.fields))
        ]
        if chosen:
            result.append(
                Supersession(other, chosen, closes_all=_closes_all(other, {o.id for o in chosen}))
            )
    return result


def supersede_earlier_imports(
    proposals: ProposalService,
    taxonomy_id: str,
    source: str,
    proposal: ChangeProposal | None,
    dataset_id: str | None = None,
) -> list[Supersession]:
    """
    Reject what the new import replaces in the taxonomy's open proposals from
    earlier imports of the same source (`plan_supersession` says which), and
    return it. With no new proposal the source matches the workspace, so every
    undecided operation of the same source goes. Nobody judged these
    operations: no decision is recorded. An earlier proposal left with nothing
    but rejected operations is withdrawn, linked to the new one when there is one.
    """
    found = plan_supersession(
        proposals,
        taxonomy_id,
        source,
        proposal.operations if proposal is not None else [],
        dataset_id,
        exclude_id=proposal.id if proposal is not None else None,
    )
    reason = (
        SUPERSEDED_REASON.format(proposal.id)
        if proposal is not None
        else MATCHED_REASON.format(source)
    )
    for superseded in found:
        proposals.reject(
            superseded.proposal.id,
            [o.id for o in superseded.operations],
            note=reason,
            decided_by=None,
        )
        if superseded.closes_all:
            proposals.close_superseded(
                superseded.proposal.id, proposal.id if proposal is not None else None
            )
    return found


def _open_bundle_proposals(proposals: ProposalService, taxonomy_id: str) -> list[ChangeProposal]:
    offset = 0
    found: list[ChangeProposal] = []
    while True:
        page = proposals.list_proposals(
            taxonomy_id=taxonomy_id,
            status=ProposalStatus.OPEN,
            source=ProposalSource.BUNDLE,
            limit=_PAGE,
            offset=offset,
        )
        found += page
        if len(page) < _PAGE:
            return found
        offset += _PAGE


def _entity_keys(operation: Any) -> set[tuple[str, str]]:
    """The entity an operation is on: its kind and its target, or the ref it gives a create."""
    kind = getattr(operation.kind, "value", operation.kind)
    if operation.target_id:
        return {(kind, str(operation.target_id))}
    return {(kind, f"${operation.ref}")} if operation.ref else set()


def _pointed_at(value: Any) -> set[str]:
    """Every string in a fields value (a "$ref" among them)."""
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        return {s for v in value.values() for s in _pointed_at(v)}
    if isinstance(value, (list, tuple)):
        return {s for v in value for s in _pointed_at(v)}
    return set()


def _closes_all(proposal: ChangeProposal, closing: set[str]) -> bool:
    """Whether rejecting these leaves the proposal with every operation rejected."""
    return all(o.id in closing or o.status is OperationStatus.REJECTED for o in proposal.operations)


def bundle_source_detail(source: str) -> str:
    """The source_detail an import of a bundle from this source records on its proposal."""
    return f"bundle:{source}"
