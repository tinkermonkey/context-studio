"""
Unit tests (#2067): what a pending individual create may duplicate in its
dataset as it is now, found at read time and reported at apply time. The code
only flags; every test applies or reads without it deciding anything.
"""

import pytest

from domain.pipelines.individual_extraction.possible_duplicates import IndividualDuplicateFinder
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    DuplicateMatch,
    OperationDraft,
    OperationStatus,
    ProposalSource,
)
from domain.versioning.value_objects import ChangeOperation
from tests.fakes.fake_change_repository import FakeChangeRepository
from tests.fakes.fake_individual_vector_index import FakeIndividualVectorIndex
from tests.unit.domain.versioning.test_proposal_service import (  # noqa: F401 - fixtures
    K,
    T,
    graph,
    ontology,
    proposals,
    publisher,
    repo,
    reverter,
)

VECTORS = {"Den": [1.0, 0.0], "Burrow": [0.99, 0.05], "Garage": [0.0, 1.0]}


class TitleEmbeddings:
    """Embeds a title as VECTORS says (an unknown title pointing away from all of them)."""

    def embed_batch(self, texts):
        return [VECTORS.get(text, [-1.0, 0.0]) for text in texts]


@pytest.fixture()
def changes():
    return FakeChangeRepository()


@pytest.fixture()
def finder(repo, changes, graph):
    index = FakeIndividualVectorIndex(VECTORS, repo=repo)
    for individual in repo.list_individuals(limit=None):
        index.index_individual(individual.id, individual.title, None)
    return IndividualDuplicateFinder(repo, index, TitleEmbeddings(), threshold=0.9, changes=changes)


@pytest.fixture()
def service(proposals, ontology, repo, reverter, finder):
    return ProposalService(proposals, ontology, repo, reverter, duplicates=finder)


def create(graph, title, class_key="room", seq=1, ref=None):
    return OperationDraft(
        seq=seq,
        op=T.CREATE,
        kind=K.INDIVIDUAL,
        ref=ref or f"i{seq}",
        fields={"class_ids": [graph[class_key]], "title": title},
    )


def propose(service, graph, *drafts):
    return service.propose(graph["taxonomy"], "Extracted", list(drafts), ProposalSource.PIPELINE)


def dataset_of(repo, graph):
    return repo.get_individual(graph["den"]).dataset_id


class TestFinder:
    def test_a_title_in_another_class_is_flagged_as_such(self, finder, graph, repo):
        found = finder.find(dataset_of(repo, graph), {"op": ("den", [graph["place"]], [])})

        [flag] = found["op"]
        assert flag.individual_id == graph["den"]
        assert (flag.matched_by, flag.same_class) == (DuplicateMatch.TITLE, False)
        assert flag.class_titles == ("Room",)

    def test_the_same_title_in_the_same_class_is_the_clash_that_fails_an_apply(
        self, finder, graph, repo
    ):
        found = finder.find(dataset_of(repo, graph), {"op": ("Den", [graph["room"]], [])})

        [flag] = found["op"]
        assert (flag.matched_by, flag.same_class) == (DuplicateMatch.TITLE, True)

    def test_a_key_match_is_found_among_the_creates_classes(self, finder, ontology, graph, repo):
        ontology.create_individual(graph["room"], "Mastodon")

        found = finder.find(dataset_of(repo, graph), {"op": ("Mastodon Inc.", [graph["room"]], [])})

        [flag] = found["op"]
        assert (flag.title, flag.matched_by, flag.similarity) == (
            "Mastodon",
            DuplicateMatch.KEY,
            None,
        )

    def test_an_alternative_label_is_matched_like_the_title(self, finder, ontology, graph, repo):
        ontology.update_individual(graph["den"], alternative_labels=["The cave"])

        found = finder.find(dataset_of(repo, graph), {"op": ("the cave", [graph["place"]], [])})

        [flag] = found["op"]
        assert (flag.individual_id, flag.title, flag.matched_by) == (
            graph["den"],
            "Den",
            DuplicateMatch.TITLE,
        )

    def test_an_alternative_label_counts_in_the_key_match(self, finder, ontology, graph, repo):
        ontology.update_individual(graph["den"], alternative_labels=["Mastodon"])

        found = finder.find(dataset_of(repo, graph), {"op": ("Mastodon Inc.", [graph["room"]], [])})

        [flag] = found["op"]
        assert (flag.individual_id, flag.matched_by) == (graph["den"], DuplicateMatch.KEY)

    def test_a_close_title_embedding_is_found_with_its_score(self, finder, graph, repo):
        found = finder.find(dataset_of(repo, graph), {"op": ("Burrow", [graph["room"]], [])})

        [flag] = found["op"]
        assert flag.individual_id == graph["den"]
        assert flag.matched_by is DuplicateMatch.SIMILARITY
        assert 0.9 < flag.similarity <= 1.0

    def test_a_distant_title_is_not_flagged(self, finder, graph, repo):
        assert finder.find(dataset_of(repo, graph), {"op": ("Garage", [graph["room"]], [])}) == {}

    def test_what_the_card_already_offered_is_marked(self, finder, graph, repo):
        found = finder.find(
            dataset_of(repo, graph), {"op": ("Burrow", [graph["room"]], [graph["den"]])}
        )

        assert found["op"][0].offered is True

    def test_it_says_where_the_individual_came_from(self, finder, changes, graph, repo):
        changes.record_change(
            graph["den"], "individual", ChangeOperation.CREATE, {}, batch_run_id="landed-proposal"
        )

        [flag] = finder.find(dataset_of(repo, graph), {"op": ("Den", [graph["place"]], [])})["op"]

        assert flag.proposal_id == "landed-proposal"
        assert flag.created_at is not None

    def test_an_individual_with_no_recorded_proposal_says_so(self, finder, graph, repo):
        [flag] = finder.find(dataset_of(repo, graph), {"op": ("Den", [graph["place"]], [])})["op"]

        assert flag.proposal_id is None

    def test_an_exact_title_in_the_class_comes_before_a_similar_title(
        self, finder, ontology, graph, repo
    ):
        ontology.create_individual(graph["room"], "Burrow")

        flags = finder.find(dataset_of(repo, graph), {"op": ("Burrow", [graph["room"]], [])})["op"]

        assert [(f.title, f.matched_by) for f in flags] == [
            ("Burrow", DuplicateMatch.TITLE),
            ("Den", DuplicateMatch.SIMILARITY),
        ]


class TestProposalFlags:
    def test_a_pending_create_is_flagged_against_the_dataset_as_it_is_now(
        self, service, ontology, graph
    ):
        proposal = propose(service, graph, create(graph, "Study"))
        assert service.possible_duplicates(proposal) == {}

        study = ontology.create_individual(graph["place"], "Study")  # another proposal landed it

        flags = service.possible_duplicates(service.get(proposal.id))
        [flag] = flags[proposal.operations[0].id]
        assert (flag.individual_id, flag.matched_by, flag.offered) == (
            study.id,
            DuplicateMatch.TITLE,
            False,
        )

    def test_the_proposal_that_landed_it_is_named(self, service, changes, ontology, graph):
        landed = propose(service, graph, create(graph, "Annex"))
        study = ontology.create_individual(graph["place"], "Study")
        changes.record_change(
            study.id, "individual", ChangeOperation.CREATE, {}, batch_run_id=landed.id
        )
        proposal = propose(service, graph, create(graph, "Study"))

        [flag] = service.possible_duplicates(proposal)[proposal.operations[0].id]

        assert flag.proposal_id == landed.id

    def test_a_batch_run_that_is_no_proposal_is_not_named(self, service, changes, ontology, graph):
        study = ontology.create_individual(graph["place"], "Study")
        changes.record_change(
            study.id, "individual", ChangeOperation.CREATE, {}, batch_run_id="an-import"
        )
        proposal = propose(service, graph, create(graph, "Study"))

        [flag] = service.possible_duplicates(proposal)[proposal.operations[0].id]

        assert flag.proposal_id is None

    def test_a_decided_create_has_no_flags(self, service, ontology, graph):
        proposal = propose(service, graph, create(graph, "Study"))
        ontology.create_individual(graph["place"], "Study")
        service.reject(proposal.id, [proposal.operations[0].id])

        assert service.possible_duplicates(service.get(proposal.id)) == {}

    def test_only_individual_creates_are_flagged(self, service, graph):
        proposal = propose(
            service,
            graph,
            OperationDraft(
                seq=1,
                op=T.UPDATE,
                kind=K.INDIVIDUAL,
                target_id=graph["den"],
                fields={"title": "Den"},
            ),
        )

        assert service.possible_duplicates(proposal) == {}

    def test_without_a_finder_nothing_is_flagged(self, proposals, ontology, repo, reverter, graph):
        service = ProposalService(proposals, ontology, repo, reverter)
        proposal = propose(service, graph, create(graph, "Den", "place"))

        assert service.possible_duplicates(proposal) == {}


class TestApply:
    def test_a_create_with_possible_duplicates_still_applies_and_its_result_lists_them(
        self, service, graph, repo
    ):
        proposal = propose(service, graph, create(graph, "Den", "place"))
        operation = proposal.operations[0]

        applied = service.apply(proposal.id, [operation.id])

        [done] = applied.operations
        assert done.status is OperationStatus.APPLIED
        assert done.result_entity_id != graph["den"]
        assert repo.get_individual(done.result_entity_id).title == "Den"
        [flag] = service.possible_duplicates(applied)[done.id]
        assert (flag.individual_id, flag.matched_by) == (graph["den"], DuplicateMatch.TITLE)
        # Read again, the decided create has none
        assert service.possible_duplicates(service.get(proposal.id)) == {}

    def test_a_create_that_clashes_on_its_title_fails_and_names_the_clashing_individual(
        self, service, graph
    ):
        proposal = propose(service, graph, create(graph, "Study"))
        # Landed by another proposal after this one was proposed, before it was applied
        clash = service._ontology.create_individual(graph["room"], "Study")

        applied = service.apply(proposal.id, [proposal.operations[0].id])

        [failed] = applied.operations
        assert failed.status is OperationStatus.FAILED
        [flag] = service.possible_duplicates(applied)[failed.id]
        assert (flag.individual_id, flag.matched_by, flag.same_class) == (
            clash.id,
            DuplicateMatch.TITLE,
            True,
        )

    def test_choosing_a_duplicate_found_since_applies_as_that_individual(
        self, service, ontology, graph, repo
    ):
        proposal = propose(service, graph, create(graph, "Study", ref="study"))
        study = ontology.create_individual(graph["place"], "Study")
        create_op = proposal.operations[0]
        assert create_op.alternative(study.id) is None

        applied = service.apply(
            proposal.id,
            [create_op.id],
            chosen_alternatives={create_op.id: {"kind": "existing", "entity_id": study.id}},
        )

        [done] = applied.operations
        assert (done.status, done.result_entity_id, done.matched) == (
            OperationStatus.APPLIED,
            study.id,
            True,
        )
        assert len(repo.list_individuals(limit=None)) == 2  # Den and Study: nothing created
        assert service.possible_duplicates(applied) == {}

    def test_choosing_an_individual_that_does_not_exist_is_refused(self, service, graph):
        proposal = propose(service, graph, create(graph, "Study"))
        operation = proposal.operations[0]

        with pytest.raises(ValueError, match="no near match"):
            service.apply(
                proposal.id,
                [operation.id],
                chosen_alternatives={operation.id: {"kind": "existing", "entity_id": "nope"}},
            )


class TestChoosingAndReading:
    def test_choosing_an_individual_of_another_dataset_is_refused_and_persists_nothing(
        self, service, ontology, repo, proposals, graph
    ):
        proposal = propose(service, graph, create(graph, "Study", ref="study"))
        other = ontology.create_dataset(graph["taxonomy"], "other", "Other")
        elsewhere = ontology.create_individual(graph["room"], "Annex", dataset_id=other.id)
        operation = proposal.operations[0]

        with pytest.raises(ValueError, match="no near match"):
            service.apply(
                proposal.id,
                [operation.id],
                chosen_alternatives={operation.id: {"kind": "existing", "entity_id": elsewhere.id}},
            )

        stored = service.get(proposal.id).operations[0]
        assert stored.alternatives == []
        assert stored.status is OperationStatus.PENDING

    def test_a_finder_that_raises_never_fails_a_read(
        self, proposals, ontology, repo, reverter, graph
    ):
        class Broken:
            def find(self, dataset_id, creates):
                raise RuntimeError("index offline")

        service = ProposalService(proposals, ontology, repo, reverter, duplicates=Broken())
        proposal = propose(service, graph, create(graph, "Study"))

        assert service.possible_duplicates(proposal) == {}

    def test_origins_are_read_in_one_query_and_class_titles_once(
        self, finder, changes, ontology, graph, repo, monkeypatch
    ):
        for title in ("Study", "Annex", "Loft"):
            ontology.create_individual(graph["room"], title)
        reads = {"runs": 0, "classes": 0}
        runs = changes.creation_runs
        get_class = repo.get_class
        monkeypatch.setattr(
            changes,
            "creation_runs",
            lambda ids: (reads.update(runs=reads["runs"] + 1), runs(ids))[1],
        )
        monkeypatch.setattr(
            repo,
            "get_class",
            lambda i: (reads.update(classes=reads["classes"] + 1), get_class(i))[1],
        )

        found = finder.find(
            dataset_of(repo, graph),
            {f"op{i}": (t, [graph["place"]], []) for i, t in enumerate(("Study", "Annex", "Loft"))},
        )

        assert len(found) == 3
        assert reads == {"runs": 1, "classes": 1}
