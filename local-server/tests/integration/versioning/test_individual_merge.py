"""
Integration tests (#2068) over real SQLite, wired as in app.py: a proposal that
merges individuals into one, how it moves their relationships, sources, labels
and references, that reverting it restores everything, and that pending
operations of other proposals that name a merged individual land on its survivor.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.entity_source_repo import SQLiteEntitySourceRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.ontology.services import OntologyService
from domain.ontology.value_objects import DataPropertyValue, ExternalReference
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, OperationKind as K
from domain.versioning.proposals import OperationStatus, ProposalSource, ProposalStatus
from domain.versioning.proposals import OperationType as T
from domain.versioning.provenance import EntitySource
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder
from tests.utils.reverted_proposals import revert


@pytest.fixture()
def factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield SharedSessionFactory(sessionmaker(bind=engine))
        engine.dispose()


@pytest.fixture()
def parts(factory):
    repo = SQLiteOntologyRepository(session_factory=factory)
    change_repo = SQLiteChangeRepository(session_factory=factory)
    publisher = InProcessEventPublisher()
    wire_change_recorder(publisher, change_repo)
    scope = SqliteTransactionScope(factory)
    ontology = OntologyService(repo, FakeEmbeddingService(), publisher, transaction_scope=scope)
    sources = SQLiteEntitySourceRepository(factory)
    service = ProposalService(
        SQLiteChangeProposalRepository(factory),
        ontology,
        repo,
        RevertService(change_repo=change_repo, ontology_repo=repo, transaction_scope=scope),
        transaction_scope=scope,
        entity_sources=sources,
        changes=change_repo,
    )
    return ontology, repo, service, sources


@pytest.fixture()
def world(parts):
    """
    A survivor (Mastodon), its duplicate (Mastodon server) and others, with
    relationships that repoint, fold and become self-loops when they merge.
    """
    ontology, repo, service, sources = parts
    taxonomy = ontology.create_taxonomy(title="Fediverse")
    scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Things")
    thing = ontology.create_class(scheme.id, "Thing")
    uses = ontology.create_property_definition("uses", "uses")
    hosts = ontology.create_property_definition("hosts", "hosts")
    survivor = ontology.create_individual(
        thing.id,
        "Mastodon",
        external_references=[ExternalReference("wikidata", "Q1")],
    )
    twin = ontology.create_individual(
        thing.id,
        "Mastodon server",
        external_references=[
            ExternalReference("wikidata", "Q1"),
            ExternalReference("homepage", "joinmastodon.org"),
        ],
    )
    ontology.update_individual(twin.id, alternative_labels=["Mastodon instance"])
    rust = ontology.create_individual(thing.id, "Rust")
    ruby = ontology.create_individual(thing.id, "Ruby")
    admin = ontology.create_individual(thing.id, "Admin")
    # twin -> rust: repoints; both -> ruby: folds into the survivor's; admin -> twin: repoints;
    # survivor -> twin: a self-loop once merged
    repoint = ontology.create_relationship(twin.id, rust.id, uses.id)
    kept = ontology.create_relationship(survivor.id, ruby.id, uses.id)
    folded = ontology.create_relationship(twin.id, ruby.id, uses.id)
    incoming = ontology.create_relationship(admin.id, twin.id, hosts.id)
    loop = ontology.create_relationship(survivor.id, twin.id, hosts.id)
    now = datetime.now(timezone.utc)
    # The proposal the passages came from
    earlier = service.propose(
        taxonomy.id,
        "Extracted earlier",
        [
            OperationDraft(
                1, T.CREATE, K.INDIVIDUAL, ref="x", fields={"class_ids": [thing.id], "title": "X"}
            )
        ],
        ProposalSource.PIPELINE,
    ).id
    sources.add(
        [
            EntitySource(survivor.id, "individual", "src", earlier, 1, 0, 8, now, quote="Mastodon"),
            EntitySource(twin.id, "individual", "src", earlier, 2, 0, 8, now, quote="Mastodon"),
            EntitySource(
                twin.id, "individual", "src", earlier, 2, 20, 41, now, page=2, quote="twin"
            ),
        ]
    )
    return {
        "taxonomy": taxonomy.id,
        "thing": thing.id,
        "uses": uses.id,
        "hosts": hosts.id,
        "survivor": survivor.id,
        "twin": twin.id,
        "rust": rust.id,
        "ruby": ruby.id,
        "admin": admin.id,
        "repoint": repoint.id,
        "kept": kept.id,
        "folded": folded.id,
        "incoming": incoming.id,
        "loop": loop.id,
        "earlier": earlier,
    }


def merge(service, world):
    draft = OperationDraft(
        1,
        T.MERGE,
        K.INDIVIDUAL,
        target_id=world["survivor"],
        fields={"merged_ids": [world["twin"]]},
        rationale="Two names for one server",
    )
    return service.propose(world["taxonomy"], "Merge Mastodon", [draft], ProposalSource.USER)


def apply_all(service, proposal, **options):
    return service.apply(proposal.id, [o.id for o in proposal.operations], **options)


def triples(repo):
    return {
        r.id: (r.source_id, r.target_id, r.property_definition_id)
        for r in repo.list_relationships(limit=None)
    }


def uses_twin(service, world):
    """A proposal, made before any merge, of a relationship from the twin to the admin."""
    draft = OperationDraft(
        1,
        T.CREATE,
        K.RELATIONSHIP,
        fields={
            "source_id": world["twin"],
            "target_id": world["admin"],
            "property_definition_id": world["uses"],
        },
    )
    return service.propose(world["taxonomy"], "Twin uses admin", [draft], ProposalSource.USER)


def test_a_merge_is_proposed_as_a_breaking_pending_operation(parts, world):
    _, _, service, _ = parts

    proposal = merge(service, world)

    [operation] = proposal.operations
    assert (operation.op, operation.kind) == (T.MERGE, K.INDIVIDUAL)
    assert operation.status is OperationStatus.PENDING
    assert operation.scope.value == "breaking"
    assert operation.fields == {"merged_ids": [world["twin"]]}


@pytest.mark.parametrize(
    "merged, problem",
    [
        (["survivor"], "not the target"),
        (["twin", "twin"], "distinct"),
        ([], "merged_ids"),
        (["$other"], "$ref"),
        (["no-such-individual"], "not an existing individual"),
    ],
)
def test_an_invalid_merge_is_refused_when_proposed(parts, world, merged, problem):
    _, _, service, _ = parts
    draft = OperationDraft(
        1,
        T.MERGE,
        K.INDIVIDUAL,
        target_id=world["survivor"],
        fields={"merged_ids": [world.get(m, m) for m in merged]},
    )

    with pytest.raises(ProposalValidationError) as error:
        service.propose(world["taxonomy"], "Merge", [draft], ProposalSource.USER)

    assert problem in str(error.value)


def test_a_merge_of_another_kind_or_with_other_fields_is_refused(parts, world):
    _, _, service, _ = parts
    for kind, fields in (
        (K.CLASS, {"merged_ids": [world["twin"]]}),
        (K.INDIVIDUAL, {"merged_ids": [world["twin"]], "title": "X"}),
    ):
        draft = OperationDraft(1, T.MERGE, kind, target_id=world["survivor"], fields=fields)
        with pytest.raises(ProposalValidationError):
            service.propose(world["taxonomy"], "Merge", [draft], ProposalSource.USER)


def test_two_operations_cannot_touch_a_merged_individual(parts, world):
    _, _, service, _ = parts
    drafts = [
        OperationDraft(
            1,
            T.MERGE,
            K.INDIVIDUAL,
            target_id=world["survivor"],
            fields={"merged_ids": [world["twin"]]},
        ),
        OperationDraft(
            2, T.UPDATE, K.INDIVIDUAL, target_id=world["twin"], fields={"description": "x"}
        ),
    ]

    with pytest.raises(ProposalValidationError) as error:
        service.propose(world["taxonomy"], "Merge", drafts, ProposalSource.USER)

    assert "already deletes" in str(error.value)


def test_a_merge_across_datasets_is_refused(parts, world):
    ontology, _, service, _ = parts
    other = ontology.create_dataset(world["taxonomy"], "other", "Other")
    stranger = ontology.create_individual(world["thing"], "Stranger", dataset_id=other.id)
    draft = OperationDraft(
        1,
        T.MERGE,
        K.INDIVIDUAL,
        target_id=world["survivor"],
        fields={"merged_ids": [stranger.id]},
    )

    with pytest.raises(ProposalValidationError) as error:
        service.propose(
            world["taxonomy"],
            "Merge",
            [draft],
            ProposalSource.USER,
            dataset_id=ontology.list_datasets(world["taxonomy"])[0].id,
        )

    assert "dataset" in str(error.value)


def test_applying_a_merge_moves_everything_onto_the_survivor(parts, world):
    ontology, repo, service, _ = parts
    proposal = merge(service, world)

    applied = apply_all(service, proposal)

    [operation] = applied.operations
    assert operation.status is OperationStatus.APPLIED, operation.reason
    assert operation.result_entity_id == world["survivor"]
    assert applied.status is ProposalStatus.DONE
    assert repo.get_individual(world["twin"]) is None
    survivor = repo.get_individual(world["survivor"])
    # the merged title and its label join the survivor's labels once; its own title never
    assert survivor.alternative_labels == ["Mastodon server", "Mastodon instance"]
    assert {(r.source, r.identifier) for r in survivor.external_references} == {
        ("wikidata", "Q1"),
        ("homepage", "joinmastodon.org"),
    }
    # repointed in place (same ids), folded into the survivor's own, self-loop dropped
    assert triples(repo) == {
        world["repoint"]: (world["survivor"], world["rust"], world["uses"]),
        world["kept"]: (world["survivor"], world["ruby"], world["uses"]),
        world["incoming"]: (world["admin"], world["survivor"], world["hosts"]),
    }
    # the survivor now has the twin's passages too, except the one it already had
    assert [(s.start, s.end, s.proposal_id) for s in service.sources_of(world["survivor"])] == [
        (0, 8, world["earlier"]),
        (20, 41, proposal.id),
    ]


def test_the_survivors_title_is_not_kept_as_a_label_and_a_label_is_not_repeated(parts, world):
    ontology, repo, service, _ = parts
    ontology.update_individual(world["survivor"], alternative_labels=["Mastodon instance"])
    ontology.update_individual(
        world["twin"], alternative_labels=["Mastodon", "Mastodon instance", "Mastodon server"]
    )
    proposal = merge(service, world)

    apply_all(service, proposal)

    assert repo.get_individual(world["survivor"]).alternative_labels == [
        "Mastodon instance",
        "Mastodon server",
    ]


def test_reverting_a_merge_restores_what_it_merged(parts, world):
    ontology, repo, service, _ = parts
    before_survivor = repo.get_individual(world["survivor"])
    before_twin = repo.get_individual(world["twin"])
    before_triples = triples(repo)
    proposal = merge(service, world)
    apply_all(service, proposal)
    assert triples(repo) != before_triples

    revert(service, proposal.id)

    twin = repo.get_individual(world["twin"])
    assert (twin.title, twin.alternative_labels, twin.class_ids, twin.dataset_id) == (
        before_twin.title,
        ["Mastodon instance"],
        before_twin.class_ids,
        before_twin.dataset_id,
    )
    assert twin.external_references == before_twin.external_references
    survivor = repo.get_individual(world["survivor"])
    assert survivor.alternative_labels == before_survivor.alternative_labels == []
    assert survivor.external_references == before_survivor.external_references
    assert triples(repo) == before_triples
    # the twin has its own passages back; the survivor has only the one it had
    assert [(s.start, s.end) for s in service.sources_of(world["twin"])] == [(0, 8), (20, 41)]
    assert [(s.start, s.end) for s in service.sources_of(world["survivor"])] == [(0, 8)]
    assert service.get(proposal.id).status is ProposalStatus.REVERSED


def test_a_pending_relationship_to_a_merged_individual_lands_on_the_survivor(parts, world):
    _, repo, service, _ = parts
    pending = uses_twin(service, world)
    apply_all(service, merge(service, world))
    assert repo.get_individual(world["twin"]) is None

    applied = apply_all(service, pending)

    [operation] = applied.operations
    assert operation.status is OperationStatus.APPLIED, operation.reason
    created = repo.get_relationship(operation.result_entity_id)
    assert (created.source_id, created.target_id) == (world["survivor"], world["admin"])
    # what the proposal says it proposed is unchanged
    assert service.get(pending.id).operations[0].fields["source_id"] == world["twin"]


def test_a_pending_update_of_a_merged_individual_lands_on_the_survivor(parts, world):
    _, repo, service, _ = parts
    drafts = [
        OperationDraft(
            1,
            T.UPDATE,
            K.INDIVIDUAL,
            target_id=world["twin"],
            fields={"alternative_labels": ["Mastodon instance", "Toot server"]},
        )
    ]
    pending = service.propose(world["taxonomy"], "Tidy", drafts, ProposalSource.USER)
    apply_all(service, merge(service, world))

    applied = apply_all(service, pending)

    [operation] = applied.operations
    assert operation.status is OperationStatus.APPLIED, operation.reason
    assert operation.result_entity_id == world["survivor"]
    assert repo.get_individual(world["survivor"]).alternative_labels == [
        "Mastodon instance",
        "Toot server",
    ]


def test_an_edited_update_of_a_merged_individual_reads_its_base_from_the_survivor(parts, world):
    """#2194: what the edited values replaced is the survivor's, not the merged twin's."""
    ontology, repo, service, _ = parts
    ontology.create_attribute_definition(world["thing"], "color", "Color", "string")
    ontology.update_individual(
        world["survivor"], data_properties=[DataPropertyValue("color", "blue", "string")]
    )
    ontology.update_individual(
        world["twin"], data_properties=[DataPropertyValue("color", "red", "string")]
    )
    drafts = [
        OperationDraft(
            1,
            T.UPDATE,
            K.INDIVIDUAL,
            target_id=world["twin"],
            fields={"data_properties": {"color": "green"}},
        )
    ]
    pending = service.propose(world["taxonomy"], "Recolor", drafts, ProposalSource.USER)
    apply_all(service, merge(service, world))

    [operation] = service.apply(
        pending.id,
        [pending.operations[0].id],
        edits={pending.operations[0].id: {"data_properties": {"color": "yellow"}}},
    ).operations

    assert operation.status is OperationStatus.APPLIED, operation.reason
    assert operation.result_entity_id == world["survivor"]
    color = {
        v.property_identifier: v.value
        for v in repo.get_individual(world["survivor"]).data_properties
    }
    assert color == {"color": "yellow"}
    assert operation.base == {"data_properties": {"color": "blue"}}


def test_a_pending_delete_of_a_merged_individual_does_not_delete_the_survivor(parts, world):
    _, repo, service, _ = parts
    drafts = [OperationDraft(1, T.DELETE, K.INDIVIDUAL, target_id=world["twin"])]
    pending = service.propose(world["taxonomy"], "Drop it", drafts, ProposalSource.USER)
    apply_all(service, merge(service, world))

    applied = apply_all(service, pending)

    assert applied.operations[0].status is OperationStatus.FAILED
    assert repo.get_individual(world["survivor"]) is not None


def test_a_reverted_merge_redirects_nothing(parts, world):
    _, repo, service, _ = parts
    pending = uses_twin(service, world)
    merging = merge(service, world)
    apply_all(service, merging)
    revert(service, merging.id)

    applied = apply_all(service, pending)

    created = repo.get_relationship(applied.operations[0].result_entity_id)
    assert created.source_id == world["twin"]


def test_a_merge_the_survivor_does_not_fit_changes_nothing(parts, world):
    ontology, repo, service, _ = parts
    scheme = ontology.create_scheme(taxonomy_id=world["taxonomy"], title="Other")
    person = ontology.create_class(scheme.id, "Person")
    employs = ontology.create_property_definition(
        "employs", "employs", domain_class_id=world["thing"], range_class_id=person.id
    )
    someone = ontology.create_individual(person.id, "Someone")
    ontology.create_relationship(world["twin"], someone.id, employs.id)
    # the survivor stops being a Thing, so it can't be the source of `employs`
    ontology.add_class_to_individual(world["survivor"], person.id)
    ontology.remove_class_from_individual(world["survivor"], world["thing"])
    before = triples(repo)
    proposal = merge(service, world)

    applied = apply_all(service, proposal)

    [operation] = applied.operations
    assert operation.status is OperationStatus.FAILED
    assert "domain_range_mismatch" in operation.reason
    assert repo.get_individual(world["twin"]) is not None
    assert triples(repo) == before


def test_a_merged_individual_is_named_while_pending_and_after_it_is_deleted(parts, world):
    _, repo, service, _ = parts
    proposal = merge(service, world)
    assert service.merged_titles(proposal) == {world["twin"]: "Mastodon server"}

    applied = apply_all(service, proposal)

    assert repo.get_individual(world["twin"]) is None
    assert service.merged_titles(applied) == {world["twin"]: "Mastodon server"}


def test_merges_carry_values_and_a_description_the_survivor_lacks(parts, world):
    ontology, repo, service, _ = parts
    for identifier in ("brand", "color"):
        ontology.create_attribute_definition(world["thing"], identifier, identifier, "string")
    ontology.update_individual(
        world["survivor"], data_properties=[DataPropertyValue("brand", "Mine", "string")]
    )
    ontology.update_individual(
        world["twin"],
        description="The twin's words",
        data_properties=[
            DataPropertyValue("brand", "Theirs", "string"),
            DataPropertyValue("color", "green", "string"),
            DataPropertyValue("not_an_attribute", "x", "string"),
        ],
    )
    proposal = merge(service, world)
    apply_all(service, proposal)

    survivor = repo.get_individual(world["survivor"])
    assert {v.property_identifier: v.value for v in survivor.data_properties} == {
        "brand": "Mine",
        "color": "green",
    }
    assert survivor.description == "The twin's words"

    revert(service, proposal.id)

    survivor = repo.get_individual(world["survivor"])
    assert [(v.property_identifier, v.value) for v in survivor.data_properties] == [
        ("brand", "Mine")
    ]
    assert not survivor.description
    twin = repo.get_individual(world["twin"])
    assert twin.description == "The twin's words"


def test_the_survivors_description_stays(parts, world):
    ontology, repo, service, _ = parts
    ontology.update_individual(world["survivor"], description="Mine")
    ontology.update_individual(world["twin"], description="Theirs")

    apply_all(service, merge(service, world))

    assert repo.get_individual(world["survivor"]).description == "Mine"


def test_labels_are_compared_ignoring_case_and_space_keeping_the_first_spelling(parts, world):
    ontology, repo, service, _ = parts
    ontology.update_individual(world["survivor"], alternative_labels=["Mastodon Instance"])
    ontology.update_individual(
        world["twin"], alternative_labels=[" mastodon instance ", "MASTODON", "Toot"]
    )

    apply_all(service, merge(service, world))

    assert repo.get_individual(world["survivor"]).alternative_labels == [
        "Mastodon Instance",
        "Mastodon server",
        "Toot",
    ]


def test_two_merges_into_one_survivor_in_one_proposal(parts, world):
    ontology, repo, service, _ = parts
    other = ontology.create_individual(world["thing"], "Mastodon app")
    drafts = [
        OperationDraft(
            seq,
            T.MERGE,
            K.INDIVIDUAL,
            target_id=world["survivor"],
            fields={"merged_ids": [merged]},
        )
        for seq, merged in ((1, world["twin"]), (2, other.id))
    ]
    proposal = service.propose(world["taxonomy"], "Two", drafts, ProposalSource.USER)

    applied = apply_all(service, proposal)

    assert [o.status for o in applied.operations] == [OperationStatus.APPLIED] * 2
    assert repo.get_individual(world["twin"]) is None and repo.get_individual(other.id) is None


def test_two_merges_of_the_same_individual_still_conflict(parts, world):
    ontology, _, service, _ = parts
    other = ontology.create_individual(world["thing"], "Mastodon app")
    drafts = [
        OperationDraft(
            seq,
            T.MERGE,
            K.INDIVIDUAL,
            target_id=target,
            fields={"merged_ids": [world["twin"]]},
        )
        for seq, target in ((1, world["survivor"]), (2, other.id))
    ]

    with pytest.raises(ProposalValidationError):
        service.propose(world["taxonomy"], "Two", drafts, ProposalSource.USER)
