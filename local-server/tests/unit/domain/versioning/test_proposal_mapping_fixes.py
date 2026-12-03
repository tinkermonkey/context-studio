"""
Unit tests (#1871): a proposal's review suggests the fixes for the mapping rules
its changes would orphan, with the seq each fix takes. Fake ports only.
"""

from contextlib import contextmanager

import pytest

from domain.mapping.fixes import FixKind
from domain.mapping.services import MappingService
from domain.ontology.services import OntologyService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.proposals import ProposalSource
from domain.versioning.revert_service import RevertResult
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_mapping_repository import FakeMappingRepository
from tests.fakes.fake_ontology_repository import FakeOntologyRepository
from tests.fakes.fake_proposal_repository import FakeChangeProposalRepository


class StubRevertService:
    def revert_with_summary(self, run_id, on_reverted=None):
        result = RevertResult(run_id=run_id, events_reverted=0)
        if on_reverted is not None:
            on_reverted(result)
        return result


class NoScope:
    @contextmanager
    def atomic(self):
        yield


class World:
    def __init__(self):
        repo = FakeOntologyRepository()
        o = self.ontology = OntologyService(repo, FakeEmbeddingService(), FakeEventPublisher())
        self.mappings = MappingService(FakeMappingRepository(), repo)
        self.service = ProposalService(
            FakeChangeProposalRepository(),
            o,
            repo,
            StubRevertService(),
            transaction_scope=NoScope(),
            mapping_service=self.mappings,
        )
        self.dr = o.create_taxonomy(title="DR spec", identifier="dr_spec")
        scheme = o.create_scheme(taxonomy_id=self.dr.id, title="Security", identifier="security")
        self.actor = o.create_class(scheme.id, "Actor", identifier="actor")
        self.persona = o.create_class(scheme.id, "Persona", identifier="persona")
        self.kind = o.create_attribute_definition(
            self.actor.id, "kind", "Kind", "string", allowed_values=["human", "system", "bot"]
        )
        self.c4 = o.create_taxonomy(title="C4", identifier="c4")
        c4_scheme = o.create_scheme(taxonomy_id=self.c4.id, title="C4", identifier="c4_scheme")
        self.person = o.create_class(c4_scheme.id, "Person", identifier="person")
        self.mapping = self.mappings.create_mapping(
            identifier="c4",
            title="DR spec as C4",
            source_taxonomy_id=self.dr.id,
            target_taxonomy_id=self.c4.id,
            settings={"merge_by_name": [self.person.id]},
        )
        self.persona_rule = self.mappings.create_rule(
            mapping_id=self.mapping.id,
            kind="element",
            params={"source_class": self.persona.id, "target_class": self.person.id},
        )
        self.guarded_rule = self.mappings.create_rule(
            mapping_id=self.mapping.id,
            kind="element",
            params={
                "source_class": self.actor.id,
                "target_class": self.person.id,
                "when": {"attribute": self.kind.id, "in": ["human", "bot"]},
            },
        )

    def propose(self, *drafts, taxonomy_id=None):
        return self.service.propose(
            taxonomy_id or self.dr.id, "Change", list(drafts), ProposalSource.MCP
        )


@pytest.fixture()
def world():
    return World()


def only_uses(world, proposal):
    (uses,) = world.service.mapping_uses(proposal).values()
    return uses


def test_a_blocked_delete_gets_a_fix_for_each_use_with_a_free_seq_ahead(world):
    proposal = world.propose(
        OperationDraft(1, T.UPDATE, K.CLASS, target_id=world.actor.id, fields={"title": "A"}),
        OperationDraft(3, T.DELETE, K.CLASS, target_id=world.persona.id),
    )
    (use,) = only_uses(world, proposal)
    assert [f.kind for f in use.suggested_fixes] == [FixKind.DELETE_RULE]
    (fix,) = use.suggested_fixes
    assert (fix.seq, fix.before_seq, fix.target_id) == (2, 3, world.persona_rule.id)


def test_a_replacement_the_delete_names_is_offered_as_a_retarget(world):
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
    retarget, delete = use.suggested_fixes
    assert (retarget.kind, delete.kind) == (FixKind.RETARGET_RULE, FixKind.DELETE_RULE)
    assert retarget.fields["params"]["source_class"] == "$role"
    # Seq 0 is free but comes before the create: the fix goes after the last seq instead.
    assert retarget.seq == delete.seq == 3


def test_removing_a_guarded_value_suggests_narrowing_the_guard(world):
    proposal = world.propose(
        OperationDraft(
            1, T.UPDATE, K.ATTRIBUTE, target_id=world.kind.id, fields={"allowed_values": ["human"]}
        )
    )
    (use,) = only_uses(world, proposal)
    narrow, delete = use.suggested_fixes
    assert narrow.kind is FixKind.NARROW_GUARD and delete.kind is FixKind.DELETE_RULE
    assert narrow.fields["params"]["when"] == {"attribute": world.kind.id, "in": ["human"]}
    assert narrow.seq == 0


def test_another_taxonomys_settings_get_a_fix_without_a_seq(world):
    proposal = world.propose(
        OperationDraft(1, T.DELETE, K.CLASS, target_id=world.person.id), taxonomy_id=world.c4.id
    )
    uses = only_uses(world, proposal)
    settings = [u for u in uses if u.rule_id is None]
    (fix,) = settings[0].suggested_fixes
    assert fix.kind is FixKind.EDIT_SETTINGS and fix.seq is None
    assert fix.taxonomy_id == world.dr.id and fix.fields == {"settings": {}}
    assert all(u.suggested_fixes for u in uses)


def test_two_rules_blocking_one_change_take_different_seqs(world):
    proposal = world.propose(
        OperationDraft(5, T.DELETE, K.CLASS, target_id=world.person.id), taxonomy_id=world.c4.id
    )
    # Proposed on C4, the rules are DR's: no seqs. On DR, the delete of actor blocks one rule.
    assert all(f.seq is None for u in only_uses(world, proposal) for f in u.suggested_fixes)
    world.mappings.create_rule(
        mapping_id=world.mapping.id,
        kind="element",
        params={"source_class": world.actor.id, "target_class": world.person.id},
    )
    proposal = world.propose(OperationDraft(5, T.DELETE, K.CLASS, target_id=world.actor.id))
    uses = only_uses(world, proposal)
    seqs = {u.rule_id: u.suggested_fixes[0].seq for u in uses}
    assert sorted(seqs.values()) == [3, 4]


def test_a_use_the_proposal_already_fixes_gets_no_suggestion(world):
    proposal = world.propose(
        OperationDraft(1, T.DELETE, K.MAPPING_RULE, target_id=world.persona_rule.id),
        OperationDraft(2, T.DELETE, K.CLASS, target_id=world.persona.id),
    )
    (use,) = only_uses(world, proposal)
    assert use.fixed_by_seq == 1 and use.suggested_fixes == ()


def test_two_deletes_naming_one_setting_each_get_a_fix_that_names_neither(world):
    system = world.ontology.create_class(
        world.person.concept_scheme_id, "System", identifier="system"
    )
    mapping = world.mappings.create_mapping(
        identifier="c4_merged",
        title="DR spec as C4, merged",
        source_taxonomy_id=world.dr.id,
        target_taxonomy_id=world.c4.id,
        settings={"merge_by_name": [world.person.id, system.id]},
    )
    proposal = world.propose(
        OperationDraft(1, T.DELETE, K.CLASS, target_id=world.person.id),
        OperationDraft(2, T.DELETE, K.CLASS, target_id=system.id),
        taxonomy_id=world.c4.id,
    )
    settings = [
        u
        for uses in world.service.mapping_uses(proposal).values()
        for u in uses
        if u.rule_id is None and u.mapping_id == mapping.id
    ]
    assert len(settings) == 2
    # Each fix leaves out both classes: neither puts back what the other delete removes
    assert all(u.suggested_fixes[0].fields == {"settings": {}} for u in settings)


def test_a_rule_two_deletes_name_gets_one_seq_ahead_of_both(world):
    # The guarded rule names actor (its source class) and kind (its guard)
    proposal = world.propose(
        OperationDraft(3, T.DELETE, K.ATTRIBUTE, target_id=world.kind.id),
        OperationDraft(6, T.DELETE, K.CLASS, target_id=world.actor.id),
    )
    uses = [
        u
        for found in world.service.mapping_uses(proposal).values()
        for u in found
        if u.rule_id == world.guarded_rule.id
    ]
    fixes = [f for u in uses for f in u.suggested_fixes]
    assert {f.before_seq for f in fixes} == {3, 6}
    # Dropping the guard alone would still name actor: only the delete is offered, once seq
    assert {f.kind for f in fixes} == {FixKind.DELETE_RULE}
    assert {f.seq for f in fixes} == {2}
