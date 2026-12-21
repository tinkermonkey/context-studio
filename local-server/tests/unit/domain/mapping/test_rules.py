"""
Unit tests (#1751): mapping rules' params by kind, the references they make,
and the Mapping and MappingRule entities, checked against the viewer's 45 C4
rules.
"""

from collections import Counter
from datetime import date

import pytest

from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.exceptions import InvalidMappingRuleError
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import Curation, EntityKind, RuleKind, Side
from tests.unit.domain.mapping import c4_rules


def _rule(kind, params, position=0, identifier=None):
    return MappingRule(
        id="r1",
        mapping_id="m1",
        kind=kind,
        position=position,
        params=params,
        identifier=identifier,
    )


class TestC4Rules:
    def test_all_45_rules_load(self):
        rules = [
            _rule(kind, params, position=i, identifier=identifier)
            for i, (kind, identifier, params) in enumerate(c4_rules.all_rules())
        ]
        counts = Counter(r.kind.value for r in rules)
        assert counts == {
            "element": 13,
            "identity": 1,
            "containment": 6,
            "fold": 13,
            "relationship": 9,
            "derived": 3,
        }

    def test_params_keep_what_was_given(self):
        for kind, _, params in c4_rules.all_rules():
            stored, _ = check_params(kind, params)
            assert stored == params

    def test_settings_load(self):
        mapping = Mapping(
            id="m1",
            identifier="c4",
            title="C4",
            source_taxonomy_id="dr",
            target_taxonomy_id="c4",
            settings=c4_rules.SETTINGS,
        )
        assert mapping.settings == c4_rules.SETTINGS
        assert [(r.side, r.kind, r.entity_id) for r in mapping.references] == [
            (Side.TARGET, EntityKind.CLASS, "c4.person"),
            (Side.TARGET, EntityKind.CLASS, "c4.external-system"),
        ]


class TestReferences:
    def test_guarded_element_rule(self):
        _, refs = check_params("element", c4_rules.ELEMENT[3])
        assert [(r.side, r.kind, r.entity_id, r.role, r.values) for r in refs] == [
            (Side.SOURCE, EntityKind.CLASS, "security.actor", "source_class", ()),
            (Side.TARGET, EntityKind.CLASS, "c4.person", "target_class", ()),
            (
                Side.SOURCE,
                EntityKind.ATTRIBUTE,
                "security.actor#type",
                "when.attribute",
                ("human",),
            ),
        ]

    def test_setters_name_target_and_source_attributes(self):
        _, refs = check_params("element", c4_rules.ELEMENT[7])
        assert [(r.side, r.kind, r.entity_id, r.role) for r in refs][2:] == [
            (Side.TARGET, EntityKind.ATTRIBUTE, c4_rules.TECH, "set[0].attribute"),
            (Side.SOURCE, EntityKind.ATTRIBUTE, "ux.uxapplication#channel", "set[0].from"),
        ]

    def test_containment_names_a_relationship_type(self):
        _, refs = check_params("containment", c4_rules.CONTAINMENT[0])
        assert [(r.side, r.kind) for r in refs] == [(Side.SOURCE, EntityKind.PROPERTY)]

    def test_derived_rule_names_both_legs(self):
        _, refs = check_params("derived", c4_rules.DERIVED[0][1])
        assert [r.role for r in refs] == [
            "via_classes",
            "from.predicate",
            "from.target_classes",
            "to.predicate",
            "to.target_classes",
            "to.target_classes",
            "target_relation",
        ]
        assert {r.side for r in refs if r.role.endswith("target_classes")} == {Side.TARGET}


class TestPlacement:
    PARAMS = {
        "relationship_type": "node hosts service",
        "host": "source",
        "target_class": "svc.instance",
    }

    def test_params_are_kept_and_name_a_relationship_type_and_a_target_class(self):
        stored, refs = check_params("placement", self.PARAMS)
        assert stored == self.PARAMS
        assert [(r.side, r.kind, r.entity_id, r.role) for r in refs] == [
            (Side.SOURCE, EntityKind.PROPERTY, "node hosts service", "relationship_type"),
            (Side.TARGET, EntityKind.CLASS, "svc.instance", "target_class"),
        ]

    def test_placement_is_a_rule_kind_that_loads_as_a_rule(self):
        assert _rule("placement", self.PARAMS).kind is RuleKind.PLACEMENT

    def test_the_host_may_be_either_end(self):
        assert check_params("placement", {**self.PARAMS, "host": "target"})[0]["host"] == "target"

    @pytest.mark.parametrize(
        "params, message",
        [
            ({"host": "source", "target_class": "c"}, "relationship_type is required"),
            ({"relationship_type": "r", "target_class": "c"}, "host must be one of"),
            (
                {"relationship_type": "r", "host": "both", "target_class": "c"},
                "host must be one of",
            ),
            ({"relationship_type": "r", "host": "source"}, "target_class is required"),
            (
                {"relationship_type": "r", "host": "source", "target_class": "c", "mode": "strict"},
                "Unknown keys",
            ),
            (
                {"relationship_type": "", "host": "source", "target_class": "c"},
                "must be an entity id",
            ),
        ],
    )
    def test_malformed_params_are_refused(self, params, message):
        with pytest.raises(InvalidMappingRuleError, match=message):
            check_params("placement", params)


class TestRefusals:
    @pytest.mark.parametrize(
        "kind, params, message",
        [
            ("nonsense", {}, "Unknown rule kind"),
            ("element", [], "must be an object"),
            ("element", {"target_class": "c4.person"}, "source_class is required"),
            ("element", {"source_class": "", "target_class": "x"}, "must be an entity id"),
            ("element", {"source_class": "a", "target_class": "b", "extra": 1}, "Unknown keys"),
            (
                "element",
                {"source_class": "a", "target_class": "b", "when": {"attribute": "x"}},
                "exactly one of in, not_in",
            ),
            (
                "element",
                {
                    "source_class": "a",
                    "target_class": "b",
                    "when": {"attribute": "x", "in": ["h"], "not_in": ["s"]},
                },
                "exactly one of in, not_in",
            ),
            (
                "element",
                {"source_class": "a", "target_class": "b", "when": {"attribute": "x", "in": []}},
                "non-empty list of values",
            ),
            (
                "element",
                {"source_class": "a", "target_class": "b", "match": "owl:sameAs"},
                "match must be one of",
            ),
            (
                "element",
                {"source_class": "a", "target_class": "b", "set": [{"attribute": "t"}]},
                "exactly one of value, from, from_name",
            ),
            (
                "element",
                {
                    "source_class": "a",
                    "target_class": "b",
                    "set": [{"attribute": "t", "value": "x", "suffix": " app"}],
                },
                "suffix only goes with from or from_name",
            ),
            (
                "element",
                {
                    "source_class": "a",
                    "target_class": "b",
                    "set": [{"attribute": "t", "value": "x"}, {"attribute": "t", "value": "y"}],
                },
                "sets one attribute twice",
            ),
            ("containment", {"relationship_type": "r", "parent": "up", "mode": "strict"}, "parent"),
            (
                "containment",
                {"relationship_type": "r", "parent": "source", "mode": "loose"},
                "mode",
            ),
            ("fold", {"predicate": "p", "folded": "source", "classes": []}, "non-empty list"),
            (
                "relationship",
                {"predicate": "p", "target_relation": "t", "direction": "up"},
                "direction",
            ),
            (
                "derived",
                {
                    "via_classes": ["v"],
                    "from": {"predicate": "p", "via_end": "source"},
                    "to": {"predicate": "q", "via_end": "target"},
                    "target_relation": "t",
                },
                "label is required",
            ),
            (
                "derived",
                {
                    "via_classes": ["v", "v"],
                    "from": {"predicate": "p", "via_end": "source"},
                    "to": {"predicate": "q", "via_end": "target"},
                    "target_relation": "t",
                    "label": "uses",
                },
                "names an id twice",
            ),
        ],
    )
    def test_malformed_params_are_refused(self, kind, params, message):
        with pytest.raises(InvalidMappingRuleError, match=message):
            check_params(kind, params)

    @pytest.mark.parametrize(
        "settings, message",
        [
            ({"fold_depth": 0}, "positive integer"),
            ({"fold_depth": True}, "positive integer"),
            ({"merge_by_name": "c4.person"}, "non-empty list"),
            ({"colour": "red"}, "Unknown keys"),
        ],
    )
    def test_malformed_settings_are_refused(self, settings, message):
        with pytest.raises(InvalidMappingRuleError, match=message):
            check_settings(settings)


class TestEntities:
    def test_mapping_between_one_taxonomy_is_refused(self):
        with pytest.raises(ValueError, match="must differ"):
            Mapping(
                id="m", identifier="c4", title="C4", source_taxonomy_id="t", target_taxonomy_id="t"
            )

    def test_mapping_needs_a_slug_identifier_and_a_title(self):
        with pytest.raises(ValueError):
            Mapping(
                id="m",
                identifier="C 4!",
                title="C4",
                source_taxonomy_id="a",
                target_taxonomy_id="b",
            )
        with pytest.raises(ValueError, match="title"):
            Mapping(
                id="m", identifier="c4", title=" ", source_taxonomy_id="a", target_taxonomy_id="b"
            )

    def test_rule_position_must_not_be_negative(self):
        with pytest.raises(ValueError, match="position"):
            _rule("identity", c4_rules.IDENTITY[0], position=-1)

    def test_rule_kind_is_an_enum(self):
        assert _rule("identity", c4_rules.IDENTITY[0]).kind is RuleKind.IDENTITY


class TestCuration:
    def test_round_trips_through_json(self):
        curation = Curation(
            justification="semapv:ManualMappingCuration",
            confidence=0.9,
            author_id="austin",
            mapping_date=date(2026, 11, 29),
        )
        assert curation.to_json() == {
            "justification": "semapv:ManualMappingCuration",
            "confidence": 0.9,
            "author_id": "austin",
            "mapping_date": "2026-11-29",
        }
        assert Curation.from_json(curation.to_json()) == curation

    def test_confidence_must_be_a_probability(self):
        with pytest.raises(ValueError, match="between 0 and 1"):
            Curation(confidence=1.5)

    def test_unknown_fields_are_refused(self):
        with pytest.raises(ValueError, match="Unknown curation fields"):
            Curation.from_json({"subject_id": "x"})
