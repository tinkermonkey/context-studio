"""
Unit tests for the order to fix the mapping rules that block a change (#1753),
with the open proposal on the owning taxonomy that fixes a rule (#1866).
"""

from domain.mapping.in_use import FixElsewhere, MappingUse, order_to_fix
from domain.mapping.value_objects import EntityKind, RuleKind, Side


def use(rule_id: str, owner: str = "dr", fixed_elsewhere: FixElsewhere | None = None) -> MappingUse:
    return MappingUse(
        mapping_id="m",
        mapping_identifier="c4",
        mapping_title="C4",
        owner_taxonomy_id=owner,
        owner_taxonomy_title="DR spec",
        rule_id=rule_id,
        rule_kind=RuleKind.ELEMENT,
        rule_identifier=None,
        rule_position=0,
        role="target_class",
        side=Side.TARGET,
        entity_kind=EntityKind.CLASS,
        entity_id="person",
        fixed_elsewhere=fixed_elsewhere,
    )


FIX = FixElsewhere("p2", "Unmap Person", "open", 3, "pending")


def test_rules_of_another_taxonomy_are_proposed_there_first():
    steps = order_to_fix([use("r1")], "c4")
    assert steps[0].startswith("Propose the fix on taxonomy DR spec (dr)") and "rule r1" in steps[0]
    assert steps[-1].startswith("Then apply this operation again")


def test_a_rule_an_open_proposal_there_fixes_names_that_proposal_instead():
    steps = order_to_fix([use("r1", fixed_elsewhere=FIX), use("r2")], "c4")
    assert steps[0] == (
        "Apply proposal 'Unmap Person' (p2) on taxonomy DR spec: its operation #3 (pending)"
        " fixes a rule that names the entity, so it must land first."
    )
    assert "rule r2" in steps[1] and "rule r1" not in steps[1]


def test_one_proposal_fixing_several_rules_is_named_once():
    steps = order_to_fix([use("r1", fixed_elsewhere=FIX), use("r2", fixed_elsewhere=FIX)], "c4")
    assert len(steps) == 2 and "p2" in steps[0]
