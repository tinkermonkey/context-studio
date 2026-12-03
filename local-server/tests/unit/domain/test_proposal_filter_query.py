"""ProposalFilter.query (#1800): words in the title and rationale, or an id's start."""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from datetime import datetime, timezone

import pytest

from domain.versioning.proposals import (
    ChangeProposal,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalFilter,
    ProposalSource,
    ProposedOperation,
    id_prefix_of,
)


def _proposal(
    title="Add terms", rationale=None, proposal_id="e03c9c04-1111-2222-3333-444455556666"
):
    return ChangeProposal(
        id=proposal_id,
        taxonomy_id="t",
        title=title,
        rationale=rationale,
        source=ProposalSource.USER,
        created_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
    )


@pytest.mark.parametrize(
    "text, expected",
    [
        ("e03c9c04", "e03c9c04"),
        ("  E03C9C04 ", "e03c9c04"),
        ("e03c-9c04", "e03c-9c04"),
        ("e03", None),
        ("---", None),
        ("glossary", None),
        ("e03c9c0g", None),
    ],
)
def test_id_prefix_of(text, expected):
    assert id_prefix_of(text) == expected


def test_every_word_must_be_in_the_title_or_rationale():
    proposal = _proposal("Add Glossary terms", "for the house")

    assert ProposalFilter(query="glossary house").matches(proposal)
    assert not ProposalFilter(query="glossary garden").matches(proposal)


def test_an_id_start_matches_and_a_later_part_does_not():
    proposal = _proposal()

    assert ProposalFilter(query="e03c9c04").matches(proposal)
    assert not ProposalFilter(query="9c04").matches(proposal)


def test_no_query_matches_everything():
    assert ProposalFilter(query="").matches(_proposal())
    assert ProposalFilter().matches(_proposal())


def _with_operation(target_id, status):
    proposal = _proposal()
    proposal.operations = [
        ProposedOperation(
            id="op-1",
            seq=1,
            op=OperationType.DELETE,
            kind=OperationKind.CLASS,
            target_id=target_id,
            status=status,
        )
    ]
    return proposal


@pytest.mark.parametrize(
    "status, expected",
    [
        (OperationStatus.PENDING, True),
        (OperationStatus.FAILED, True),
        (OperationStatus.APPLIED, False),
        (OperationStatus.REJECTED, False),
        (OperationStatus.WITHDRAWN, False),
    ],
)
def test_target_ids_match_only_an_undecided_operation_on_one(status, expected):
    """#1868: only proposals with a pending or failed operation on one of the entities."""
    proposal = _with_operation("class-1", status)
    assert ProposalFilter(target_ids=frozenset({"class-1", "x"})).matches(proposal) is expected
    assert ProposalFilter(target_ids=frozenset({"other"})).matches(proposal) is False
    assert ProposalFilter(target_ids=frozenset()).matches(proposal) is False
    assert ProposalFilter().matches(proposal) is True
