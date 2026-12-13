"""
Integration tests for SQLiteClaimRepository (#1518) on real SQLite with foreign
keys enforced; the in-memory fake must behave the same.
"""

import tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import (
    Base,
    ClaimNoteRecord,
    ClaimRecord,
    ClaimVerdictRecord,
)
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from domain.ontology.entities import Taxonomy
from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimState,
    ClaimStateFilter,
    ClaimTriage,
    ClaimVerdict,
    ClaimVerdictEntry,
    NoteSource,
    Validity,
)
from tests.fakes.fake_claim_repository import FakeClaimRepository

TAXONOMY = "tax-1"
WHEN = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


@pytest.fixture()
def ontology_repo(session_factory):
    repo = SQLiteOntologyRepository(session_factory=session_factory)
    repo.save_taxonomy(Taxonomy(id=TAXONOMY, identifier="dr", title="DR"))
    return repo


@pytest.fixture(params=["sqlite", "fake"])
def repo(request, session_factory, ontology_repo):
    if request.param == "sqlite":
        return SQLiteClaimRepository(session_factory)
    return FakeClaimRepository()


def claim(key, text="Attribute x should be required", note_ref="note-1", **kwargs):
    return Claim(
        taxonomy_id=TAXONOMY,
        key=key,
        text=text,
        note_ref=note_ref,
        note_source="maintainer",
        **kwargs,
    )


def triage(validity=Validity.REAL_DEFECT):
    return ClaimTriage(
        validity=validity,
        model="clef",
        validity_probabilities={validity.value: 0.8},
        category="attribute_typing",
        severity=2,
        fix_scope=1,
        addressed_by_proposal=0.1,
        cost_usd=0.001,
        latency_ms=120.0,
        triaged_at=WHEN,
    )


def verdict():
    return ClaimVerdict(
        validity=Validity.WORKS_AS_DESIGNED,
        adjudicated_by="user",
        rationale="The layer intends it",
        severity=0,
        fix_scope=0,
        adjudicated_at=WHEN,
    )


def test_upsert_stores_and_returns_claims_in_order(repo):
    stored = repo.upsert(
        [
            claim("note-1#2", affected_ids=["c1", "c2"], unresolved_refs=["x.y"]),
            claim("note-1#1", subject_id="c1", note_text="Full note", proposed_change="Require x"),
        ]
    )

    assert [c.key for c in stored] == ["note-1#2", "note-1#1"]
    assert repo.get(stored[0].id) == stored[0]
    assert stored[0].affected_ids == ["c1", "c2"]
    assert stored[0].unresolved_refs == ["x.y"]
    assert stored[1].note_text == "Full note"
    assert stored[1].created_at.tzinfo is not None


def test_resubmitting_a_key_replaces_it_and_keeps_answers_for_the_same_text(repo):
    first = repo.upsert([claim("note-1#1")])[0]
    repo.save_triage(first.id, triage())
    repo.set_verdict(first.id, verdict())

    same = repo.upsert([claim("note-1#1", category_hint="attribute_typing")])[0]
    assert same.id == first.id
    assert same.created_at == first.created_at
    assert same.category_hint == "attribute_typing"
    assert same.triage == triage()
    assert same.verdict == verdict()


def test_rewording_an_answered_claim_supersedes_it_and_keeps_its_answers(repo):
    first = repo.upsert([claim("note-1#1")])[0]
    repo.save_triage(first.id, triage())
    repo.set_verdict(first.id, verdict())

    reworded = repo.upsert(
        [claim("note-1#1", text="Attribute x is optional by mistake", source_run_id="run-2")]
    )[0]

    assert reworded.id != first.id and reworded.key == first.key
    assert (reworded.triage, reworded.verdict, reworded.state) == (None, None, ClaimState.OPEN)
    old = repo.get(first.id)
    assert old.state is ClaimState.SUPERSEDED and old.superseded_by == "run-2"
    assert (old.triage, old.verdict) == (triage(), verdict())
    assert [c.id for c in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY))] == [reworded.id]


def test_rewording_an_unanswered_claim_rewrites_it_in_place(repo):
    first = repo.upsert([claim("note-1#1")])[0]

    reworded = repo.upsert([claim("note-1#1", text="Attribute x is optional by mistake")])[0]

    assert reworded.id == first.id and reworded.text == "Attribute x is optional by mistake"
    assert repo.count_claims(ClaimFilter(taxonomy_id=TAXONOMY, states=tuple(ClaimState))) == 1


def test_triage_and_verdict_round_trip(repo):
    stored = repo.upsert([claim("note-1#1")])[0]

    repo.save_triage(stored.id, triage())
    repo.set_verdict(stored.id, verdict())
    got = repo.get(stored.id)
    assert got.triage == triage()
    assert got.verdict == verdict()

    repo.clear_verdict(stored.id, "ada")
    assert repo.get(stored.id).verdict is None


def test_every_verdict_and_clearing_is_kept_oldest_first(repo):
    stored = repo.upsert([claim("note-1#1")])[0]
    other = ClaimVerdict(validity=Validity.REAL_DEFECT, adjudicated_by="ada", adjudicated_at=WHEN)

    repo.set_verdict(stored.id, verdict())
    repo.set_verdict(stored.id, other)
    repo.clear_verdict(stored.id, "bo")
    repo.clear_verdict(stored.id, "bo")  # nothing to clear: not a history line

    got = repo.get(stored.id)
    assert got.verdict is None
    assert [(e.validity, e.adjudicated_by) for e in got.verdict_history] == [
        (Validity.WORKS_AS_DESIGNED, "user"),
        (Validity.REAL_DEFECT, "ada"),
        (None, "bo"),
    ]
    assert got.verdict_history[0].rationale == "The layer intends it"
    assert got.verdict_history[0].adjudicated_at == WHEN


def test_filters(repo):
    a, b, c = repo.upsert(
        [
            claim("n1#1", subject_id="c1"),
            claim("n1#2", subject_id="c2"),
            claim("n2#1", note_ref="n2", subject_id="c1"),
        ]
    )
    repo.save_triage(a.id, triage(Validity.REAL_DEFECT))
    repo.save_triage(b.id, triage(Validity.OUT_OF_SCOPE))
    repo.set_verdict(b.id, verdict())

    def keys(**kwargs):
        return [x.key for x in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY, **kwargs))]

    assert keys() == ["n1#1", "n1#2", "n2#1"]
    assert keys(subject_id="c1") == ["n1#1", "n2#1"]
    assert keys(note_ref="n2") == ["n2#1"]
    assert keys(triaged=True) == ["n1#1", "n1#2"]
    assert keys(triaged=False) == ["n2#1"]
    assert keys(has_verdict=True) == ["n1#2"]
    assert keys(has_verdict=False) == ["n1#1", "n2#1"]
    assert keys(validity=Validity.OUT_OF_SCOPE) == ["n1#2"]
    assert keys(keys=("n2#1", "n1#1")) == ["n1#1", "n2#1"]
    assert repo.count_claims(ClaimFilter(taxonomy_id=TAXONOMY, triaged=True)) == 2
    assert repo.count_claims(ClaimFilter(taxonomy_id="other")) == 0
    page = repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY), limit=1, offset=1)
    assert [x.key for x in page] == ["n1#2"]


def test_retire_for_note_deletes_what_was_never_answered(repo):
    repo.upsert(
        [claim("n1#1", note_ref="n1"), claim("n1#2", note_ref="n1"), claim("n2#1", note_ref="n2")]
    )

    retired = repo.retire_for_note(TAXONOMY, "n1")
    assert (retired.deleted, retired.superseded) == (2, 0)
    assert repo.retire_for_note("other", "n2").deleted == 0
    assert [c.key for c in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY))] == ["n2#1"]


def test_retire_for_note_keeps_the_keys_asked_for(repo):
    repo.upsert(
        [
            claim("n1#1", note_ref="n1"),
            claim("n1#2", note_ref="n1"),
            claim("n1#3", note_ref="n1"),
            claim("n2#1", note_ref="n2"),
        ]
    )

    assert repo.retire_for_note(TAXONOMY, "n1", keep_keys=("n1#1", "n2#1")).deleted == 2
    assert [c.key for c in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY))] == [
        "n1#1",
        "n2#1",
    ]


def test_retire_for_note_supersedes_what_was_answered(repo):
    a, b, c = repo.upsert([claim(f"n1#{n}", note_ref="n1") for n in (1, 2, 3)])
    repo.save_triage(b.id, triage())
    repo.set_verdict(c.id, verdict())

    retired = repo.retire_for_note(TAXONOMY, "n1", keep_keys=("n1#1",), superseded_by="run-9")

    assert (retired.deleted, retired.superseded) == (0, 2)
    assert [x.key for x in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY))] == ["n1#1"]
    everything = ClaimFilter(taxonomy_id=TAXONOMY, states=ClaimStateFilter.ALL.states())
    got = {x.key: x for x in repo.list_claims(everything)}
    assert sorted(got) == ["n1#1", "n1#2", "n1#3"]
    assert got["n1#3"].state is ClaimState.SUPERSEDED
    assert got["n1#3"].superseded_by == "run-9" and got["n1#3"].superseded_at is not None
    assert got["n1#3"].verdict == verdict()
    only = ClaimFilter(taxonomy_id=TAXONOMY, states=(ClaimState.SUPERSEDED,))
    assert [x.key for x in repo.list_claims(only)] == ["n1#2", "n1#3"]
    # Retiring again touches only current claims
    assert repo.retire_for_note(TAXONOMY, "n1").deleted == 1


def test_a_note_is_stored_once(repo):
    repo.upsert(
        [
            claim("n1#1", note_ref="n1", note_text="The whole note"),
            claim("n1#2", note_ref="n1", note_text="The whole note"),
            claim("n2#1", note_ref="n2"),
        ]
    )
    repo.upsert([claim("n1#3", note_ref="n1", note_text="The note, reworded")])

    got = {c.key: c.note_text for c in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY))}
    assert got == {
        "n1#1": "The note, reworded",
        "n1#2": "The note, reworded",
        "n1#3": "The note, reworded",
        "n2#1": None,
    }


def test_an_agents_note_is_stored_once_with_its_agent_and_listed_apart(repo):
    repo.upsert(
        [
            claim("n1#1", note_ref="n1"),
            Claim(
                taxonomy_id=TAXONOMY,
                key="a1#1",
                text="Seems off",
                note_ref="a1",
                note_source=NoteSource.AGENT,
                note_agent="Newcomer v2",
            ),
            Claim(
                taxonomy_id=TAXONOMY,
                key="a1#2",
                text="Also off",
                note_ref="a1",
                note_source=NoteSource.AGENT,
                note_agent="Newcomer v2",
            ),
        ]
    )

    agents = repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY, note_sources=(NoteSource.AGENT,)))
    people = repo.list_claims(
        ClaimFilter(taxonomy_id=TAXONOMY, note_sources=(NoteSource.MAINTAINER, NoteSource.REVIEWER))
    )
    assert [(c.key, c.note_source, c.note_agent) for c in agents] == [
        ("a1#1", NoteSource.AGENT, "Newcomer v2"),
        ("a1#2", NoteSource.AGENT, "Newcomer v2"),
    ]
    assert [(c.key, c.note_agent) for c in people] == [("n1#1", None)]
    assert repo.count_claims(ClaimFilter(taxonomy_id=TAXONOMY)) == 3
    # A later claim of the note that names another agent renames the note, for every claim
    repo.upsert(
        [
            Claim(
                taxonomy_id=TAXONOMY,
                key="a1#3",
                text="Third",
                note_ref="a1",
                note_source=NoteSource.AGENT,
                note_agent="Newcomer v3",
            )
        ]
    )
    renamed = repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY, note_ref="a1"))
    assert {c.note_agent for c in renamed} == {"Newcomer v3"}


def test_the_states_filter(repo):
    a, b, c, d, e = repo.upsert([claim(f"n#{n}") for n in range(1, 6)])
    repo.save_triage(b.id, triage())
    repo.set_verdict(c.id, ClaimVerdict(validity=Validity.REAL_DEFECT, adjudicated_by="u"))
    repo.set_verdict(d.id, verdict())
    repo.retire_for_note(TAXONOMY, "note-1", keep_keys=("n#1", "n#2", "n#3", "n#4"))

    def keys(*states):
        return [x.key for x in repo.list_claims(ClaimFilter(taxonomy_id=TAXONOMY, states=states))]

    assert keys(ClaimState.OPEN) == ["n#1"]
    assert keys(ClaimState.TRIAGED) == ["n#2"]
    assert keys(ClaimState.JUDGED) == ["n#3"]
    assert keys(ClaimState.NOT_A_DEFECT) == ["n#4"]
    assert keys(ClaimState.OPEN, ClaimState.JUDGED) == ["n#1", "n#3"]
    assert keys(ClaimState.SUPERSEDED) == []  # n#5 was never answered, so it was deleted
    assert repo.count_claims(ClaimFilter(taxonomy_id=TAXONOMY, states=(ClaimState.OPEN,))) == 1


def test_claims_go_with_their_taxonomy(session_factory, ontology_repo):
    repo = SQLiteClaimRepository(session_factory)
    repo.upsert([claim("note-1#1")])

    ontology_repo.delete_taxonomy(TAXONOMY)

    with session_factory() as session:
        assert session.query(ClaimRecord).count() == 0
        assert session.query(ClaimNoteRecord).count() == 0


def test_untriaged_claims_store_sql_null(session_factory, ontology_repo):
    """Not JSON 'null': the untriaged and has-verdict filters depend on it."""
    SQLiteClaimRepository(session_factory).upsert([claim("note-1#1")])

    with session_factory() as session:
        row = session.query(ClaimRecord).one()
        assert session.execute(
            ClaimRecord.__table__.select().where(ClaimRecord.triage.is_(None))
        ).first()
        assert row.verdict is None


def test_a_note_is_one_row_and_its_verdicts_go_with_the_claim(session_factory, ontology_repo):
    repo = SQLiteClaimRepository(session_factory)
    a, b = repo.upsert([claim("n#1", note_text="Same note"), claim("n#2", note_text="Same note")])
    repo.set_verdict(a.id, verdict())
    repo.clear_verdict(a.id, "user")

    with session_factory() as session:
        assert session.query(ClaimNoteRecord).count() == 1
        assert session.query(ClaimVerdictRecord).count() == 2
        assert session.query(ClaimRecord).count() == 2
    repo.retire_for_note(TAXONOMY, "note-1", keep_keys=("n#2",))
    with session_factory() as session:
        # a was judged once, though its verdict is cleared: superseded, its history stays
        assert session.query(ClaimVerdictRecord).count() == 2


def test_a_superseded_claim_is_stored_as_it_was_with_its_history(repo, ontology_repo):
    verdict = ClaimVerdict(
        validity=Validity.REAL_DEFECT, adjudicated_by="user", adjudicated_at=WHEN
    )
    history = [
        ClaimVerdictEntry(
            validity=Validity.REAL_DEFECT, adjudicated_by="user", adjudicated_at=WHEN
        ),
        ClaimVerdictEntry(validity=None, adjudicated_by="user", adjudicated_at=WHEN),
        ClaimVerdictEntry(
            validity=Validity.REAL_DEFECT, adjudicated_by="user", adjudicated_at=WHEN
        ),
    ]
    old = Claim(
        taxonomy_id=TAXONOMY,
        key="n1#1",
        text="Old",
        note_ref="n1",
        note_source=NoteSource.MAINTAINER,
        verdict=verdict,
        verdict_history=history,
        superseded_at=WHEN,
        superseded_by="run-1",
    )
    current = replace(old, text="New", verdict=None, verdict_history=[], superseded_at=None)

    first = repo.upsert([old, current])
    again = repo.upsert([old, current])

    assert [c.state for c in first] == [ClaimState.SUPERSEDED, ClaimState.OPEN]
    assert first[0].superseded_by == "run-1"
    assert [(e.validity, e.adjudicated_at) for e in first[0].verdict_history] == [
        (e.validity, WHEN) for e in history
    ]
    assert [c.id for c in again] == [c.id for c in first]
    everything = ClaimFilter(taxonomy_id=TAXONOMY, states=ClaimStateFilter.ALL.states())
    assert repo.count_claims(everything) == 2
