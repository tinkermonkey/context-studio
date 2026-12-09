"""
Integration tests (#1752): mapping and mapping rule operations on proposals,
over real SQLite wired as in app.py. A mapping's changes are proposed on its
source taxonomy, checked against both taxonomies when proposed, applied
through MappingService under the proposal's run, and undone by reverting it.
"""

import json
import tempfile
import time
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.chat.proposal_tools import build_proposal_tools
from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.mapping_repo import SQLiteMappingRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.mapping.services import MappingService
from domain.ontology.exceptions import EntityInUseError
from domain.ontology.services import OntologyService
from domain.versioning.exceptions import (
    ProposalValidationError,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    ChangeScope,
    OperationDraft,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
)
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.utils.reverted_proposals import revert
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


class World:
    """Two taxonomies, a mapping service and a proposal service, as app.py wires them."""

    def __init__(self, session_factory):
        shared = SharedSessionFactory(session_factory)
        self.repo = SQLiteOntologyRepository(session_factory=shared)
        self.changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, self.changes)
        self.ontology = OntologyService(self.repo, FakeEmbeddingService(), publisher)
        self.mapping_repo = SQLiteMappingRepository(shared)
        self.mappings = MappingService(self.mapping_repo, self.repo, publisher)
        self.service = ProposalService(
            SQLiteChangeProposalRepository(shared),
            self.ontology,
            self.repo,
            RevertService(
                change_repo=self.changes,
                ontology_repo=self.repo,
                transaction_scope=SqliteTransactionScope(shared),
                mapping_repo=self.mapping_repo,
            ),
            transaction_scope=SqliteTransactionScope(shared),
            mapping_service=self.mappings,
        )
        o = self.ontology
        self.dr = o.create_taxonomy(title="DR spec", identifier="dr_spec")
        dr_scheme = o.create_scheme(taxonomy_id=self.dr.id, title="Security", identifier="security")
        self.actor = o.create_class(dr_scheme.id, "Actor", identifier="actor")
        self.persona = o.create_class(dr_scheme.id, "Persona", identifier="persona")
        self.actor_type = o.create_attribute_definition(
            self.actor.id, "type", "Type", "string", allowed_values=["human", "system"]
        )
        self.serves = o.create_predicate(self.dr.id, "serves")
        self.c4 = o.create_taxonomy(title="C4", identifier="c4")
        c4_scheme = o.create_scheme(taxonomy_id=self.c4.id, title="C4", identifier="c4_scheme")
        self.person = o.create_class(c4_scheme.id, "Person", identifier="person")
        self.external = o.create_class(
            c4_scheme.id, "External system", identifier="external_system"
        )
        self.uses = o.create_predicate(self.c4.id, "uses")

    def element(self, source, target, **extra):
        return {"source_class": source, "target_class": target, **extra}

    def propose(self, *drafts, taxonomy_id=None):
        return self.service.propose(
            taxonomy_id or self.dr.id, "C4 mapping", list(drafts), ProposalSource.MCP
        )

    def apply_all(self, proposal):
        return self.service.apply(proposal.id, [o.id for o in proposal.operations])

    def mapping_draft(self, seq=1, ref="c4", **fields):
        return OperationDraft(
            seq,
            T.CREATE,
            K.MAPPING,
            ref=ref,
            fields={
                "identifier": "c4",
                "title": "DR spec as C4",
                "target_taxonomy_id": self.c4.id,
                **fields,
            },
        )

    def rule_draft(self, seq, params, mapping="$c4", kind="element", **fields):
        return OperationDraft(
            seq,
            T.CREATE,
            K.MAPPING_RULE,
            fields={"mapping_id": mapping, "kind": kind, "params": params, **fields},
        )

    def a_mapping(self):
        """A stored mapping with two element rules (persona, then human actor)."""
        proposal = self.propose(
            self.mapping_draft(),
            self.rule_draft(2, self.element(self.persona.id, self.person.id)),
            self.rule_draft(
                3,
                self.element(
                    self.actor.id,
                    self.person.id,
                    when={"attribute": self.actor_type.id, "in": ["human"]},
                ),
            ),
        )
        applied = self.apply_all(proposal)
        assert all(o.status is OperationStatus.APPLIED for o in applied.operations), [
            o.reason for o in applied.operations
        ]
        mapping_id = applied.operations[0].result_entity_id
        return self.mapping_repo.get_mapping(mapping_id), self.mapping_repo.list_rules(mapping_id)


@pytest.fixture()
def world(session_factory):
    return World(session_factory)


def errors_of(excinfo):
    return {(e.seq, e.code) for e in excinfo.value.errors}


def test_a_mapping_and_its_rules_land_together_and_revert_away(world):
    proposal = world.propose(
        world.mapping_draft(settings={"merge_by_name": [world.person.id]}),
        world.rule_draft(2, world.element(world.persona.id, world.person.id)),
        world.rule_draft(
            3,
            {"predicate": world.serves.id, "target_relation": world.uses.id, "direction": "flip"},
            kind="relationship",
            identifier="serves-reads-uses",
            curation={"justification": "semapv:ManualMappingCuration", "confidence": 0.9},
        ),
    )
    assert [o.scope for o in proposal.operations] == [ChangeScope.ADDITIVE] * 3

    applied = world.apply_all(proposal)
    assert {o.status for o in applied.operations} == {OperationStatus.APPLIED}
    mapping = world.mapping_repo.get_mapping(applied.operations[0].result_entity_id)
    assert (mapping.source_taxonomy_id, mapping.target_taxonomy_id) == (world.dr.id, world.c4.id)
    rules = world.mapping_repo.list_rules(mapping.id)
    assert [(r.kind.value, r.position) for r in rules] == [("element", 0), ("relationship", 0)]
    assert rules[1].curation.confidence == 0.9
    events = world.changes.get_changes(batch_run_id=proposal.id, limit=None).events
    assert {e.entity_type for e in events} == {"mapping", "mapping_rule"}

    revert(world.service, proposal.id)
    assert world.mapping_repo.get_mapping(mapping.id) is None
    assert world.mapping_repo.rules_referencing(world.persona.id) == []
    assert world.service.get(proposal.id).status is ProposalStatus.REVERSED


def test_a_new_class_and_the_rule_mapping_it_land_together(world):
    mapping, _ = world.a_mapping()
    scheme = world.repo.get_class(world.actor.id).concept_scheme_id
    proposal = world.propose(
        OperationDraft(
            1,
            T.CREATE,
            K.CLASS,
            ref="role",
            fields={"concept_scheme_id": scheme, "title": "Business role"},
        ),
        world.rule_draft(2, world.element("$role", world.person.id), mapping=mapping.id),
    )
    applied = world.apply_all(proposal)
    role_id = applied.operations[0].result_entity_id
    rule = world.mapping_repo.get_rule(applied.operations[1].result_entity_id)
    assert rule.params["source_class"] == role_id
    assert [r.id for r in world.mapping_repo.rules_referencing(role_id)] == [rule.id]


def test_update_scopes(world):
    _, rules = world.a_mapping()
    guarded = rules[1]
    label_rule = world.mappings.create_rule(
        mapping_id=guarded.mapping_id,
        kind="relationship",
        params={
            "predicate": world.serves.id,
            "target_relation": world.uses.id,
            "direction": "flip",
            "label": "uses",
        },
    )
    proposal = world.propose(
        OperationDraft(1, T.UPDATE, K.MAPPING_RULE, guarded.id, fields={"description": "Why"}),
        OperationDraft(
            2,
            T.UPDATE,
            K.MAPPING_RULE,
            label_rule.id,
            fields={"params": {**label_rule.params, "label": "is used by"}},
        ),
        OperationDraft(
            3,
            T.UPDATE,
            K.MAPPING_RULE,
            guarded.id,
            fields={"params": {**guarded.params, "target_class": world.external.id}},
        ),
    )
    assert [o.scope for o in proposal.operations] == [
        ChangeScope.EDITORIAL,
        ChangeScope.EDITORIAL,
        ChangeScope.BREAKING,
    ]
    world.apply_all(proposal)
    assert world.mapping_repo.get_rule(guarded.id).params["target_class"] == world.external.id
    assert world.mapping_repo.get_rule(guarded.id).description == "Why"

    revert(world.service, proposal.id)
    restored = world.mapping_repo.get_rule(guarded.id)
    assert (restored.params, restored.description) == (guarded.params, None)
    assert world.mapping_repo.get_rule(label_rule.id).params["label"] == "uses"


def test_a_move_reorders_and_reverting_puts_the_order_back(world):
    _, rules = world.a_mapping()
    proposal = world.propose(
        OperationDraft(1, T.MOVE, K.MAPPING_RULE, rules[1].id, fields={"position": 0})
    )
    assert proposal.operations[0].scope is ChangeScope.BREAKING
    world.apply_all(proposal)
    order = [r.id for r in world.mapping_repo.list_rules(rules[0].mapping_id)]
    assert order == [rules[1].id, rules[0].id]

    revert(world.service, proposal.id)
    after = world.mapping_repo.list_rules(rules[0].mapping_id)
    assert [(r.id, r.position) for r in after] == [(rules[0].id, 0), (rules[1].id, 1)]


def test_a_rule_added_at_a_position_moves_the_rest_down(world):
    mapping, rules = world.a_mapping()
    proposal = world.propose(
        world.rule_draft(
            1, world.element(world.actor.id, world.external.id), mapping=mapping.id, position=0
        )
    )
    new_id = world.apply_all(proposal).operations[0].result_entity_id
    assert [r.id for r in world.mapping_repo.list_rules(mapping.id)] == [
        new_id,
        rules[0].id,
        rules[1].id,
    ]
    revert(world.service, proposal.id)
    assert [(r.id, r.position) for r in world.mapping_repo.list_rules(mapping.id)] == [
        (rules[0].id, 0),
        (rules[1].id, 1),
    ]


async def test_a_rule_proposed_over_mcp_lands_at_its_position(world):
    """#1962: element rules are first match wins, so a guarded rule goes ahead by position."""
    mapping, rules = world.a_mapping()
    tool = next(
        t
        for t in build_proposal_tools(world.service, ProposalSource.MCP)
        if t.spec.name == "propose_changes"
    )
    outcome = await tool.execute(
        {
            "taxonomy_id": world.dr.id,
            "title": "Guarded rule first",
            "operations": [
                {
                    "seq": 1,
                    "op": "create",
                    "kind": "mapping_rule",
                    "fields": {
                        "mapping_id": mapping.id,
                        "kind": "element",
                        "params": world.element(world.actor.id, world.external.id),
                        "position": 1,
                    },
                }
            ],
        }
    )
    stored = json.loads(outcome.content)
    assert stored["stored"] is True, stored
    proposal = world.service.get(stored["id"])
    assert proposal.operations[0].fields["position"] == 1

    new_id = world.apply_all(proposal).operations[0].result_entity_id
    assert [r.id for r in world.mapping_repo.list_rules(mapping.id)] == [
        rules[0].id,
        new_id,
        rules[1].id,
    ]


def test_deleting_a_mapping_reverts_with_its_rules(world):
    mapping, rules = world.a_mapping()
    proposal = world.propose(OperationDraft(1, T.DELETE, K.MAPPING, mapping.id))
    assert proposal.operations[0].scope is ChangeScope.BREAKING
    world.apply_all(proposal)
    assert world.mapping_repo.get_mapping(mapping.id) is None

    revert(world.service, proposal.id)
    assert world.mapping_repo.get_mapping(mapping.id) == mapping
    assert world.mapping_repo.list_rules(mapping.id) == rules


def test_deleting_a_rule_closes_the_gap_and_reverts(world):
    mapping, rules = world.a_mapping()
    proposal = world.propose(OperationDraft(1, T.DELETE, K.MAPPING_RULE, rules[0].id))
    world.apply_all(proposal)
    left = world.mapping_repo.list_rules(mapping.id)
    assert [(r.id, r.position) for r in left] == [(rules[1].id, 0)]

    revert(world.service, proposal.id)
    assert [(r.id, r.position) for r in world.mapping_repo.list_rules(mapping.id)] == [
        (rules[0].id, 0),
        (rules[1].id, 1),
    ]


def test_settings_update_and_revert(world):
    mapping, _ = world.a_mapping()
    proposal = world.propose(
        OperationDraft(
            1,
            T.UPDATE,
            K.MAPPING,
            mapping.id,
            fields={"settings": {"fold_depth": 3}, "title": "C4 view"},
        )
    )
    assert proposal.operations[0].scope is ChangeScope.BREAKING
    world.apply_all(proposal)
    assert world.mapping_repo.get_mapping(mapping.id).settings == {"fold_depth": 3}
    revert(world.service, proposal.id)
    restored = world.mapping_repo.get_mapping(mapping.id)
    assert (restored.title, restored.settings) == (mapping.title, mapping.settings)


def test_rejecting_a_rule_changes_nothing(world):
    mapping, rules = world.a_mapping()
    proposal = world.propose(OperationDraft(1, T.DELETE, K.MAPPING_RULE, rules[0].id))
    world.service.reject(proposal.id, [proposal.operations[0].id], note="keep it")
    assert world.mapping_repo.list_rules(mapping.id) == rules


def test_amending_a_rule_rechecks_it(world):
    mapping, _ = world.a_mapping()
    proposal = world.propose(
        world.rule_draft(1, world.element(world.actor.id, world.external.id), mapping=mapping.id)
    )
    with pytest.raises(ProposalValidationError) as excinfo:
        world.service.amend(
            proposal.id,
            replace=[
                world.rule_draft(
                    1, world.element(world.person.id, world.external.id), mapping=mapping.id
                )
            ],
        )
    assert errors_of(excinfo) == {(1, "invalid_reference")}
    amended = world.service.amend(
        proposal.id,
        replace=[
            world.rule_draft(
                1, world.element(world.persona.id, world.external.id), mapping=mapping.id
            )
        ],
    )
    rule_id = world.apply_all(amended).operations[0].result_entity_id
    assert world.mapping_repo.get_rule(rule_id).params["source_class"] == world.persona.id


def test_a_stale_update_fails_when_applied(world):
    _, rules = world.a_mapping()
    proposal = world.propose(
        OperationDraft(1, T.UPDATE, K.MAPPING_RULE, rules[0].id, fields={"description": "A"})
    )
    world.mappings.update_rule(rules[0].id, description="B")
    result = world.apply_all(proposal).operations[0]
    assert result.status is OperationStatus.FAILED
    assert result.reason.startswith("target_changed")


def test_reverting_a_mapping_a_later_rule_is_on_proposes_deleting_it(world):
    """The reversal deletes the mapping like any delete, with every rule on it."""
    mapping, _ = world.a_mapping()
    created = world.changes.get_changes(entity_id=mapping.id, limit=None).events[0].batch_run_id
    time.sleep(0.01)
    world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="identity",
        params={"predicate": world.serves.id, "target_class": world.person.id},
    )
    reversal = world.service.propose_reversal(created)
    assert (reversal.operations[-1].op, reversal.operations[-1].kind) == (T.DELETE, K.MAPPING)
    assert world.mapping_repo.get_mapping(mapping.id) is not None


class TestRefusals:
    def test_wrong_side_wrong_kind_missing_and_guard_values(self, world):
        mapping, _ = world.a_mapping()
        drafts = [
            # a target class as the source class
            world.element(world.person.id, world.external.id),
            # a predicate where a class goes
            world.element(world.serves.id, world.person.id),
            # nothing by that id
            world.element("no-such-class", world.person.id),
            # a value the attribute doesn't allow
            world.element(
                world.actor.id,
                world.person.id,
                when={"attribute": world.actor_type.id, "in": ["robot"]},
            ),
        ]
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                *(world.rule_draft(i, p, mapping=mapping.id) for i, p in enumerate(drafts, 1))
            )
        assert errors_of(excinfo) == {(i, "invalid_reference") for i in range(1, 5)}
        messages = " ".join(e.message for e in excinfo.value.errors)
        assert "not in the source taxonomy" in messages
        assert "doesn't allow robot" in messages

    def test_malformed_params_and_unknown_refs(self, world):
        mapping, _ = world.a_mapping()
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                world.rule_draft(1, {"source_class": world.actor.id}, mapping=mapping.id),
                world.rule_draft(2, world.element("$nope", world.person.id), mapping=mapping.id),
                world.rule_draft(3, {}, mapping=mapping.id, kind="nonsense"),
                world.rule_draft(4, [], mapping=mapping.id),
            )
        assert errors_of(excinfo) == {
            (1, "invalid"),
            (2, "unknown_ref"),
            (3, "invalid"),
            (4, "missing_field"),
        }

    def test_a_ref_of_the_wrong_kind(self, world):
        mapping, _ = world.a_mapping()
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                OperationDraft(1, T.CREATE, K.PREDICATE, ref="p", fields={"identifier": "owns"}),
                world.rule_draft(2, world.element("$p", world.person.id), mapping=mapping.id),
            )
        assert errors_of(excinfo) == {(2, "invalid")}

    def test_a_mapping_is_proposed_on_its_source_taxonomy(self, world):
        mapping, rules = world.a_mapping()
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                OperationDraft(1, T.DELETE, K.MAPPING_RULE, rules[0].id),
                OperationDraft(2, T.UPDATE, K.MAPPING, mapping.id, fields={"title": "X"}),
                taxonomy_id=world.c4.id,
            )
        assert errors_of(excinfo) == {(1, "wrong_taxonomy"), (2, "wrong_taxonomy")}

    def test_mapping_creates(self, world):
        world.a_mapping()
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                world.mapping_draft(1, ref="a"),
                world.mapping_draft(2, ref="b", identifier="self", target_taxonomy_id=world.dr.id),
                world.mapping_draft(3, ref="c", identifier="deep", settings={"fold_depth": 0}),
                world.mapping_draft(
                    4, ref="d", identifier="merged", settings={"merge_by_name": [world.actor.id]}
                ),
            )
        assert errors_of(excinfo) == {
            (1, "duplicate"),
            (2, "invalid"),
            (3, "invalid"),
            (4, "invalid_reference"),
        }

    def test_rule_fields(self, world):
        mapping, rules = world.a_mapping()
        params = world.element(world.persona.id, world.external.id)
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                world.rule_draft(1, params, mapping=mapping.id, position=-1),
                OperationDraft(
                    2, T.UPDATE, K.MAPPING_RULE, rules[0].id, fields={"kind": "identity"}
                ),
                OperationDraft(3, T.MOVE, K.MAPPING_RULE, rules[0].id, fields={"params": {}}),
                OperationDraft(
                    4, T.UPDATE, K.MAPPING_RULE, rules[1].id, fields={"curation": {"x": 1}}
                ),
            )
        assert errors_of(excinfo) == {
            (1, "invalid"),
            (2, "unknown_field"),
            (3, "invalid"),
            (4, "invalid"),
        }

    def test_rule_identifier_is_unique_in_its_mapping(self, world):
        mapping, _ = world.a_mapping()
        world.mappings.create_rule(
            mapping_id=mapping.id,
            kind="identity",
            params={"predicate": world.serves.id, "target_class": world.person.id},
            identifier="same",
        )
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                world.rule_draft(
                    1,
                    {"predicate": world.serves.id, "target_class": world.person.id},
                    mapping=mapping.id,
                    kind="identity",
                    identifier="same",
                )
            )
        assert errors_of(excinfo) == {(1, "duplicate")}


class TestReviewFixes:
    """Found in review of PR #1760."""

    def test_a_dollar_label_is_text_and_a_settings_ref_resolves(self, world):
        mapping, _ = world.a_mapping()
        scheme = world.repo.get_class(world.person.id).concept_scheme_id
        proposal = world.propose(
            OperationDraft(
                1,
                T.CREATE,
                K.CLASS,
                ref="sys",
                fields={"concept_scheme_id": scheme, "title": "Software system"},
            ),
            world.rule_draft(
                2,
                {
                    "predicate": world.serves.id,
                    "target_relation": world.uses.id,
                    "direction": "flip",
                    "label": "$costs",
                },
                mapping=mapping.id,
                kind="relationship",
            ),
            OperationDraft(
                3,
                T.UPDATE,
                K.MAPPING,
                target_id=mapping.id,
                fields={"settings": {"merge_by_name": ["$sys"]}},
            ),
        )
        applied = world.apply_all(proposal)
        assert [o.status for o in applied.operations] == [OperationStatus.APPLIED] * 3, [
            o.reason for o in applied.operations
        ]
        system_id = applied.operations[0].result_entity_id
        rule = world.mapping_repo.get_rule(applied.operations[1].result_entity_id)
        assert rule.params["label"] == "$costs"
        assert world.mapping_repo.get_mapping(mapping.id).settings == {"merge_by_name": [system_id]}

    def test_a_mapping_create_may_name_a_class_the_proposal_creates(self, world):
        scheme = world.repo.get_class(world.person.id).concept_scheme_id
        proposal = world.propose(
            OperationDraft(
                1,
                T.CREATE,
                K.CLASS,
                ref="sys",
                fields={"concept_scheme_id": scheme, "title": "Software system"},
            ),
            world.mapping_draft(2, settings={"merge_by_name": ["$sys"]}),
            taxonomy_id=world.dr.id,
        )
        applied = world.apply_all(proposal)
        assert all(o.status is OperationStatus.APPLIED for o in applied.operations), [
            o.reason for o in applied.operations
        ]

    def test_bad_curation_is_refused_when_proposed(self, world):
        mapping, _ = world.a_mapping()
        params = world.element(world.persona.id, world.external.id)
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                world.rule_draft(1, params, mapping=mapping.id, curation={"confidence": "high"}),
                world.rule_draft(
                    2, params, mapping=mapping.id, curation={"mapping_date": 20261129}
                ),
                world.rule_draft(
                    3, params, mapping=mapping.id, curation={"mapping_date": "yesterday"}
                ),
            )
        assert errors_of(excinfo) == {(1, "invalid"), (2, "invalid"), (3, "invalid")}

    def test_two_creates_cant_claim_one_identifier(self, world):
        mapping, _ = world.a_mapping()
        params = {"predicate": world.serves.id, "target_class": world.person.id}
        with pytest.raises(ProposalValidationError) as excinfo:
            world.propose(
                world.rule_draft(1, params, mapping=mapping.id, kind="identity", identifier="x"),
                world.rule_draft(2, params, mapping=mapping.id, kind="identity", identifier="x"),
                world.mapping_draft(3, ref="m1", identifier="again"),
                world.mapping_draft(4, ref="m2", identifier="again"),
            )
        assert errors_of(excinfo) == {(2, "duplicate"), (4, "duplicate")}

    def test_a_mapped_taxonomy_cant_be_deleted_out_from_under_its_mapping(self, world):
        mapping, _ = world.a_mapping()
        with pytest.raises(EntityInUseError, match="mapping"):
            world.repo.delete_taxonomy(world.c4.id)
        assert world.mapping_repo.get_mapping(mapping.id) is not None

    def test_mapping_operations_are_never_inside_one_taxonomy(self, world):
        mapping, _ = world.a_mapping()
        proposal = world.propose(
            world.rule_draft(
                1, world.element(world.persona.id, world.external.id), mapping=mapping.id
            )
        )
        assert not world.service._inside_taxonomy(proposal.operations[0], world.dr.id)


def test_reverting_a_mapping_delete_whose_identifier_was_taken_again_fails_the_restore(world):
    mapping, _ = world.a_mapping()
    deleting = world.propose(OperationDraft(1, T.DELETE, K.MAPPING, mapping.id))
    world.apply_all(deleting)
    world.apply_all(world.propose(world.mapping_draft()))
    reversal = revert(world.service, deleting.id)
    assert {o.status for o in reversal.operations} == {OperationStatus.FAILED}
    assert "is taken by" in reversal.operations[0].reason
