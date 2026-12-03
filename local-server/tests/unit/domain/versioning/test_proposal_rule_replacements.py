"""
Unit tests (#1867): a delete, merge, split or rename that would orphan a mapping
rule gets a retarget per replacement candidate (successor, parent, same-named
entity), each with what the rule would then match. Fake ports only.
"""

import pytest

from domain.mapping.effect import MatchKind
from domain.mapping.fixes import FixKind, ReplacementBasis
from domain.ontology.value_objects import DataPropertyValue
from domain.versioning.proposals import OperationDraft
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from tests.unit.domain.versioning.test_proposal_mapping_fixes import World, only_uses


class ReplacementWorld(World):
    def __init__(self):
        super().__init__()
        o = self.ontology
        scheme_id = self.persona.concept_scheme_id
        # Persona sits under Party; another scheme has its own "Persona"
        self.party = o.create_class(scheme_id, "Party", identifier="party")
        o.move_class(self.persona.id, self.party.id)
        other = o.create_scheme(taxonomy_id=self.dr.id, title="Motivation", identifier="motive")
        self.twin = o.create_class(other.id, "Persona", identifier="persona_m")
        for title, kind in (("Ana", "human"), ("Bob", "human"), ("Robo", "bot")):
            o.create_individual(
                self.actor.id, title, data_properties=[DataPropertyValue("kind", kind)]
            )
        o.create_individual(self.party.id, "Acme")


@pytest.fixture()
def world():
    return ReplacementWorld()


def retargets(use):
    return [f for f in use.suggested_fixes if f.kind is FixKind.RETARGET_RULE]


def test_a_merge_offers_the_successor_parent_and_same_named_class(world):
    proposal = world.propose(
        OperationDraft(1, T.DELETE, K.CLASS, target_id=world.persona.id, replacement=world.actor.id)
    )
    (use,) = only_uses(world, proposal)
    found = [(f.basis, f.replacement_id) for f in retargets(use)]
    assert found == [
        (ReplacementBasis.SUCCESSOR, world.actor.id),
        (ReplacementBasis.PARENT, world.party.id),
        (ReplacementBasis.SAME_NAME, world.twin.id),
    ]
    merged = retargets(use)[0]
    assert merged.fields["params"]["source_class"] == world.actor.id
    assert merged.effect.matches is MatchKind.INDIVIDUALS
    assert merged.effect.count == 3
    assert {m.title for m in merged.effect.sample} == {"Ana", "Bob", "Robo"}
    assert retargets(use)[1].effect.count == 1  # the parent's one individual
    assert use.suggested_fixes[-1].kind is FixKind.DELETE_RULE
    assert use.suggested_fixes[-1].effect is None


def test_a_rename_offers_the_new_class_which_matches_nothing_yet(world):
    proposal = world.propose(
        OperationDraft(
            1,
            T.CREATE,
            K.CLASS,
            ref="role",
            fields={"concept_scheme_id": world.persona.concept_scheme_id, "title": "Role"},
        ),
        OperationDraft(2, T.DELETE, K.CLASS, target_id=world.persona.id, replacement="$role"),
    )
    (use,) = only_uses(world, proposal)
    renamed = retargets(use)[0]
    assert (renamed.basis, renamed.replacement_id) == (ReplacementBasis.SUCCESSOR, "$role")
    assert renamed.effect.names_new and renamed.effect.count == 0


def test_a_split_offers_the_part_it_names_and_the_others_by_name(world):
    scheme_id = world.persona.concept_scheme_id
    proposal = world.propose(
        OperationDraft(
            1,
            T.CREATE,
            K.CLASS,
            ref="user",
            fields={"concept_scheme_id": scheme_id, "title": "User"},
        ),
        OperationDraft(
            2,
            T.CREATE,
            K.CLASS,
            ref="persona_new",
            fields={"concept_scheme_id": scheme_id, "title": "Persona", "identifier": "persona"},
        ),
        OperationDraft(3, T.DELETE, K.CLASS, target_id=world.persona.id, replacement="$user"),
    )
    (use,) = only_uses(world, proposal)
    found = [(f.basis, f.replacement_id) for f in retargets(use)]
    assert (ReplacementBasis.SUCCESSOR, "$user") in found
    assert (ReplacementBasis.SAME_NAME, "$persona_new") in found


def test_a_delete_naming_nothing_still_offers_its_parent(world):
    proposal = world.propose(OperationDraft(1, T.DELETE, K.CLASS, target_id=world.persona.id))
    (use,) = only_uses(world, proposal)
    assert [f.basis for f in retargets(use)] == [
        ReplacementBasis.PARENT,
        ReplacementBasis.SAME_NAME,
    ]


def test_a_candidate_the_proposal_also_deletes_is_never_offered(world):
    proposal = world.propose(
        OperationDraft(1, T.DELETE, K.CLASS, target_id=world.twin.id),
        OperationDraft(2, T.DELETE, K.CLASS, target_id=world.persona.id),
    )
    (use,) = only_uses(world, proposal)
    assert [f.replacement_id for f in retargets(use)] == [world.party.id]


def test_a_guarded_rule_counts_only_what_passes_its_guard(world):
    proposal = world.propose(
        OperationDraft(
            1, T.UPDATE, K.ATTRIBUTE, target_id=world.kind.id, fields={"allowed_values": ["human"]}
        )
    )
    (use,) = only_uses(world, proposal)
    narrowed = use.suggested_fixes[0]
    assert narrowed.kind is FixKind.NARROW_GUARD
    assert narrowed.effect.count == 2  # Ana and Bob; Robo is a bot


def test_a_same_named_create_after_the_delete_is_not_offered_and_keeps_the_early_seq(world):
    """A fix naming a later create couldn't apply before the delete; it must not push the
    rule's other fixes past the delete either (review of PR #1930)."""
    proposal = world.propose(
        OperationDraft(2, T.DELETE, K.CLASS, target_id=world.persona.id),
        OperationDraft(
            3,
            T.CREATE,
            K.CLASS,
            ref="p2",
            fields={"concept_scheme_id": world.persona.concept_scheme_id, "title": "Persona"},
        ),
    )
    (use,) = only_uses(world, proposal)
    assert "$p2" not in [f.replacement_id for f in retargets(use)]
    assert {(f.seq, f.before_seq) for f in use.suggested_fixes} == {(1, 2)}


def test_the_auto_apply_check_needs_no_fixes(world):
    proposal = world.propose(OperationDraft(1, T.DELETE, K.CLASS, target_id=world.persona.id))
    (uses,) = world.service.mapping_uses(proposal, with_fixes=False).values()
    assert uses and all(u.suggested_fixes == () for u in uses)
