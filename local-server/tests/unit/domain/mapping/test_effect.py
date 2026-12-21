"""Unit tests (#1867): what a rule's params say it matches in the source data."""

from domain.mapping.effect import Guard, MatchKind, rule_scope


def test_an_element_rule_matches_its_source_class_through_its_guard():
    scope = rule_scope(
        "element",
        {
            "source_class": "actor",
            "target_class": "person",
            "when": {"attribute": "kind", "not_in": ["bot"]},
        },
    )
    assert scope.matches is MatchKind.INDIVIDUALS and scope.class_ids == ("actor",)
    assert scope.guard == Guard("kind", frozenset({"bot"}), include=False)


def test_a_derived_rule_matches_its_via_classes():
    scope = rule_scope(
        "derived",
        {
            "via_classes": ["a", "b"],
            "from": {"predicate": "p", "via_end": "source"},
            "to": {"predicate": "q", "via_end": "target"},
            "target_relation": "r",
            "label": "x",
        },
    )
    assert (scope.matches, scope.class_ids) == (MatchKind.INDIVIDUALS, ("a", "b"))


def test_predicate_and_containment_rules_match_relationships():
    assert rule_scope("relationship", {"predicate": "p"}).predicate_ids == ("p",)
    assert rule_scope("fold", {"predicate": "p"}).matches is MatchKind.RELATIONSHIPS
    contain = rule_scope("containment", {"relationship_type": "t"})
    assert (contain.matches, contain.property_ids) == (MatchKind.RELATIONSHIPS, ("t",))
    place = rule_scope(
        "placement", {"relationship_type": "t", "host": "source", "target_class": "c"}
    )
    assert (place.matches, place.property_ids) == (MatchKind.RELATIONSHIPS, ("t",))


class TestGuard:
    def test_in_needs_a_listed_value(self):
        guard = Guard("kind", frozenset({"human"}), include=True)
        assert guard.admits("human") and guard.admits(["bot", "human"])
        assert not guard.admits("bot") and not guard.admits(None)

    def test_not_in_admits_a_missing_value(self):
        guard = Guard("kind", frozenset({"bot"}), include=False)
        assert guard.admits(None) and guard.admits("human") and not guard.admits("bot")

    def test_a_boolean_value_reads_as_a_guard_lists_it(self):
        assert Guard("flag", frozenset({"true"}), include=True).admits(True)
