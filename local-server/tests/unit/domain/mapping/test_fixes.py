"""Unit tests (#1871): the fixes suggested for a rule a change would orphan."""

from dataclasses import replace

from domain.mapping.fixes import FixKind, suggest_fixes
from domain.mapping.in_use import MappingUse
from domain.mapping.value_objects import EntityKind, RuleKind, Side
from domain.versioning.proposal_service import _free_seq

USE = MappingUse(
    mapping_id="m1",
    mapping_identifier="c4",
    mapping_title="DR as C4",
    owner_taxonomy_id="dr",
    owner_taxonomy_title="DR spec",
    rule_id="r1",
    rule_kind=RuleKind.ELEMENT,
    rule_identifier=None,
    rule_position=0,
    role="source_class",
    side=Side.SOURCE,
    entity_kind=EntityKind.CLASS,
    entity_id="persona",
)


def kinds(fixes):
    return [f.kind for f in fixes]


class TestADeletedClass:
    def test_a_rule_that_needs_it_can_only_be_deleted(self):
        fixes = suggest_fixes(
            USE, {"source_class": "persona", "target_class": "person"}, ["persona"]
        )
        assert kinds(fixes) == [FixKind.DELETE_RULE]
        (fix,) = fixes
        assert (fix.op, fix.target_kind, fix.target_id, fix.fields) == (
            "delete",
            "mapping_rule",
            "r1",
            {},
        )
        assert fix.taxonomy_id == "dr" and "element rule #1 of mapping c4" in fix.summary

    def test_a_named_replacement_retargets_the_rule_first(self):
        params = {"source_class": "persona", "target_class": "person"}
        fixes = suggest_fixes(USE, params, ["persona"], successors={"persona": "$role"})
        assert kinds(fixes) == [FixKind.RETARGET_RULE, FixKind.DELETE_RULE]
        assert fixes[0].fields == {"params": {"source_class": "$role", "target_class": "person"}}
        assert fixes[0].successor_refs == ["$role"]

    def test_a_retarget_also_leaves_out_other_parts_that_go(self):
        params = {
            "source_class": "persona",
            "target_class": "person",
            "when": {"attribute": "persona_kind", "in": ["human"]},
        }
        fixes = suggest_fixes(
            USE, params, ["persona", "persona_kind"], successors={"persona": "actor"}
        )
        assert fixes[0].fields == {"params": {"source_class": "actor", "target_class": "person"}}

    def test_a_class_in_a_list_is_left_out_and_the_rest_kept(self):
        use = replace(USE, rule_kind=RuleKind.FOLD, role="classes")
        params = {"predicate": "tests", "folded": "source", "classes": ["persona", "actor"]}
        fixes = suggest_fixes(use, params, ["persona"])
        assert kinds(fixes) == [FixKind.DROP_PARTS, FixKind.DELETE_RULE]
        assert fixes[0].fields["params"]["classes"] == ["actor"]

    def test_a_required_list_left_empty_is_no_update(self):
        use = replace(USE, rule_kind=RuleKind.DERIVED, role="via_classes")
        params = {
            "via_classes": ["persona"],
            "from": {"predicate": "a", "via_end": "source"},
            "to": {"predicate": "b", "via_end": "target"},
            "target_relation": "uses",
            "label": "uses",
        }
        assert kinds(suggest_fixes(use, params, ["persona"])) == [FixKind.DELETE_RULE]


class TestADeletedAttribute:
    def test_a_setter_naming_it_is_dropped(self):
        use = replace(USE, role="set[0].from", entity_kind=EntityKind.ATTRIBUTE, entity_id="tech")
        params = {
            "source_class": "actor",
            "target_class": "person",
            "set": [
                {"attribute": "c4_tech", "from": "tech"},
                {"attribute": "c4_kind", "value": "human"},
            ],
        }
        fixes = suggest_fixes(use, params, ["tech"])
        assert kinds(fixes) == [FixKind.DROP_PARTS, FixKind.DELETE_RULE]
        assert fixes[0].fields["params"]["set"] == [{"attribute": "c4_kind", "value": "human"}]

    def test_a_guard_on_it_is_dropped(self):
        use = replace(USE, role="when.attribute", entity_kind=EntityKind.ATTRIBUTE, entity_id="t")
        params = {
            "source_class": "actor",
            "target_class": "person",
            "when": {"attribute": "t", "in": ["human"]},
        }
        fixes = suggest_fixes(use, params, ["t"])
        assert fixes[0].fields == {"params": {"source_class": "actor", "target_class": "person"}}


class TestRemovedAllowedValues:
    use = replace(USE, role="when.attribute", entity_kind=EntityKind.ATTRIBUTE, entity_id="t")

    def params(self, key, values):
        return {
            "source_class": "actor",
            "target_class": "person",
            "when": {"attribute": "t", key: values},
        }

    def test_the_guard_stops_testing_them(self):
        fixes = suggest_fixes(self.use, self.params("in", ["human", "bot"]), [], {"bot"})
        assert kinds(fixes) == [FixKind.NARROW_GUARD, FixKind.DELETE_RULE]
        assert fixes[0].fields["params"]["when"] == {"attribute": "t", "in": ["human"]}
        assert "stop testing bot" in fixes[0].summary

    def test_an_in_guard_left_empty_means_deleting_the_rule(self):
        fixes = suggest_fixes(self.use, self.params("in", ["bot"]), [], {"bot"})
        assert kinds(fixes) == [FixKind.DELETE_RULE]

    def test_a_not_in_guard_left_empty_is_dropped(self):
        fixes = suggest_fixes(self.use, self.params("not_in", ["bot"]), [], {"bot"})
        assert fixes[0].kind is FixKind.NARROW_GUARD
        assert "when" not in fixes[0].fields["params"]


class TestSettings:
    use = replace(
        USE, rule_id=None, rule_kind=None, rule_position=None, role="settings.merge_by_name"
    )

    def test_the_class_leaves_merge_by_name(self):
        fixes = suggest_fixes(self.use, {"merge_by_name": ["persona", "person"]}, ["persona"])
        assert kinds(fixes) == [FixKind.EDIT_SETTINGS]
        assert (fixes[0].op, fixes[0].target_kind, fixes[0].target_id) == (
            "update",
            "mapping",
            "m1",
        )
        assert fixes[0].fields == {"settings": {"merge_by_name": ["person"]}}

    def test_the_last_class_takes_the_key_with_it(self):
        fixes = suggest_fixes(
            self.use, {"merge_by_name": ["persona"], "fold_depth": 2}, ["persona"]
        )
        assert fixes[0].fields == {"settings": {"fold_depth": 2}}

    def test_a_successor_takes_its_place(self):
        fixes = suggest_fixes(
            self.use,
            {"merge_by_name": ["persona", "actor"]},
            ["persona"],
            successors={"persona": "actor"},
        )
        assert fixes[0].fields == {"settings": {"merge_by_name": ["actor"]}}


def test_a_rule_already_gone_gets_no_fix():
    assert suggest_fixes(USE, None, ["persona"]) == []


class TestFreeSeq:
    def test_the_highest_free_seq_ahead_of_the_change(self):
        assert _free_seq({1, 2, 5}, -1, 5) == 4

    def test_after_a_successor_create(self):
        assert _free_seq({0, 2, 5}, 3, 5) == 4
        assert _free_seq({4, 5}, 3, 5) == 6

    def test_none_free_ahead_takes_the_next_after_the_last(self):
        assert _free_seq({0, 1, 2}, -1, 1) == 3
