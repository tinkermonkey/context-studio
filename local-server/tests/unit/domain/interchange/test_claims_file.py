"""The claims file format (#1895): reading one and importing it, over fake repositories."""

import pytest

from domain.interchange.claims_file import (
    CLAIMS_FORMAT,
    ClaimsFileError,
    import_claims_file,
    read_claims_file,
)
from domain.ontology.entities import AttributeDefinition, Class, PropertyDefinition, Taxonomy
from domain.versioning.claims import ClaimFilter, ClaimService, ClaimVerdict, NoteSource, Validity
from tests.fakes.fake_claim_repository import FakeClaimRepository
from tests.fakes.fake_ontology_repository import FakeOntologyRepository

HEADER = {"format": CLAIMS_FORMAT, "version": 1, "taxonomy": "house", "source": "test"}


@pytest.fixture()
def ontology():
    repo = FakeOntologyRepository()
    repo.save_taxonomy(Taxonomy(id="t", title="House", identifier="house"))
    repo.save_taxonomy(Taxonomy(id="t2", title="Other", identifier="other"))
    repo.save_class(
        Class(id="c1", taxonomy_id="t", concept_scheme_id="s", title="Room", identifier="room")
    )
    repo.save_class(
        Class(id="c2", taxonomy_id="t2", concept_scheme_id="s2", title="Car", identifier="car")
    )
    repo.save_property_definition(
        PropertyDefinition(
            id="p1", identifier="room_contains_room", title="contains", domain_class_id="c1"
        )
    )
    repo.save_attribute_definition(
        AttributeDefinition(
            id="a1", class_id="c1", identifier="area", title="Area", datatype="number"
        )
    )
    return repo


@pytest.fixture()
def service(ontology):
    return ClaimService(FakeClaimRepository(), ontology)


def line(key="n#1", **fields):
    row = {"key": key, "note_ref": key.split("#")[0], "note_source": "reviewer", "text": "A claim"}
    row.update(fields)
    return row


def imported(service, ontology, *rows):
    return import_claims_file(service, ontology, read_claims_file([HEADER, *rows]))


def stored(service, key):
    return service.list_claims(ClaimFilter(taxonomy_id="t", keys=(key,)))[0]


class TestRead:
    def test_a_file_is_a_header_and_claims(self):
        claims_file = read_claims_file([HEADER, line(affected=["room", " room.area "])])

        assert claims_file.header.taxonomy == "house"
        assert claims_file.header.source == "test"
        (claim,) = claims_file.claims
        assert claim.note_source is NoteSource.REVIEWER
        assert claim.affected == ("room", "room.area")

    @pytest.mark.parametrize(
        "header, message",
        [
            ({"format": "context-studio-bundle", "version": 1, "taxonomy": "x"}, "header"),
            ({**HEADER, "version": 2}, "version 2 is not supported"),
            ({**HEADER, "taxonomy": " "}, "taxonomy"),
        ],
    )
    def test_the_header_is_checked(self, header, message):
        with pytest.raises(ClaimsFileError, match=message):
            read_claims_file([header])

    def test_an_empty_file_is_refused(self):
        with pytest.raises(ClaimsFileError, match="empty"):
            read_claims_file([])

    @pytest.mark.parametrize(
        "row, message",
        [
            ({"note_ref": "n", "note_source": "reviewer", "text": "t"}, "Line 2: key"),
            (line(text=""), "Line 2: text"),
            (line(note_source="client"), "Line 2: 'client' is not a valid NoteSource"),
            (line(affected="room"), "affected is a list"),
            (line(color="red"), "unknown fields color"),
            (line(verdict={"validity": "real_defect"}), "adjudicated_by"),
            (line(verdict={"validity": "nope", "adjudicated_by": "x"}), "Validity"),
            (
                line(verdict={"validity": "real_defect", "adjudicated_by": "x", "severity": 4}),
                "severity",
            ),
            (
                line(verdict={"validity": "real_defect", "adjudicated_by": "x", "fix_scope": "1"}),
                "fix_scope",
            ),
            (
                line(verdict={"validity": "real_defect", "adjudicated_by": "x", "by": "y"}),
                "unknown verdict fields by",
            ),
        ],
    )
    def test_a_malformed_claim_is_refused_with_its_line(self, row, message):
        with pytest.raises(ClaimsFileError, match=message):
            read_claims_file([HEADER, row])

    def test_repeated_keys_are_refused(self):
        with pytest.raises(ClaimsFileError, match="repeat: n#1"):
            read_claims_file([HEADER, line(), line()])

    def test_keys_are_read_without_surrounding_whitespace(self):
        with pytest.raises(ClaimsFileError, match="repeat: n#1"):
            read_claims_file([HEADER, line(), line(key=" n#1 ")])

    @pytest.mark.parametrize("affected", ["", {}, 0, False])
    def test_affected_that_is_not_a_list_is_refused_even_when_empty(self, affected):
        with pytest.raises(ClaimsFileError, match="affected is a list"):
            read_claims_file([HEADER, line(affected=affected)])


class TestImport:
    def test_names_resolve_to_the_taxonomys_entities(self, service, ontology):
        result = imported(
            service,
            ontology,
            line(
                subject="room",
                affected=["room", "room.area", "room_contains_room", "room.colour", "car"],
                category_hint="attribute",
                proposed_change="Make area required",
                note_text="The whole note",
            ),
        )

        claim = stored(service, "n#1")
        assert claim.subject_id == "c1"
        assert claim.affected_ids == ["c1", "a1", "p1"]
        # Names that match nothing, or another taxonomy's entity, are kept
        assert claim.unresolved_refs == ["room.colour", "car"]
        assert (claim.category_hint, claim.proposed_change) == ("attribute", "Make area required")
        assert claim.note_text == "The whole note"
        assert (result.claims, result.references, result.unresolved_references) == (1, 5, 2)
        assert result.unresolved == ["car", "room.colour"]

    def test_an_unresolved_subject_leads_the_unresolved_refs(self, service, ontology):
        result = imported(service, ontology, line(subject="garage", affected=["room", "attic"]))

        claim = stored(service, "n#1")
        assert claim.subject_id is None
        assert claim.unresolved_refs == ["garage", "attic"]
        assert result.unresolved_subjects == ["garage"]

    def test_a_verdict_is_recorded_unless_someone_else_gave_one(self, service, ontology):
        gold = {"validity": "real_defect", "severity": 2, "adjudicated_by": "house-gold"}
        imported(service, ontology, line("a#1"), line("b#1"))
        person = ClaimVerdict(validity=Validity.JUDGMENT_CALL, adjudicated_by="user")
        service.set_verdict(stored(service, "b#1").id, person)

        result = imported(service, ontology, line("a#1", verdict=gold), line("b#1", verdict=gold))

        assert result.verdicts == 1
        assert result.verdicts_under_other_verdicts == ["b#1"]
        verdict = stored(service, "a#1").verdict
        assert (verdict.validity, verdict.severity) == (Validity.REAL_DEFECT, 2)
        assert verdict.adjudicated_by == "house-gold"
        assert stored(service, "b#1").verdict.adjudicated_by == "user"

    def test_a_verdict_already_recorded_as_stated_is_left_alone(self, service, ontology):
        gold = {"validity": "real_defect", "adjudicated_by": "house-gold"}
        imported(service, ontology, line(verdict=gold))
        first = stored(service, "n#1").verdict

        again = imported(service, ontology, line(verdict=gold))

        assert again.verdicts == 0
        assert stored(service, "n#1").verdict.adjudicated_at == first.adjudicated_at
        changed = imported(service, ontology, line(verdict={**gold, "severity": 1}))
        assert changed.verdicts == 1
        assert stored(service, "n#1").verdict.severity == 1

    def test_importing_again_replaces_by_key(self, service, ontology):
        imported(service, ontology, line(text="First"))
        first = stored(service, "n#1")

        imported(service, ontology, line(text="Second"))

        assert service.count_claims(ClaimFilter(taxonomy_id="t")) == 1
        again = stored(service, "n#1")
        assert (again.id, again.text) == (first.id, "Second")

    def test_a_taxonomy_the_workspace_lacks_is_refused(self, service, ontology):
        claims_file = read_claims_file([{**HEADER, "taxonomy": "nosuch"}, line()])

        with pytest.raises(ClaimsFileError, match="No taxonomy 'nosuch'"):
            import_claims_file(service, ontology, claims_file)

    def test_a_class_identifier_is_not_a_taxonomy(self, service, ontology):
        claims_file = read_claims_file([{**HEADER, "taxonomy": "room"}, line()])

        with pytest.raises(ClaimsFileError, match="No taxonomy 'room'"):
            import_claims_file(service, ontology, claims_file)
