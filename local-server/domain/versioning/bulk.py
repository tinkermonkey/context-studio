"""
Bulk filters in a proposal (#1468): "delete every individual of class X" and
"move every individual of class X to Y", written as one filter and expanded
into the ordinary operations they stand for when the proposal is written. The
set is frozen then: what changes afterwards fails as stale, as for any
operation. Pure functions over what the service looked up.
"""

from collections.abc import Sequence
from typing import Any

from domain.ontology.entities import Individual
from domain.versioning.proposals import (
    MAX_OPERATIONS,
    BulkAction,
    BulkDraft,
    OperationDraft,
    OperationKind,
    OperationType,
)

# Where the ops of a larger pass go instead
BUNDLE_IMPORT = "the taxonomy's bundle (export it, edit it, import it)"


class BulkError(Exception):
    """A bulk filter that can't be expanded, with the code the proposer gets."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def checked_action(draft: BulkDraft) -> BulkAction:
    """The filter's action, after the checks that need no lookup."""
    try:
        action = BulkAction(draft.op)
    except ValueError:
        raise BulkError(
            "invalid", f"bulk op must be one of {[a.value for a in BulkAction]}, not {draft.op!r}"
        ) from None
    if not isinstance(draft.class_id, str) or not draft.class_id:
        raise BulkError("invalid", "A bulk filter needs a class_id")
    if draft.rationale is not None and not isinstance(draft.rationale, str):
        raise BulkError("invalid", "A bulk filter's rationale must be text")
    if action is BulkAction.MOVE:
        if not isinstance(draft.to_class_id, str) or not draft.to_class_id:
            raise BulkError("invalid", "A bulk move needs to_class_id: the class they move to")
        if draft.to_class_id == draft.class_id:
            raise BulkError("invalid", "A bulk move to the class they are in changes nothing")
    elif draft.to_class_id is not None:
        raise BulkError("invalid", "A bulk delete takes no to_class_id")
    return action


def filter_of(draft: BulkDraft, dataset_id: str | None) -> dict[str, Any]:
    """The filter as each operation it expands into records it."""
    return {
        "op": BulkAction(draft.op).value,
        "class_id": draft.class_id,
        "to_class_id": draft.to_class_id,
        "dataset_id": dataset_id,
    }


def expand(
    draft: BulkDraft,
    members: Sequence[Individual],
    dataset_id: str | None,
    first_seq: int,
    class_title: str,
    to_class_title: str | None = None,
) -> list[OperationDraft]:
    """
    The operations a filter stands for, numbered from first_seq, in title order.

    Args:
        draft: The filter (already checked: see checked_action)
        members: The direct members of its class in the dataset, as they are now
        dataset_id: The dataset they are in (recorded in the filter)
        first_seq: The seq of the first operation
        class_title: The class's title, for the default rationale
        to_class_title: The class a move goes to, for the default rationale

    Raises:
        BulkError: bulk_empty when nothing matches
    """
    if not members:
        raise BulkError(
            "bulk_empty", f"No individual is a direct member of class {class_title} to match"
        )
    action = BulkAction(draft.op)
    bulk = filter_of(draft, dataset_id)
    rationale = draft.rationale or (
        f"Delete every individual of {class_title}"
        if action is BulkAction.DELETE
        else f"Move every individual of {class_title} to {to_class_title}"
    )
    drafts: list[OperationDraft] = []
    for seq, individual in enumerate(
        sorted(members, key=lambda i: (i.title.casefold(), i.id)), start=first_seq
    ):
        if action is BulkAction.DELETE:
            drafts.append(
                OperationDraft(
                    seq=seq,
                    op=OperationType.DELETE,
                    kind=OperationKind.INDIVIDUAL,
                    target_id=individual.id,
                    rationale=rationale,
                    bulk=bulk,
                )
            )
            continue
        swapped: list[str] = []
        for class_id in individual.class_ids:
            replacement = draft.to_class_id if class_id == draft.class_id else class_id
            if replacement not in swapped:
                swapped.append(str(replacement))
        drafts.append(
            OperationDraft(
                seq=seq,
                op=OperationType.UPDATE,
                kind=OperationKind.INDIVIDUAL,
                target_id=individual.id,
                fields={"class_ids": swapped},
                rationale=rationale,
                bulk=bulk,
            )
        )
    return drafts


def too_many(total: int) -> BulkError:
    """The error for a proposal over the cap once its filters are expanded."""
    return BulkError(
        "too_many_operations",
        f"With its bulk filters expanded the proposal has {total} operations; at most"
        f" {MAX_OPERATIONS}. For a larger pass use {BUNDLE_IMPORT}:"
        " GET /api/v1/interchange/bundles/{taxonomy_id}, then POST /api/v1/interchange/bundles",
    )
