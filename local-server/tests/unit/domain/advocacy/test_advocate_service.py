"""
Unit tests (#1777): advocates and panels on fake ports. Version and digest move
with every edit to the persona and only then; retirement takes an advocate off
every panel and freezes it; a panel belongs to a taxonomy and seats each
advocate once.
"""

import hashlib
import json
from dataclasses import replace

import pytest

from domain.advocacy.entities import Advocate, HitRate, persona_digest
from domain.advocacy.exceptions import (
    AdvocateNotFoundError,
    AdvocateRetiredError,
    DuplicateAdvocateError,
    EmptyPanelError,
)
from domain.advocacy.services import AdvocateService
from domain.ontology.exceptions import EntityNotFoundError


class FakeAdvocates:
    """AdvocateRepository in memory."""

    def __init__(self) -> None:
        self.rows: dict[str, Advocate] = {}
        self.panels: dict[str, list[str]] = {}
        self.judged: dict[str, dict[int, HitRate]] = {}

    def save(self, advocate: Advocate) -> Advocate:
        for other in self.rows.values():
            if other.id != advocate.id and other.name == advocate.name:
                raise DuplicateAdvocateError(advocate.name)
        self.rows[advocate.id] = replace(advocate)
        return replace(advocate)

    def get(self, advocate_id: str) -> Advocate | None:
        found = self.rows.get(advocate_id)
        return replace(found) if found else None

    def list_advocates(self, include_retired: bool = False) -> list[Advocate]:
        rows = [a for a in self.rows.values() if include_retired or not a.retired]
        return sorted((replace(a) for a in rows), key=lambda a: a.name)

    def get_panel(self, taxonomy_id: str) -> list[Advocate]:
        rows = [self.rows[i] for i in self.panels.get(taxonomy_id, [])]
        return sorted((replace(a) for a in rows), key=lambda a: a.name)

    def set_panel(self, taxonomy_id: str, advocate_ids: list[str]) -> None:
        self.panels[taxonomy_id] = list(advocate_ids)

    def remove_from_panels(self, advocate_id: str) -> None:
        for ids in self.panels.values():
            if advocate_id in ids:
                ids.remove(advocate_id)

    def hit_rates(self) -> dict[str, dict[int, HitRate]]:
        return self.judged


class FakeOntology:
    def __init__(self, taxonomy_ids: set[str]) -> None:
        self.taxonomy_ids = taxonomy_ids

    def get_taxonomy(self, taxonomy_id: str):
        return object() if taxonomy_id in self.taxonomy_ids else None


@pytest.fixture
def repo():
    return FakeAdvocates()


@pytest.fixture
def service(repo):
    return AdvocateService(repo, FakeOntology({"t1", "t2"}))  # type: ignore[arg-type]


def _ontologist(service):
    return service.create(
        "Senior Ontologist", "the taxonomy's maintainers", "Cares about class boundaries."
    )


# ------------------------------------------------------------------ entity


def test_a_new_advocate_is_version_1_with_the_digest_of_its_persona():
    advocate = Advocate(id="a", name=" Critic ", constituent="readers", perspective="Be terse.")
    assert advocate.name == "Critic"
    assert advocate.version == 1
    assert advocate.digest == persona_digest("Critic", "readers", "Be terse.", None)
    assert len(advocate.digest) == 12


@pytest.mark.parametrize("field", ["name", "constituent", "perspective"])
def test_an_advocate_needs_a_name_constituent_and_perspective(field):
    values = {"name": "n", "constituent": "c", "perspective": "p", field: "  "}
    with pytest.raises(ValueError):
        Advocate(id="a", **values)


def test_a_blank_configuration_ref_means_the_default():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p", configuration_ref=" ")
    assert advocate.configuration_ref is None


@pytest.mark.parametrize(
    "change",
    [
        {"name": "Other"},
        {"constituent": "someone else"},
        {"perspective": "Another view."},
        {"configuration_ref": "strict"},
        {"stated_bar": "Oppose only an is-a that isn't."},
    ],
)
def test_every_edit_to_the_persona_bumps_the_version_and_digest(change):
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p")
    before = (advocate.version, advocate.digest, advocate.updated_at)
    assert advocate.edit(**change) is True
    assert advocate.version == before[0] + 1
    assert advocate.digest != before[1]
    assert advocate.updated_at >= before[2]


def test_an_edit_that_changes_nothing_is_not_a_new_version():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p")
    digest, updated_at = advocate.digest, advocate.updated_at
    assert advocate.edit(name="n", perspective=" p ") is False
    assert (advocate.version, advocate.digest, advocate.updated_at) == (1, digest, updated_at)


def test_clearing_the_configuration_is_an_edit():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p", configuration_ref="x")
    assert advocate.edit(clear_configuration_ref=True) is True
    assert advocate.configuration_ref is None
    assert advocate.version == 2
    with pytest.raises(ValueError):
        advocate.edit(configuration_ref="y", clear_configuration_ref=True)


def test_the_digest_follows_the_persona_back():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p")
    first = advocate.digest
    advocate.edit(perspective="q")
    advocate.edit(perspective="p")
    assert advocate.version == 3
    assert advocate.digest == first


# ------------------------------------------------------------- stated bar (#1960)


def test_an_advocate_has_no_stated_bar_unless_given_one():
    assert Advocate(id="a", name="n", constituent="c", perspective="p").stated_bar is None
    blank = Advocate(id="a", name="n", constituent="c", perspective="p", stated_bar="  ")
    assert blank.stated_bar is None
    barred = Advocate(id="a", name="n", constituent="c", perspective="p", stated_bar=" Oppose X. ")
    assert barred.stated_bar == "Oppose X."


def test_a_persona_with_no_bar_keeps_the_digest_it_had_before_bars():
    # The digest as it was computed before advocates had a stated bar
    before_bars = hashlib.sha256(
        json.dumps(
            {"name": "n", "constituent": "c", "perspective": "p", "configuration_ref": None},
            sort_keys=True,
        ).encode()
    ).hexdigest()[:12]
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p")
    assert advocate.digest == before_bars
    assert advocate.persona().digest == before_bars


def test_the_stated_bar_is_part_of_the_persona():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p")
    no_bar = advocate.digest
    assert advocate.edit(stated_bar="Oppose a duplicate class.") is True
    assert advocate.version == 2
    assert advocate.digest != no_bar
    persona = advocate.persona()
    assert persona.stated_bar == "Oppose a duplicate class."
    assert persona.digest == advocate.digest


def test_clearing_the_stated_bar_is_an_edit_back_to_the_no_bar_digest():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p")
    no_bar = advocate.digest
    advocate.edit(stated_bar="Oppose a duplicate class.")
    assert advocate.edit(clear_stated_bar=True) is True
    assert (advocate.stated_bar, advocate.version, advocate.digest) == (None, 3, no_bar)
    assert advocate.edit(clear_stated_bar=True) is False
    with pytest.raises(ValueError):
        advocate.edit(stated_bar="x", clear_stated_bar=True)


def test_an_empty_stated_bar_on_edit_clears_it():
    advocate = Advocate(id="a", name="n", constituent="c", perspective="p", stated_bar="x")
    assert advocate.edit(stated_bar="  ") is True
    assert advocate.stated_bar is None


def test_the_service_creates_and_edits_the_stated_bar(service, repo):
    advocate = service.create("Critic", "readers", "Be terse.", stated_bar="Oppose jargon.")
    assert repo.get(advocate.id).stated_bar == "Oppose jargon."
    edited = service.update(advocate.id, stated_bar="Oppose undefined jargon.")
    assert (edited.stated_bar, edited.version) == ("Oppose undefined jargon.", 2)
    cleared = service.update(advocate.id, clear_stated_bar=True)
    assert (cleared.stated_bar, cleared.version) == (None, 3)
    assert service.update(advocate.id, name="Critic").version == 3


# ----------------------------------------------------------------- service


def test_create_stores_a_version_1_advocate(service, repo):
    advocate = _ontologist(service)
    assert repo.get(advocate.id) == advocate
    assert advocate.version == 1
    assert service.list_advocates() == [advocate]


def test_names_are_unique(service):
    _ontologist(service)
    with pytest.raises(DuplicateAdvocateError):
        _ontologist(service)


def test_update_stores_the_new_version(service, repo):
    advocate = _ontologist(service)
    updated = service.update(advocate.id, perspective="Cares about definitions.")
    assert updated.version == 2
    assert updated.digest != advocate.digest
    assert repo.get(advocate.id) == updated


def test_an_update_that_changes_nothing_keeps_the_version(service):
    advocate = _ontologist(service)
    assert service.update(advocate.id, name="Senior Ontologist").version == 1


def test_update_of_an_unknown_advocate_is_refused(service):
    with pytest.raises(AdvocateNotFoundError):
        service.update("nobody", name="x")


def test_retiring_takes_the_advocate_off_every_panel(service, repo):
    advocate = _ontologist(service)
    other = service.create("Newcomer", "a newcomer", "Wants plain words.")
    service.set_panel("t1", [advocate.id, other.id])
    service.set_panel("t2", [advocate.id])

    retired = service.retire(advocate.id)

    assert retired.retired
    assert retired.version == advocate.version
    assert retired.digest == advocate.digest
    assert [a.id for a in service.get_panel("t1")] == [other.id]
    assert service.get_panel("t2") == []
    assert repo.get(advocate.id).retired
    assert service.list_advocates() == [other]
    assert {a.id for a in service.list_advocates(include_retired=True)} == {advocate.id, other.id}


def test_retiring_twice_changes_nothing(service):
    advocate = _ontologist(service)
    first = service.retire(advocate.id)
    assert service.retire(advocate.id).retired_at == first.retired_at


def test_a_retired_advocate_cannot_be_edited_or_seated(service):
    advocate = _ontologist(service)
    service.retire(advocate.id)
    with pytest.raises(AdvocateRetiredError):
        service.update(advocate.id, name="Back")
    with pytest.raises(AdvocateRetiredError):
        service.set_panel("t1", [advocate.id])


def test_retiring_an_unknown_advocate_is_refused(service):
    with pytest.raises(AdvocateNotFoundError):
        service.retire("nobody")


def test_set_panel_replaces_it_and_seats_each_advocate_once(service):
    a = _ontologist(service)
    b = service.create("Architect", "system modellers", "Weighs structure.")
    assert [x.id for x in service.set_panel("t1", [a.id, b.id, a.id])] == [b.id, a.id]
    assert [x.id for x in service.set_panel("t1", [b.id])] == [b.id]
    assert service.set_panel("t1", []) == []


def test_panels_are_per_taxonomy(service):
    a = _ontologist(service)
    service.set_panel("t1", [a.id])
    assert service.get_panel("t2") == []


def test_a_panel_needs_a_taxonomy(service):
    a = _ontologist(service)
    with pytest.raises(EntityNotFoundError):
        service.set_panel("not-a-taxonomy", [a.id])
    with pytest.raises(EntityNotFoundError):
        service.get_panel("not-a-taxonomy")


def test_a_panel_needs_existing_advocates(service, repo):
    a = _ontologist(service)
    with pytest.raises(AdvocateNotFoundError):
        service.set_panel("t1", [a.id, "nobody"])
    assert repo.panels == {}


# ---------------------------------------------------------- who is asked


def test_a_review_asks_the_panel_unless_advocates_are_named(service):
    a = _ontologist(service)
    b = service.create("Architect", "system modellers", "Weighs structure.")
    service.set_panel("t1", [a.id])
    assert [x.id for x in service.advocates_to_ask("t1", None)] == [a.id]
    assert [x.id for x in service.advocates_to_ask("t1", [b.id, a.id, b.id])] == [b.id, a.id]


def test_hit_rate_is_real_defects_over_judged_claims_and_none_before_any_is_judged():
    assert HitRate().judged == 0 and HitRate().rate is None
    rate = HitRate(real_defect=1, works_as_designed=2, judgment_call=1, out_of_scope=0)
    assert rate.judged == 4 and rate.rate == 0.25
    assert rate + HitRate(real_defect=3) == HitRate(4, 2, 1, 0)


def test_the_service_gives_the_hit_rates_its_repository_counts(service, repo):
    a = _ontologist(service)
    assert service.hit_rates() == {}
    repo.judged[a.id] = {1: HitRate(real_defect=2)}
    assert service.hit_rates() == {a.id: {1: HitRate(real_defect=2)}}


def test_a_review_with_nobody_to_ask_is_refused(service):
    a = _ontologist(service)
    with pytest.raises(EmptyPanelError):
        service.advocates_to_ask("t1", None)
    with pytest.raises(EntityNotFoundError):
        service.advocates_to_ask("not-a-taxonomy", None)
    with pytest.raises(AdvocateNotFoundError):
        service.advocates_to_ask("t1", ["nobody"])
    service.retire(a.id)
    with pytest.raises(AdvocateRetiredError):
        service.advocates_to_ask("t1", [a.id])
