"""
Integration tests (#1753): a change that would orphan a mapping rule is flagged
on review and refused at apply until the rules are fixed, and check_mapping
reports what proposals didn't catch.

A mapping belongs to its source taxonomy (DR spec here), and a proposal covers
one taxonomy. A delete on the mapping's own taxonomy is fixed in the same
proposal; one on the other taxonomy (C4) is refused with the order to fix the
rules on the owner first.
"""

import pytest

from domain.mapping.check import ProblemKind
from domain.mapping.exceptions import MappingNotFoundError
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_service import MAPPING_IN_USE
from domain.versioning.proposals import OperationDraft, OperationStatus, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from tests.integration.versioning.test_mapping_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


@pytest.fixture()
def world(session_factory):  # noqa: F811
    return World(session_factory)


def delete(seq, kind, target_id, **fields):
    return OperationDraft(seq, T.DELETE, kind, target_id=target_id, fields=fields)


def update(seq, kind, target_id, **fields):
    return OperationDraft(seq, T.UPDATE, kind, target_id=target_id, fields=fields)


def apply_ops(world, proposal, *seqs):
    chosen = [o.id for o in proposal.operations if o.seq in seqs]
    return {o.seq: o for o in world.service.apply(proposal.id, chosen).operations}


class TestDeletingAMappedClassOnTheMappingsOwnTaxonomy:
    def test_it_is_flagged_with_the_rules_and_refused_at_apply(self, world):
        mapping, rules = world.a_mapping()
        proposal = world.propose(delete(1, K.CLASS, world.persona.id))

        flagged = world.service.mapping_uses(proposal)
        (uses,) = flagged.values()
        (use,) = uses
        assert (use.mapping_id, use.rule_id, use.role) == (mapping.id, rules[0].id, "source_class")
        assert use.owner_taxonomy_id == world.dr.id
        assert use.rule_kind.value == "element"
        assert use.fixed_by_seq is None

        applied = apply_ops(world, proposal, 1)[1]
        assert applied.status is OperationStatus.FAILED
        assert applied.reason.startswith(f"{MAPPING_IN_USE}: ")
        assert "In this proposal, update or delete" in applied.reason
        assert rules[0].id in applied.reason
        assert world.repo.get_class(world.persona.id) is not None

    def test_the_same_proposal_fixing_the_rules_first_lets_it_through(self, world):
        _, rules = world.a_mapping()
        proposal = world.propose(
            OperationDraft(1, T.DELETE, K.MAPPING_RULE, target_id=rules[0].id),
            delete(2, K.CLASS, world.persona.id),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [1]

        applied = apply_ops(world, proposal, 1, 2)
        assert [o.status for o in applied.values()] == [OperationStatus.APPLIED] * 2
        assert world.repo.get_class(world.persona.id) is None

    def test_a_rule_fix_that_comes_after_it_runs_first_when_applied_with_it(self, world):
        # #1865: a fix staged with a later seq (none was free ahead) still runs first
        _, rules = world.a_mapping()
        proposal = world.propose(
            delete(1, K.CLASS, world.persona.id),
            OperationDraft(2, T.DELETE, K.MAPPING_RULE, target_id=rules[0].id),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [2]

        applied = apply_ops(world, proposal, 1, 2)
        assert [o.status for o in applied.values()] == [OperationStatus.APPLIED] * 2
        assert world.repo.get_class(world.persona.id) is None
        # Seqs never move: clients join decisions to their plans by seq
        assert sorted(applied) == [1, 2]

    def test_a_late_fix_runs_ahead_of_its_change_not_the_change_after_it(self, world):
        # #1865 review: the fix moves, not the change, so an operation between the
        # change and its fix still finds the change applied (deleting Role needs
        # its subclass Analyst gone first; no rule names Role)
        mapping, _ = world.a_mapping()
        role = world.ontology.create_class(
            world.persona.concept_scheme_id, "Role", identifier="role"
        )
        analyst = world.ontology.create_class(
            world.persona.concept_scheme_id,
            "Analyst",
            identifier="analyst",
            parent_class_id=role.id,
        )
        world.apply_all(
            world.propose(
                world.rule_draft(1, world.element(analyst.id, world.person.id), mapping=mapping.id)
            )
        )
        analyst_rule = next(
            r
            for r in world.mapping_repo.list_rules(mapping.id)
            if r.params.get("source_class") == analyst.id
        )
        proposal = world.propose(
            delete(0, K.CLASS, analyst.id),
            delete(1, K.CLASS, role.id),
            OperationDraft(2, T.DELETE, K.MAPPING_RULE, target_id=analyst_rule.id),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [2]

        applied = apply_ops(world, proposal, 0, 1, 2)
        assert {s: o.status for s, o in applied.items()} == {
            s: OperationStatus.APPLIED for s in (0, 1, 2)
        }, {s: o.reason for s, o in applied.items()}
        assert world.repo.get_class(role.id) is None

    def test_a_fix_naming_a_later_create_runs_after_it_and_the_change_after_the_fix(self, world):
        # The retarget names a successor this proposal creates after the delete,
        # so the fix can't run ahead of the delete: the delete waits for the fix
        _, rules = world.a_mapping()
        params = dict(rules[0].params, source_class="$role")
        proposal = world.propose(
            delete(1, K.CLASS, world.persona.id),
            OperationDraft(
                2,
                T.CREATE,
                K.CLASS,
                ref="role",
                fields={"concept_scheme_id": world.persona.concept_scheme_id, "title": "Role"},
            ),
            update(3, K.MAPPING_RULE, rules[0].id, params=params),
        )
        applied = apply_ops(world, proposal, 1, 2, 3)
        assert {s: o.status for s, o in applied.items()} == {
            s: OperationStatus.APPLIED for s in (1, 2, 3)
        }, {s: o.reason for s, o in applied.items()}
        assert world.repo.get_class(world.persona.id) is None
        rule = world.mapping_repo.get_rule(rules[0].id)
        assert rule.params["source_class"] == applied[2].result_entity_id

    def test_the_change_alone_is_still_refused_when_its_fix_is_not_chosen(self, world):
        _, rules = world.a_mapping()
        proposal = world.propose(
            delete(1, K.CLASS, world.persona.id),
            OperationDraft(2, T.DELETE, K.MAPPING_RULE, target_id=rules[0].id),
        )
        applied = apply_ops(world, proposal, 1)
        assert applied[1].status is OperationStatus.FAILED
        assert applied[1].reason.startswith(MAPPING_IN_USE)

        # Applying the fix, then the failed delete again, goes through.
        apply_ops(world, world.service.get(proposal.id), 2)
        again = apply_ops(world, world.service.get(proposal.id), 1)
        assert again[1].status is OperationStatus.APPLIED

    def test_a_suggested_fix_with_no_seq_free_ahead_unblocks_the_change(self, world):
        # #1865: the delete takes seq 0, so the server suggests the next free seq;
        # amended in as suggested, review marks the use fixed and both apply.
        _, rules = world.a_mapping()
        proposal = world.propose(delete(0, K.CLASS, world.persona.id))
        (uses,) = world.service.mapping_uses(proposal).values()
        (removal,) = [f for f in uses[0].suggested_fixes if f.kind.value == "delete_rule"]
        assert (removal.seq, removal.before_seq) == (1, 0)

        amended = world.service.amend(
            proposal.id,
            add=[
                OperationDraft(
                    removal.seq,
                    T.DELETE,
                    K.MAPPING_RULE,
                    target_id=removal.target_id,
                    rationale=removal.summary,
                )
            ],
        )
        (uses,) = world.service.mapping_uses(amended).values()
        assert [u.fixed_by_seq for u in uses] == [1]
        assert uses[0].suggested_fixes == ()

        applied = apply_ops(world, amended, 0, 1)
        assert [o.status for o in applied.values()] == [OperationStatus.APPLIED] * 2
        assert world.repo.get_class(world.persona.id) is None
        assert rules[0].id not in {r.id for r in world.mapping_repo.list_rules(rules[0].mapping_id)}

    def test_a_rule_update_that_still_names_the_class_is_not_a_fix(self, world):
        _, rules = world.a_mapping()
        same_class = {**rules[0].params, "target_class": world.external.id}
        proposal = world.propose(
            OperationDraft(
                1, T.UPDATE, K.MAPPING_RULE, target_id=rules[0].id, fields={"params": same_class}
            ),
            delete(2, K.CLASS, world.persona.id),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [None]
        assert apply_ops(world, proposal, 1, 2)[2].status is OperationStatus.FAILED

    def test_a_rule_update_that_names_another_class_is_a_fix(self, world):
        _, rules = world.a_mapping()
        other = {**rules[0].params, "source_class": world.actor.id}
        proposal = world.propose(
            OperationDraft(
                1, T.UPDATE, K.MAPPING_RULE, target_id=rules[0].id, fields={"params": other}
            ),
            delete(2, K.CLASS, world.persona.id),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [1]
        applied = apply_ops(world, proposal, 1, 2)
        assert [o.status for o in applied.values()] == [OperationStatus.APPLIED] * 2

    def test_deleting_the_mapping_fixes_its_rules(self, world):
        mapping, _ = world.a_mapping()
        proposal = world.propose(
            OperationDraft(1, T.DELETE, K.MAPPING, target_id=mapping.id),
            delete(2, K.CLASS, world.persona.id),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [1]
        applied = apply_ops(world, proposal, 1, 2)
        assert [o.status for o in applied.values()] == [OperationStatus.APPLIED] * 2

    def test_a_class_nothing_maps_is_not_flagged(self, world):
        world.a_mapping()
        scheme = world.repo.get_class(world.actor.id).concept_scheme_id
        unmapped = world.ontology.create_class(scheme, "Unmapped")
        proposal = world.propose(delete(1, K.CLASS, unmapped.id))
        assert world.service.mapping_uses(proposal) == {}
        assert apply_ops(world, proposal, 1)[1].status is OperationStatus.APPLIED

    def test_deleting_a_class_names_the_rules_that_name_its_attributes(self, world):
        mapping, rules = world.a_mapping()
        proposal = world.propose(delete(1, K.CLASS, world.actor.id))
        (uses,) = world.service.mapping_uses(proposal).values()
        assert {(u.rule_id, u.entity_id) for u in uses} == {
            (rules[1].id, world.actor.id),
            (rules[1].id, world.actor_type.id),
        }


class TestDeletingAMappedClassOnTheOtherTaxonomy:
    def test_it_is_refused_with_the_owning_mapping_and_the_order_and_goes_through_after_the_fix(
        self, world
    ):
        mapping, rules = world.a_mapping()
        proposal = world.propose(delete(1, K.CLASS, world.person.id), taxonomy_id=world.c4.id)

        (uses,) = world.service.mapping_uses(proposal).values()
        assert {u.rule_id for u in uses} == {r.id for r in rules}
        assert {u.owner_taxonomy_id for u in uses} == {world.dr.id}
        assert {u.owner_taxonomy_title for u in uses} == {"DR spec"}
        assert {u.side.value for u in uses} == {"target"}
        assert {u.fixed_by_seq for u in uses} == {None}

        applied = apply_ops(world, proposal, 1)[1]
        assert applied.status is OperationStatus.FAILED
        reason = applied.reason
        assert reason.startswith(f"{MAPPING_IN_USE}: ")
        assert f"Propose the fix on taxonomy DR spec ({world.dr.id})" in reason
        assert mapping.identifier in reason and rules[0].id in reason and rules[1].id in reason
        assert reason.index("(1) Propose the fix") < reason.index(
            "(2) Then apply this operation again"
        )
        assert "In this proposal" not in reason
        assert world.repo.get_class(world.person.id) is not None

        # Step 1: the fix is proposed on the owning taxonomy and lands.
        fix = world.propose(
            *[
                OperationDraft(n, T.DELETE, K.MAPPING_RULE, target_id=r.id)
                for n, r in enumerate(rules, 1)
            ]
        )
        assert {o.status for o in apply_ops(world, fix, 1, 2).values()} == {OperationStatus.APPLIED}

        # Step 2: the same delete applies.
        again = apply_ops(world, world.service.get(proposal.id), 1)
        assert again[1].status is OperationStatus.APPLIED
        assert world.repo.get_class(world.person.id) is None

    def test_a_fix_in_the_same_proposal_on_another_taxonomy_is_not_possible(self, world):
        _, rules = world.a_mapping()
        # A mapping rule operation is checked against the proposal's taxonomy (its mapping's
        # source), so the C4 proposal can't carry the DR mapping's rule delete.
        with pytest.raises(ProposalValidationError):
            world.propose(
                OperationDraft(1, T.DELETE, K.MAPPING_RULE, target_id=rules[0].id),
                delete(2, K.CLASS, world.person.id),
                taxonomy_id=world.c4.id,
            )

    def test_settings_naming_a_class_block_its_delete_too(self, world):
        proposal = world.propose(
            world.mapping_draft(settings={"merge_by_name": [world.person.id]}),
        )
        world.apply_all(proposal)
        delete_person = world.propose(delete(1, K.CLASS, world.person.id), taxonomy_id=world.c4.id)
        (uses,) = world.service.mapping_uses(delete_person).values()
        (use,) = uses
        assert use.rule_id is None and use.role == "settings.merge_by_name"
        applied = apply_ops(world, delete_person, 1)[1]
        assert applied.status is OperationStatus.FAILED
        assert "the settings of mapping c4" in applied.reason


class TestAFailedApplyPointsToItsFixAndClears:
    """#1869: a failed mapping_in_use apply is read again on every read, so it clears itself."""

    def test_a_failed_delete_still_names_its_rules_with_fixes_on_the_next_read(self, world):
        _, rules = world.a_mapping()
        proposal = world.propose(delete(0, K.CLASS, world.persona.id))
        assert apply_ops(world, proposal, 0)[0].status is OperationStatus.FAILED

        (uses,) = world.service.mapping_uses(world.service.get(proposal.id)).values()
        assert [u.rule_id for u in uses] == [rules[0].id]
        assert "delete_rule" in {f.kind.value for f in uses[0].suggested_fixes}

    def test_a_fix_amended_in_after_the_failure_applies_with_it_ahead_of_it(self, world):
        # Retry with its fixes: the fix takes a later seq (none is free ahead of 0)
        # and still runs first; no seq moves
        _, rules = world.a_mapping()
        proposal = world.propose(delete(0, K.CLASS, world.persona.id))
        apply_ops(world, proposal, 0)
        (uses,) = world.service.mapping_uses(world.service.get(proposal.id)).values()
        (removal,) = [f for f in uses[0].suggested_fixes if f.kind.value == "delete_rule"]
        amended = world.service.amend(
            proposal.id,
            add=[
                OperationDraft(removal.seq, T.DELETE, K.MAPPING_RULE, target_id=removal.target_id)
            ],
        )
        (uses,) = world.service.mapping_uses(amended).values()
        assert [u.fixed_by_seq for u in uses] == [1]

        applied = apply_ops(world, amended, 0, 1)
        assert {s: o.status for s, o in applied.items()} == {
            0: OperationStatus.APPLIED,
            1: OperationStatus.APPLIED,
        }, {s: o.reason for s, o in applied.items()}
        assert world.repo.get_class(world.persona.id) is None

    def test_a_failure_whose_rules_are_fixed_elsewhere_is_no_longer_named(self, world):
        _, rules = world.a_mapping()
        proposal = world.propose(delete(1, K.CLASS, world.person.id), taxonomy_id=world.c4.id)
        assert apply_ops(world, proposal, 1)[1].status is OperationStatus.FAILED
        assert world.service.mapping_uses(world.service.get(proposal.id))

        fix = world.propose(
            *[
                OperationDraft(n, T.DELETE, K.MAPPING_RULE, target_id=r.id)
                for n, r in enumerate(rules, 1)
            ]
        )
        apply_ops(world, fix, 1, 2)

        failed = world.service.get(proposal.id)
        assert world.service.mapping_uses(failed) == {}
        assert apply_ops(world, failed, 1)[1].status is OperationStatus.APPLIED


class TestFixOnTheOwningTaxonomy:
    """#1866: the fix for a rule of another taxonomy is started there and linked by computing."""

    def blocked(self, world):
        _, rules = world.a_mapping()
        proposal = world.service.propose(
            world.c4.id, "Drop Person", [delete(1, K.CLASS, world.person.id)], ProposalSource.USER
        )
        return proposal, rules

    def test_rule_fixes_start_a_proposal_naming_the_blocked_one(self, world):
        proposal, rules = self.blocked(world)
        (uses,) = world.service.mapping_uses(proposal).values()
        assert {u.fixed_elsewhere for u in uses} == {None}
        assert all(u.suggested_fixes for u in uses)

        fix, created = world.service.propose_rule_fixes(
            world.dr.id,
            [delete(0, K.MAPPING_RULE, rules[0].id)],
            blocked_proposal_id=proposal.id,
        )
        assert created and fix.taxonomy_id == world.dr.id
        assert "Drop Person" in fix.rationale and proposal.id in fix.rationale

        (uses,) = world.service.mapping_uses(world.service.get(proposal.id)).values()
        by_rule = {u.rule_id: u for u in uses}
        linked = by_rule[rules[0].id].fixed_elsewhere
        assert linked is not None and linked.proposal_id == fix.id
        assert (linked.proposal_status, linked.seq, linked.operation_status) == (
            "open",
            0,
            "pending",
        )
        assert by_rule[rules[0].id].suggested_fixes == ()
        assert by_rule[rules[1].id].fixed_elsewhere is None

        reason = apply_ops(world, proposal, 1)[1].reason
        assert f"Apply proposal '{fix.title}' ({fix.id})" in reason

    def test_a_second_fix_goes_to_the_open_proposal_and_landing_it_clears_the_delete(self, world):
        proposal, rules = self.blocked(world)
        first, _ = world.service.propose_rule_fixes(
            world.dr.id, [delete(0, K.MAPPING_RULE, rules[0].id)], blocked_proposal_id=proposal.id
        )
        second, created = world.service.propose_rule_fixes(
            world.dr.id, [delete(0, K.MAPPING_RULE, rules[1].id)], blocked_proposal_id=proposal.id
        )
        assert not created and second.id == first.id
        assert [o.seq for o in second.operations] == [0, 1]

        (uses,) = world.service.mapping_uses(world.service.get(proposal.id)).values()
        assert {u.fixed_elsewhere.proposal_id for u in uses if u.fixed_elsewhere} == {first.id}

        world.apply_all(second)
        blocked = world.service.get(proposal.id)
        assert world.service.mapping_uses(blocked) == {}
        assert apply_ops(world, blocked, 1)[1].status is OperationStatus.APPLIED

    def test_a_change_not_yet_proposed_is_named_in_the_rationale(self, world):
        _, rules = world.a_mapping()
        fix, created = world.service.propose_rule_fixes(
            world.dr.id,
            [delete(0, K.MAPPING_RULE, rules[0].id)],
            blocked_change="the delete of class Person on C4",
        )
        assert created and "the delete of class Person on C4" in fix.rationale

    def test_with_several_open_the_caller_picks_which_one_the_fix_joins(self, world):
        proposal, rules = self.blocked(world)
        first, created = world.service.propose_rule_fixes(
            world.dr.id, [delete(0, K.MAPPING_RULE, rules[0].id)], new_proposal=True
        )
        second, created_too = world.service.propose_rule_fixes(
            world.dr.id, [delete(0, K.MAPPING_RULE, rules[1].id)], new_proposal=True
        )
        assert created and created_too and first.id != second.id

        with pytest.raises(ProposalValidationError, match="Several proposals are open") as exc:
            world.service.propose_rule_fixes(world.dr.id, [delete(0, K.MAPPING_RULE, rules[1].id)])
        assert exc.value.errors[0].code == "rule_fix_choose_proposal"

        joined, created = world.service.propose_rule_fixes(
            world.dr.id, [delete(0, K.MAPPING_RULE, rules[1].id)], into_proposal_id=first.id
        )
        assert not created and joined.id == first.id
        assert [o.seq for o in joined.operations] == [0, 1]

        with pytest.raises(ProposalValidationError, match="is not open on taxonomy"):
            world.service.propose_rule_fixes(
                world.dr.id, [delete(0, K.MAPPING_RULE, rules[1].id)], into_proposal_id=proposal.id
            )
        with pytest.raises(ProposalValidationError, match="not both"):
            world.service.propose_rule_fixes(
                world.dr.id,
                [delete(0, K.MAPPING_RULE, rules[1].id)],
                into_proposal_id=first.id,
                new_proposal=True,
            )

    def test_only_mapping_and_rule_changes_of_another_taxonomy_are_taken(self, world):
        proposal, rules = self.blocked(world)
        with pytest.raises(ProposalValidationError, match="Only an update or delete"):
            world.service.propose_rule_fixes(world.dr.id, [delete(0, K.CLASS, world.persona.id)])
        with pytest.raises(ProposalValidationError, match="add the fixes to it instead"):
            world.service.propose_rule_fixes(
                world.c4.id,
                [delete(0, K.MAPPING_RULE, rules[0].id)],
                blocked_proposal_id=proposal.id,
            )


class TestOtherEntitiesAMappingNames:
    def test_a_relationship_rule_blocks_deleting_either_predicate(self, world):
        applied = world.apply_all(
            world.propose(
                world.mapping_draft(),
                world.rule_draft(
                    2,
                    {
                        "predicate": world.serves.id,
                        "target_relation": world.uses.id,
                        "direction": "flip",
                    },
                    kind="relationship",
                ),
            )
        )
        assert {o.status for o in applied.operations} == {OperationStatus.APPLIED}
        on_dr = world.propose(delete(1, K.PREDICATE, world.serves.id))
        on_c4 = world.propose(delete(1, K.PREDICATE, world.uses.id), taxonomy_id=world.c4.id)
        for proposal, owner_steps in ((on_dr, "In this proposal"), (on_c4, "Propose the fix on")):
            (uses,) = world.service.mapping_uses(proposal).values()
            assert len(uses) == 1
            reason = apply_ops(world, proposal, 1)[1].reason
            assert reason.startswith(MAPPING_IN_USE) and owner_steps in reason

    def test_an_attribute_delete_is_flagged_and_refused(self, world):
        _, rules = world.a_mapping()
        proposal = world.propose(delete(1, K.ATTRIBUTE, world.actor_type.id))
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [(u.rule_id, u.role) for u in uses] == [(rules[1].id, "when.attribute")]
        assert apply_ops(world, proposal, 1)[1].status is OperationStatus.FAILED
        assert world.repo.get_attribute_definition(world.actor_type.id) is not None


class TestRemovingAnAllowedValueAGuardUses:
    def test_removing_a_guarded_value_is_flagged_and_refused(self, world):
        _, rules = world.a_mapping()
        proposal = world.propose(
            update(1, K.ATTRIBUTE, world.actor_type.id, allowed_values=["system"])
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        (use,) = uses
        assert (use.rule_id, use.role, use.detail) == (
            rules[1].id,
            "when.attribute",
            "its guard tests human",
        )
        applied = apply_ops(world, proposal, 1)[1]
        assert applied.status is OperationStatus.FAILED
        assert applied.reason.startswith(MAPPING_IN_USE)
        assert "human" in applied.reason
        assert world.repo.get_attribute_definition(world.actor_type.id).allowed_values == [
            "human",
            "system",
        ]

    def test_removing_a_value_no_guard_tests_is_not_flagged(self, world):
        world.a_mapping()
        proposal = world.propose(
            update(1, K.ATTRIBUTE, world.actor_type.id, allowed_values=["human"])
        )
        assert world.service.mapping_uses(proposal) == {}
        assert apply_ops(world, proposal, 1)[1].status is OperationStatus.APPLIED

    def test_adding_a_value_or_editing_the_title_is_not_flagged(self, world):
        world.a_mapping()
        proposal = world.propose(
            update(1, K.ATTRIBUTE, world.actor_type.id, allowed_values=["human", "system", "bot"]),
            update(2, K.ATTRIBUTE, world.actor_type.id, title="Kind"),
        )
        assert world.service.mapping_uses(proposal) == {}

    def test_fixing_the_guard_first_lets_the_removal_through(self, world):
        _, rules = world.a_mapping()
        guard = {**rules[1].params, "when": {"attribute": world.actor_type.id, "in": ["system"]}}
        proposal = world.propose(
            OperationDraft(
                1, T.UPDATE, K.MAPPING_RULE, target_id=rules[1].id, fields={"params": guard}
            ),
            update(2, K.ATTRIBUTE, world.actor_type.id, allowed_values=["system"]),
        )
        (uses,) = world.service.mapping_uses(proposal).values()
        assert [u.fixed_by_seq for u in uses] == [1]
        applied = apply_ops(world, proposal, 1, 2)
        assert [o.status for o in applied.values()] == [OperationStatus.APPLIED] * 2


class TestCheckMapping:
    def test_a_sound_mapping_has_no_problems(self, world):
        mapping, rules = world.a_mapping()
        check = world.mappings.check_mapping(mapping.id)
        assert check.ok and check.problems == [] and check.rules_checked == len(rules)

    def test_a_missing_mapping_is_refused(self, world):
        with pytest.raises(MappingNotFoundError):
            world.mappings.check_mapping("nope")

    def test_a_broken_reference_is_reported_with_its_rule(self, world):
        mapping, rules = world.a_mapping()
        # A direct write that proposals would have flagged
        world.repo.delete_class(world.persona.id)
        (problem,) = world.mappings.check_mapping(mapping.id).problems
        assert problem.kind is ProblemKind.BROKEN_REFERENCE
        assert (problem.rule_id, problem.role, problem.entity_id) == (
            rules[0].id,
            "source_class",
            world.persona.id,
        )

    def test_a_reference_in_the_wrong_taxonomy_is_broken(self, world):
        mapping, rules = world.a_mapping()
        # A direct write moving the class's scheme into the other taxonomy would be unusual,
        # so name a class of the wrong side by rewriting the stored rule.
        rule = world.mapping_repo.get_rule(rules[0].id)
        rule.params = {**rule.params, "source_class": world.person.id}
        world.mapping_repo.save_rule(rule)
        problems = world.mappings.check_mapping(mapping.id).problems
        assert [(p.kind, p.entity_id) for p in problems] == [
            (ProblemKind.BROKEN_REFERENCE, world.person.id)
        ]
        assert "source taxonomy" in problems[0].message

    def test_a_guard_value_no_longer_allowed_is_reported(self, world):
        mapping, rules = world.a_mapping()
        world.ontology.update_attribute_definition(world.actor_type.id, allowed_values=["system"])
        (problem,) = world.mappings.check_mapping(mapping.id).problems
        assert problem.kind is ProblemKind.GUARD_VALUE_NOT_ALLOWED
        assert (problem.rule_id, problem.role) == (rules[1].id, "when.attribute")
        assert "human" in problem.message

    def test_an_element_rule_after_an_unguarded_one_for_its_class_is_unreachable(self, world):
        mapping, rules = world.a_mapping()
        # Rule 0 (persona, unguarded) comes first; a second persona rule never applies, and
        # a guarded actor rule after an unguarded actor rule never applies either.
        later = world.mappings.create_rule(
            mapping_id=mapping.id,
            kind="element",
            params=world.element(world.persona.id, world.external.id),
        )
        unguarded_actor = world.mappings.create_rule(
            mapping_id=mapping.id,
            kind="element",
            params=world.element(world.actor.id, world.external.id),
        )
        problems = world.mappings.check_mapping(mapping.id).problems
        assert [(p.kind, p.rule_id, p.shadowed_by_rule_id) for p in problems] == [
            (ProblemKind.UNREACHABLE_RULE, later.id, rules[0].id)
        ]
        assert unguarded_actor.position == 3

    def test_a_guarded_rule_does_not_shadow_the_rules_after_it(self, world):
        mapping, rules = world.a_mapping()
        # rules[1] is the guarded actor rule: another actor rule after it is reachable.
        world.mappings.create_rule(
            mapping_id=mapping.id,
            kind="element",
            params=world.element(world.actor.id, world.external.id),
        )
        assert world.mappings.check_mapping(mapping.id).ok

    def test_settings_naming_something_gone_are_reported_without_a_rule(self, world):
        applied = world.apply_all(
            world.propose(world.mapping_draft(settings={"merge_by_name": [world.person.id]}))
        )
        mapping_id = applied.operations[0].result_entity_id
        world.repo.delete_class(world.person.id)
        (problem,) = world.mappings.check_mapping(mapping_id).problems
        assert problem.rule_id is None and problem.role == "settings.merge_by_name"
