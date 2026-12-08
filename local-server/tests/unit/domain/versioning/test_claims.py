"""ClaimService and the claim entities (#1518), over fake repositories."""

import pytest

from domain.ontology.entities import (
    AttributeDefinition,
    Class,
    ConceptScheme,
    PropertyDefinition,
    Taxonomy,
)
from domain.ontology.exceptions import EntityNotFoundError
from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimService,
    ClaimState,
    ClaimStateFilter,
    ClaimTriage,
    ClaimVerdict,
    NoteSource,
    Validity,
    score_triage,
)
from tests.fakes.fake_claim_repository import FakeClaimRepository
from tests.fakes.fake_ontology_repository import FakeOntologyRepository


@pytest.fixture()
def ontology():
    repo = FakeOntologyRepository()
    repo.save_taxonomy(Taxonomy(id="t", title="DR", identifier="dr"))
    repo.save_class(Class(id="c1", taxonomy_id="t", concept_scheme_id="s", title="Service"))
    repo.save_property_definition(PropertyDefinition(id="p1", identifier="serves", title="serves"))
    repo.save_attribute_definition(
        AttributeDefinition(
            id="a1", class_id="c1", identifier="name", title="Name", datatype="string"
        )
    )
    return repo


@pytest.fixture()
def service(ontology):
    return ClaimService(FakeClaimRepository(), ontology)


def claim(key="n#1", **kwargs):
    fields = {
        "taxonomy_id": "t",
        "text": "Name should be required",
        "note_ref": "n",
        "note_source": NoteSource.MAINTAINER,
    }
    fields.update(kwargs)
    return Claim(key=key, **fields)


class TestEntities:
    @pytest.mark.parametrize("missing", ["key", "text", "note_ref"])
    def test_a_claim_needs_a_key_text_and_note(self, missing):
        with pytest.raises(ValueError, match=missing):
            claim(**{missing: " "})

    def test_values_are_coerced_to_enums(self):
        assert claim(note_source="reviewer").note_source is NoteSource.REVIEWER
        assert ClaimTriage(validity="real_defect", model="m").validity is Validity.REAL_DEFECT

    @pytest.mark.parametrize("field_name", ["severity", "fix_scope"])
    def test_scores_run_from_0_to_3(self, field_name):
        with pytest.raises(ValueError, match=field_name):
            ClaimTriage(validity="real_defect", model="m", **{field_name: 4})
        with pytest.raises(ValueError, match=field_name):
            ClaimVerdict(validity="real_defect", adjudicated_by="user", **{field_name: -1})

    def test_an_agents_note_names_the_agent_and_no_other_note_does(self):
        agent = claim(note_source="agent", note_agent="  Newcomer v2 ")
        assert (agent.note_source, agent.note_agent) == (NoteSource.AGENT, "Newcomer v2")
        with pytest.raises(ValueError, match="names the agent"):
            claim(note_source="agent")
        with pytest.raises(ValueError, match="only an agent's note"):
            claim(note_source="reviewer", note_agent="Claude Code")

    def test_a_verdict_names_who_gave_it(self):
        with pytest.raises(ValueError, match="adjudicated_by"):
            ClaimVerdict(validity="real_defect", adjudicated_by=" ")

    def test_unknown_validity_is_refused(self):
        with pytest.raises(ValueError):
            ClaimTriage(validity="maybe", model="m")


class TestSubmit:
    def test_unknown_affected_ids_move_to_unresolved_refs(self, service):
        stored = service.submit(
            "t", [claim(affected_ids=["c1", "p1", "a1", "spec.thing"], unresolved_refs=["x"])]
        )[0]

        assert stored.affected_ids == ["c1", "p1", "a1"]
        assert stored.unresolved_refs == ["x", "spec.thing"]

    def test_unknown_taxonomy_or_subject_is_refused(self, service):
        with pytest.raises(EntityNotFoundError):
            service.submit("nope", [claim(taxonomy_id="nope")])
        with pytest.raises(ValueError, match="n#1: subject missing"):
            service.submit("t", [claim(subject_id="missing")])

    def test_only_ids_in_the_taxonomy_resolve(self, service, ontology):
        ontology.save_taxonomy(Taxonomy(id="t2", title="House", identifier="house"))
        ontology.save_concept_scheme(ConceptScheme(id="s1", taxonomy_id="t", title="API"))
        ontology.save_concept_scheme(ConceptScheme(id="s2", taxonomy_id="t2", title="Rooms"))
        ontology.save_class(Class(id="c2", taxonomy_id="t2", concept_scheme_id="s2", title="Room"))
        ontology.save_property_definition(
            PropertyDefinition(id="p2", identifier="in", title="in", domain_class_id="c2")
        )
        ontology.save_attribute_definition(
            AttributeDefinition(
                id="a2", class_id="c2", identifier="area", title="Area", datatype="string"
            )
        )

        stored = service.submit(
            "t", [claim(affected_ids=["t", "s1", "c1", "t2", "s2", "c2", "p2", "a2"])]
        )[0]

        assert stored.affected_ids == ["t", "s1", "c1"]
        assert stored.unresolved_refs == ["t2", "s2", "c2", "p2", "a2"]
        with pytest.raises(ValueError, match="subject c2 is not in this taxonomy"):
            service.submit("t", [claim(subject_id="c2")])

    def test_ids_are_not_repeated(self, service):
        stored = service.submit(
            "t", [claim(affected_ids=["c1", "c1", "x.y"], unresolved_refs=["x.y"])]
        )[0]

        assert stored.affected_ids == ["c1"]
        assert stored.unresolved_refs == ["x.y"]

    def test_keys_and_note_refs_are_trimmed(self):
        assert (claim(key=" n#1 ").key, claim(note_ref=" n ").note_ref) == ("n#1", "n")

    def test_repeated_keys_or_another_taxonomy_are_refused(self, service, ontology):
        ontology.save_taxonomy(Taxonomy(id="t2", title="House", identifier="house"))
        with pytest.raises(ValueError, match="n#1"):
            service.submit("t", [claim(), claim()])
        with pytest.raises(ValueError, match="another taxonomy"):
            service.submit("t", [claim(taxonomy_id="t2")])

    def test_resubmitting_replaces_by_key(self, service):
        first = service.submit("t", [claim(subject_id="c1")])[0]
        again = service.submit("t", [claim(subject_id="c1", category_hint="attribute_typing")])[0]

        assert again.id == first.id
        assert service.count_claims(ClaimFilter(taxonomy_id="t")) == 1

    def test_retiring_a_notes_claims_keeps_the_keys_asked_for(self, service):
        service.submit("t", [claim("n#1"), claim("n#2"), claim("m#1", note_ref="m")])

        retired = service.retire_note_claims("t", "n", keep_keys=["n#1"])

        assert (retired.deleted, retired.superseded) == (1, 0)
        keys = [c.key for c in service.list_claims(ClaimFilter(taxonomy_id="t"))]
        assert sorted(keys) == ["m#1", "n#1"]
        with pytest.raises(EntityNotFoundError):
            service.retire_note_claims("nope", "n")

    def test_retiring_supersedes_the_claims_that_were_triaged_or_judged(self, service):
        service.submit("t", [claim("n#1"), claim("n#2"), claim("n#3")])
        by_key = {c.key: c for c in service.list_claims(ClaimFilter(taxonomy_id="t"))}
        service.save_triage(by_key["n#2"].id, ClaimTriage(validity="real_defect", model="m"))
        service.set_verdict(
            by_key["n#3"].id, ClaimVerdict(validity="real_defect", adjudicated_by="ada")
        )

        retired = service.retire_note_claims("t", "n", keep_keys=["n#1"], superseded_by="run-2")

        assert (retired.deleted, retired.superseded) == (0, 2)
        everything = ClaimFilter(taxonomy_id="t", states=ClaimStateFilter.ALL.states())
        superseded = {c.key: c for c in service.list_claims(everything) if c.superseded_at}
        assert sorted(superseded) == ["n#2", "n#3"]
        assert superseded["n#3"].state is ClaimState.SUPERSEDED
        assert superseded["n#3"].superseded_by == "run-2"
        assert superseded["n#3"].verdict.adjudicated_by == "ada"
        # Listed only when asked for
        assert [c.key for c in service.list_claims(ClaimFilter(taxonomy_id="t"))] == ["n#1"]

    def test_new_text_for_an_answered_claim_supersedes_it_and_keeps_the_key(self, service):
        first = service.submit("t", [claim()])[0]
        service.save_triage(first.id, ClaimTriage(validity="real_defect", model="m"))

        again = service.submit("t", [claim(text="Name must be required", source_run_id="run-2")])[0]

        assert again.id != first.id and again.triage is None
        old = service.get(first.id)
        assert old.state is ClaimState.SUPERSEDED and old.superseded_by == "run-2"
        assert old.triage is not None
        assert [c.id for c in service.list_claims(ClaimFilter(taxonomy_id="t"))] == [again.id]

    def test_new_text_for_an_untouched_claim_rewrites_it(self, service):
        first = service.submit("t", [claim()])[0]

        again = service.submit("t", [claim(text="Name must be required")])[0]

        assert again.id == first.id and again.text == "Name must be required"

    def test_a_note_is_stored_once_for_all_its_claims(self, service):
        service.submit("t", [claim("n#1", note_text="old"), claim("n#2", note_text="old")])
        service.submit("t", [claim("n#1", note_text="new", text="Name should be required")])

        texts = {c.key: c.note_text for c in service.list_claims(ClaimFilter(taxonomy_id="t"))}
        assert texts == {"n#1": "new", "n#2": "new"}

    def test_in_taxonomy_names_the_ids_a_claim_may_name(self, service):
        assert service.in_taxonomy("t", {"t", "c1", "a1", "p1", "elsewhere"}) == {
            "t",
            "c1",
            "a1",
            "p1",
        }


class TestTriageAndVerdict:
    def test_a_claim_moves_from_open_to_triaged_to_judged(self, service):
        stored = service.submit("t", [claim()])[0]
        assert stored.state is ClaimState.OPEN

        triaged = service.save_triage(stored.id, ClaimTriage(validity="real_defect", model="m"))
        assert triaged.triage.validity is Validity.REAL_DEFECT
        assert triaged.state is ClaimState.TRIAGED
        real = service.set_verdict(
            stored.id, ClaimVerdict(validity="real_defect", adjudicated_by="user")
        )
        assert real.state is ClaimState.JUDGED
        judged = service.set_verdict(
            stored.id, ClaimVerdict(validity="judgment_call", adjudicated_by="user")
        )
        assert judged.verdict.validity is Validity.JUDGMENT_CALL
        assert judged.state is ClaimState.NOT_A_DEFECT
        cleared = service.clear_verdict(stored.id, "user")
        assert cleared.verdict is None and cleared.state is ClaimState.TRIAGED

    def test_changing_and_clearing_a_verdict_keeps_the_earlier_ones(self, service):
        stored = service.submit("t", [claim()])[0]
        service.set_verdict(
            stored.id, ClaimVerdict(validity="real_defect", adjudicated_by="ada", rationale="r1")
        )
        service.set_verdict(
            stored.id, ClaimVerdict(validity="works_as_designed", adjudicated_by="bo")
        )
        cleared = service.clear_verdict(stored.id, "cy")

        history = [(e.validity, e.adjudicated_by) for e in cleared.verdict_history]
        assert history == [
            (Validity.REAL_DEFECT, "ada"),
            (Validity.WORKS_AS_DESIGNED, "bo"),
            (None, "cy"),
        ]
        assert cleared.verdict_history[0].rationale == "r1"

    def test_the_same_person_giving_the_same_answer_adds_nothing(self, service):
        stored = service.submit("t", [claim()])[0]
        verdict = ClaimVerdict(validity="real_defect", adjudicated_by="ada", rationale="r")
        service.set_verdict(stored.id, verdict)
        again = service.set_verdict(
            stored.id, ClaimVerdict(validity="real_defect", adjudicated_by="ada", rationale="r")
        )

        assert len(again.verdict_history) == 1
        assert service.clear_verdict(stored.id, "ada").verdict is None
        assert len(service.clear_verdict(stored.id, "ada").verdict_history) == 2

    def test_clearing_needs_a_name(self, service):
        stored = service.submit("t", [claim()])[0]
        with pytest.raises(ValueError, match="cleared_by"):
            service.clear_verdict(stored.id, " ")

    def test_states_filter_the_list(self, service):
        service.submit("t", [claim("n#1"), claim("n#2"), claim("n#3"), claim("n#4")])
        by_key = {c.key: c for c in service.list_claims(ClaimFilter(taxonomy_id="t"))}
        service.save_triage(by_key["n#2"].id, ClaimTriage(validity="real_defect", model="m"))
        service.set_verdict(
            by_key["n#3"].id, ClaimVerdict(validity="real_defect", adjudicated_by="u")
        )
        service.set_verdict(
            by_key["n#4"].id, ClaimVerdict(validity="out_of_scope", adjudicated_by="u")
        )

        def keys(name):
            filters = ClaimFilter(taxonomy_id="t", states=ClaimStateFilter(name).states())
            return sorted(c.key for c in service.list_claims(filters))

        assert keys("open") == ["n#1"]
        assert keys("triaged") == ["n#2"]
        assert keys("judged") == ["n#3"]
        assert keys("not_a_defect") == ["n#4"]
        assert keys("needs_attention") == ["n#1", "n#2", "n#3"]
        assert keys("all") == ["n#1", "n#2", "n#3", "n#4"]

    def test_unknown_claim_is_refused(self, service):
        with pytest.raises(EntityNotFoundError):
            service.save_triage("nope", ClaimTriage(validity="real_defect", model="m"))
        with pytest.raises(EntityNotFoundError):
            service.clear_verdict("nope", "user")
        with pytest.raises(EntityNotFoundError):
            service.get("nope")

    def test_listing_an_unknown_taxonomy_is_refused(self, service):
        with pytest.raises(EntityNotFoundError):
            service.list_claims(ClaimFilter(taxonomy_id="nope"))


class TestScoreTriage:
    @staticmethod
    def judged(key, got, gold, **kwargs):
        triage = ClaimTriage(
            validity=got,
            model="m",
            validity_probabilities=kwargs.get("p", {got: 0.8}),
            category=kwargs.get("category", "other"),
            severity=kwargs.get("severity", 1),
            fix_scope=kwargs.get("fix_scope", 0),
            latency_ms=kwargs.get("latency", 100.0),
            cost_usd=kwargs.get("cost", 0.001),
        )
        verdict = ClaimVerdict(
            validity=gold,
            adjudicated_by="user",
            category=kwargs.get("gold_category", "other"),
            severity=kwargs.get("gold_severity", 1),
            fix_scope=kwargs.get("gold_fix_scope"),
        )
        return claim(key=key, triage=triage, verdict=verdict)

    def test_metrics_follow_dr_triage_bench(self):
        score = score_triage(
            [
                self.judged(
                    "a#1",
                    "real_defect",
                    "real_defect",
                    p={"real_defect": 0.9},
                    severity=3,
                    gold_severity=1,
                    fix_scope=2,
                    gold_fix_scope=1,
                    latency=300.0,
                ),
                self.judged(
                    "b#1",
                    "real_defect",
                    "works_as_designed",
                    p={"real_defect": 0.7, "works_as_designed": 0.2},
                    category="type_overlap",
                    gold_category=None,
                    latency=100.0,
                    cost=None,
                ),
                self.judged("c#1", "judgment_call", "judgment_call", p={}, latency=200.0),
                claim(key="untriaged#1"),  # no triage or verdict: left out
            ]
        )

        assert score.n == 3
        assert score.validity_accuracy == pytest.approx(2 / 3)
        assert score.mean_p_gold_validity == pytest.approx((0.9 + 0.2 + 0.0) / 3)
        assert score.category_accuracy == pytest.approx(1.0)  # b has no gold category
        assert score.severity_mae == pytest.approx(2 / 3)
        assert score.severity_within_1 == pytest.approx(2 / 3)
        assert score.fix_scope_mae == pytest.approx(1.0)  # only a has a gold fix scope
        assert score.median_latency_ms == 200.0
        assert score.mean_cost_usd == pytest.approx(0.002 / 3)
        assert score.misses == ("b#1",)

    def test_nothing_to_score(self):
        score = score_triage([claim()])
        assert score.n == 0
        assert score.validity_accuracy is None and score.median_latency_ms is None
