"""Unit tests for scoring an extraction run against a benchmark gold extraction."""

import dataclasses
import json
import os
import shutil
import sys

import pytest

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tests.integration.pipelines._harness.benchmark import (
    BENCHMARK_DIR,
    SCHEMA_BUNDLE,
    Gold,
    GoldIndividual,
    GoldRelationship,
    Passage,
    Predicted,
    PredictedRelationship,
    benchmark_documents,
    failure_counts,
    load_gold,
    match_individuals,
    mean_metrics,
    name_key,
    predictions_from_triples,
    score,
    score_attributes,
    validate_gold,
    value_key,
)

COMPONENT = "application.applicationcomponent"
SOFTWARE = "technology.systemsoftware"
GOAL = "motivation.goal"
OUTCOME = "motivation.outcome"


def _gold() -> Gold:
    return Gold(
        document_id="sample",
        individuals=(
            GoldIndividual("gitaly", "Gitaly", COMPONENT, "core", evidence=(Passage(0, 20),)),
            GoldIndividual(
                "redis", "Redis", SOFTWARE, "core", acceptable=frozenset({"data-store.database"})
            ),
            GoldIndividual("runner", "GitLab Runner", COMPONENT, "supporting", aliases=("Runner",)),
            GoldIndividual(
                "goal-speed",
                "Alleviate pressure from Puma",
                GOAL,
                "supporting",
                acceptable=frozenset({OUTCOME}),
                evidence=(Passage(100, 160, "designed to help alleviate pressure from Puma"),),
            ),
        ),
        relationships=(
            GoldRelationship("runner", "uses", "gitaly"),
            GoldRelationship("redis", "serves", "gitaly"),
        ),
        excluded=frozenset({name_key("Bash"), name_key("Zsh")}),
    )


class TestNameKey:
    def test_ignores_case_plurals_and_markdown(self):
        assert name_key("`Runners`") == name_key("runner")
        assert name_key("**GitLab Runner**") == name_key("gitlab runner")

    def test_keeps_different_names_apart(self):
        assert name_key("Redis") != name_key("Redis Exporter")


class TestMatching:
    def test_matches_by_title_or_alias_once_preferring_the_title(self):
        predicted = [Predicted("runner", (COMPONENT,)), Predicted("GitLab Runners", (COMPONENT,))]
        matches = match_individuals(_gold(), predicted)
        assert {i: g.key for i, g in matches.items()} == {1: "runner"}

    def test_a_second_name_for_a_found_individual_is_a_duplicate_not_an_error(self):
        predicted = [Predicted("runner", (COMPONENT,)), Predicted("GitLab Runners", (COMPONENT,))]
        result = score(_gold(), predicted)
        assert result.duplicates == ["runner"]
        assert result.spurious == []
        assert result.metrics["precision"] == 1.0

    def test_a_wrong_class_under_another_name_of_the_individual_is_mistyped(self):
        right, wrong = Predicted("GitLab Runner", (COMPONENT,)), Predicted("Runner", (SOFTWARE,))
        for predicted in ([wrong, right], [right, wrong]):
            result = score(_gold(), predicted)
            assert result.counts["typed"] == 0, [p.title for p in predicted]
            assert result.duplicates == ["Runner"]
            [mistyped] = result.mistyped
            assert sorted(mistyped["predicted"]) == sorted([COMPONENT, SOFTWARE])
        both_right = [right, Predicted("Runner", (COMPONENT,))]
        assert score(_gold(), both_right).counts["typed"] == 1

    def test_statements_pair_off_strongest_first_whatever_the_order(self):
        weak = Predicted("help alleviate pressure from Puma", (OUTCOME,))
        strong = Predicted("Reduce load on the app server", (GOAL,), (Passage(110, 150),))
        for predicted in ([weak, strong], [strong, weak]):
            matches = match_individuals(_gold(), predicted)
            assert [predicted[i].title for i in matches] == [strong.title]

    def test_of_two_statements_of_one_affinity_the_correctly_typed_one_pairs(self):
        wrong = Predicted("Respond quickly", ("motivation.requirement",), (Passage(100, 160),))
        right = Predicted("Make responses fast", (GOAL,), (Passage(100, 160),))
        for predicted in ([wrong, right], [right, wrong]):
            result = score(_gold(), predicted)
            assert result.counts["typed"] == 1, [p.title for p in predicted]
            assert [s["title"] for s in result.spurious] == ["Respond quickly"]

    def test_statements_pair_so_that_as_many_as_possible_are_found(self):
        # "wide" could be either statement, "narrow" only the first: both are found
        first = GoldIndividual(
            "x", "Serve pages quickly", GOAL, "core", evidence=(Passage(0, 100),)
        )
        second = GoldIndividual(
            "y", "Keep hosting cheap", GOAL, "core", evidence=(Passage(40, 200),)
        )
        gold = Gold("sample", (first, second), (), frozenset())
        wide = Predicted("aaa bbb", (GOAL,), (Passage(50, 90),))
        narrow = Predicted("ccc ddd", (GOAL,), (Passage(10, 30),))
        for predicted in ([wide, narrow], [narrow, wide]):
            result = score(gold, predicted)
            assert result.metrics["recall"] == 1.0, [p.title for p in predicted]
            assert result.metrics["typed_f1"] == 1.0

    def test_a_prediction_that_names_an_individual_never_pairs_with_another_by_passage(self):
        # Named like one gold statement, with the passage of another: a duplicate in any order
        gold = _gold()
        other = GoldIndividual(
            "goal-cost", "Cut cost", GOAL, "supporting", evidence=(Passage(200, 300, "cut cost"),)
        )
        gold = Gold(gold.document_id, (*gold.individuals, other), gold.relationships, gold.excluded)
        stray = Predicted("Alleviate pressure from Puma", (GOAL,), (Passage(200, 300),))
        own = Predicted("Alleviate pressure from Puma", (GOAL,), (Passage(100, 160),))
        for predicted in ([stray, own], [own, stray]):
            result = score(gold, predicted)
            assert result.counts["matched"] == 1, result.counts
            assert result.counts["duplicates"] == 1

    def test_a_prediction_without_a_class_does_not_match_a_statement_by_passage(self):
        predicted = [Predicted("Reduce load on the app server", (), (Passage(110, 150),))]
        assert match_individuals(_gold(), predicted) == {}

    def test_statement_matches_by_overlapping_passage(self):
        predicted = [Predicted("Reduce load on the app server", (GOAL,), (Passage(110, 150),))]
        assert match_individuals(_gold(), predicted)[0].key == "goal-speed"

    def test_statement_matches_by_title_drawn_from_its_evidence(self):
        predicted = [Predicted("help alleviate pressure from Puma", (OUTCOME,))]
        assert match_individuals(_gold(), predicted)[0].key == "goal-speed"

    def test_named_thing_does_not_match_a_statement_by_passage(self):
        predicted = [Predicted("Puma", (SOFTWARE,), (Passage(100, 160),))]
        assert match_individuals(_gold(), predicted) == {}


class TestScore:
    def test_a_perfect_run_scores_one(self):
        gold = _gold()
        predicted = [Predicted(g.title, (g.class_ref,), g.evidence) for g in gold.individuals]
        relationships = [
            PredictedRelationship("GitLab Runner", "uses", "Gitaly"),
            PredictedRelationship("Redis", "serves", "Gitaly"),
        ]
        result = score(gold, predicted, relationships)
        for name in ("recall", "recall_core", "precision", "typed_f1", "relationship_recall"):
            assert result.metrics[name] == 1.0, name
        assert result.missed == [] and result.spurious == [] and result.mistyped == []

    def test_counts_misses_mistypes_spurious_and_distractors(self):
        predicted = [
            Predicted("Gitaly", (SOFTWARE,)),  # found, wrong type
            Predicted("Redis", ("data-store.database",)),  # found, acceptable type
            Predicted("Bash", (SOFTWARE,)),  # a known distractor
            Predicted("Kubernetes", (SOFTWARE,)),  # matches nothing
        ]
        result = score(_gold(), predicted, [PredictedRelationship("Redis", "serves", "Gitaly")])
        assert result.counts["matched"] == 2
        assert result.metrics["recall"] == 0.5
        assert result.metrics["recall_core"] == 1.0
        assert result.metrics["precision"] == 0.5
        assert result.metrics["type_accuracy"] == 0.5
        assert result.metrics["type_accuracy_exact"] == 0.0
        assert result.metrics["typed_recall"] == 0.25
        assert [m["key"] for m in result.mistyped] == ["gitaly"]
        assert result.excluded_hits == ["Bash"]
        assert [s["title"] for s in result.spurious] == ["Kubernetes"]
        assert {m["key"] for m in result.missed} == {"runner", "goal-speed"}
        assert result.metrics["relationship_recall"] == 0.5
        assert result.metrics["relationship_recall_reachable"] == 1.0
        assert result.missed_relationships == ["GitLab Runner uses Gitaly"]

    def test_a_right_class_beside_a_wrong_one_is_mistyped(self):
        predicted = [
            Predicted("Gitaly", (COMPONENT, SOFTWARE, GOAL)),  # the gold class and two others
            Predicted("Redis", (SOFTWARE, "data-store.database")),  # gold and an acceptable one
        ]
        result = score(_gold(), predicted)
        assert [m["key"] for m in result.mistyped] == ["gitaly"]
        assert result.metrics["type_accuracy"] == 0.5
        assert result.metrics["type_accuracy_any"] == 1.0
        assert result.metrics["type_accuracy_exact"] == 1.0
        assert result.metrics["typed_recall"] == 0.25

    def test_a_relationship_end_under_another_name_of_the_individual_counts(self):
        predicted = [
            Predicted("GitLab Runner", (COMPONENT,)),
            Predicted("Runner", (COMPONENT,)),
            Predicted("Gitaly", (COMPONENT,)),
        ]
        result = score(_gold(), predicted, [PredictedRelationship("Runners", "uses", "Gitaly")])
        assert result.duplicates == ["Runner"]
        assert result.metrics["relationship_recall"] == 0.5
        assert result.missed_relationships == ["Redis serves Gitaly"]

    def test_diagnostics_read_every_prediction_standing_for_the_individual(self):
        predicted = [Predicted("GitLab Runner", ()), Predicted("Runner", (COMPONENT,))]
        for order in (predicted, predicted[::-1]):
            metrics = score(_gold(), order).metrics
            assert metrics["type_accuracy"] == 1.0
            assert metrics["type_accuracy_any"] == metrics["type_accuracy_exact"] == 1.0
            assert metrics["layer_accuracy"] == 1.0

    def test_a_title_two_found_statements_share_names_neither_relationship_end(self):
        first = GoldIndividual(
            "x", "Serve pages quickly", GOAL, "core", evidence=(Passage(0, 100),)
        )
        second = GoldIndividual(
            "y", "Keep hosting cheap", GOAL, "core", evidence=(Passage(200, 300),)
        )
        zeta = GoldIndividual("z", "Zeta", COMPONENT, "core")
        gold = Gold(
            "sample", (first, second, zeta), (GoldRelationship("z", "realizes", "x"),), frozenset()
        )
        predicted = [
            Predicted("Reduce load fast", (GOAL,), (Passage(10, 50),)),
            Predicted("Reduce load fast", (GOAL,), (Passage(210, 250),)),
            Predicted("Zeta", (COMPONENT,)),
        ]
        stated = [PredictedRelationship("Zeta", "realizes", "Reduce load fast")]
        for order in (predicted, predicted[::-1], [predicted[1], predicted[0], predicted[2]]):
            result = score(gold, order, stated)
            assert result.metrics["recall"] == 1.0
            assert result.metrics["relationship_recall"] == 0.0

    def test_a_relationship_end_naming_an_individual_the_run_did_not_find_does_not_count(self):
        predicted = [Predicted("Gitaly", (COMPONENT,))]
        result = score(_gold(), predicted, [PredictedRelationship("Redis", "serves", "Gitaly")])
        assert result.metrics["relationship_recall"] == 0.0

    def test_relationship_precision_over_distinct_and_over_resolved_relationships(self):
        predicted = [
            Predicted("GitLab Runner", (COMPONENT,)),
            Predicted("Gitaly", (COMPONENT,)),
            Predicted("Redis", (SOFTWARE,)),
            Predicted("Kubernetes", (SOFTWARE,)),  # matches nothing
        ]
        relationships = [
            PredictedRelationship("GitLab Runner", "uses", "Gitaly"),  # in gold
            PredictedRelationship("Runners", "uses", "Gitaly"),  # the same under an alias: once
            PredictedRelationship("GitLab Runner", "uses", "Gitaly"),  # a repeat: not distinct
            PredictedRelationship("Gitaly", "uses", "Redis"),  # found ends, not in gold
            PredictedRelationship("Kubernetes", "serves", "Gitaly"),  # an unfound end
        ]
        result = score(_gold(), predicted, relationships)
        assert result.counts["distinct_relationships"] == 3
        assert result.counts["resolved_relationships"] == 2
        assert result.counts["correct_relationships"] == 1
        assert result.metrics["relationship_precision"] == round(1 / 3, 4)
        assert result.metrics["relationship_precision_resolved"] == 0.5
        assert result.metrics["relationship_recall"] == 0.5

    def test_an_empty_run_scores_zero_without_dividing_by_zero(self):
        result = score(_gold(), [])
        assert result.metrics["relationship_precision"] == 0.0
        assert result.metrics["recall"] == 0.0
        assert result.metrics["precision"] == 0.0
        assert result.metrics["typed_f1"] == 0.0

    def test_aggregates_over_documents(self):
        gold = _gold()
        perfect = score(gold, [Predicted(g.title, (g.class_ref,)) for g in gold.individuals])
        empty = score(gold, [])
        assert mean_metrics([perfect, empty])["recall"] == 0.5
        assert mean_metrics([]) == {}
        counts = failure_counts([empty])
        assert counts["missed_core"] == 2 and counts["missed_supporting"] == 2
        assert counts["relationship_missed"] == 2


def _gold_with_values() -> Gold:
    """The sample gold, with attribute values on Gitaly and Redis."""
    gold = _gold()
    gitaly, redis, *rest = gold.individuals
    return dataclasses.replace(
        gold,
        individuals=(
            dataclasses.replace(gitaly, data={"type": "internal", "documentation": "prose"}),
            dataclasses.replace(redis, data={"software_type": "cache", "port": 6379}),
            *rest,
        ),
    )


class TestAttributeScoring:
    def test_values_compare_on_found_individuals_and_a_missing_one_counts_against_recall(self):
        gold = _gold_with_values()
        predicted = [
            Predicted("Gitaly", (COMPONENT,), data={"type": "Internal "}),
            Predicted("Redis", (SOFTWARE,), data={"software_type": "dbms"}),
        ]

        result = score(gold, predicted)

        # gold: type (Gitaly), software_type and port (Redis); documentation is prose, not scored
        assert result.counts["gold_values"] == 3
        assert result.counts["gold_values_found"] == 3
        assert result.counts["predicted_values"] == 2
        assert result.counts["correct_values"] == 1
        assert result.metrics["attribute_precision"] == 0.5
        assert result.metrics["attribute_recall"] == round(1 / 3, 4)
        assert {(e["key"], e["attribute"]) for e in result.attribute_errors} == {
            ("redis", "software_type"),
            ("redis", "port"),
        }

    def test_recall_is_over_found_individuals_and_recall_all_over_every_value(self):
        gold = _gold_with_values()
        predicted = [Predicted("Gitaly", (COMPONENT,), data={"type": "internal"})]

        result = score(gold, predicted)

        assert result.metrics["attribute_precision"] == 1.0
        assert result.metrics["attribute_recall"] == 1.0
        assert result.metrics["attribute_recall_all"] == round(1 / 3, 4)

    def test_a_value_gold_lacks_is_wrong_and_values_off_found_individuals_are_only_counted(self):
        gold = _gold_with_values()
        predicted = [
            Predicted("Gitaly", (COMPONENT,), data={"type": "internal", "protocol": "gRPC"}),
            Predicted("Bash", (SOFTWARE,), data={"software_type": "shell"}),
        ]

        attributes = score_attributes(gold, predicted, {0: gold.individuals[0]})

        assert attributes.metrics["attribute_precision"] == 0.5
        assert attributes.counts["predicted_values_unmatched"] == 1

    def test_objects_arrays_and_prose_are_not_scored(self):
        gold = _gold()
        predicted = [
            Predicted(
                "Gitaly",
                (COMPONENT,),
                data={"properties": {"a": 1}, "tags": ["x"], "description": "d"},
            )
        ]

        assert score(gold, predicted).counts["predicted_values"] == 0

    def test_a_split_pools_the_value_counts_so_a_document_with_none_adds_no_zero(self):
        gold = _gold_with_values()
        one_right = score(gold, [Predicted("Gitaly", (COMPONENT,), data={"type": "internal"})])
        nothing_set = score(gold, [Predicted("Gitaly", (COMPONENT,))])
        none_found = score(gold, [])

        means = mean_metrics([one_right, nothing_set, none_found])

        # 1 correct of 1 set; 1 of 2 gold values on found individuals
        assert means["attribute_precision"] == 1.0
        assert means["attribute_recall"] == 0.5
        assert means["attribute_recall_all"] == round(1 / 9, 4)

    def test_a_boolean_never_equals_a_number(self):
        assert value_key(True) != value_key(1)
        assert value_key(2) == value_key(2.0)
        assert value_key("A  b") == value_key("a b")


class TestPredictionsFromTriples:
    def test_typing_triples_become_individuals_and_the_rest_relationships(self):
        triples = [
            {
                "subject": {"kind": "individual", "label": "Gitaly"},
                "predicate": {"label": "is_a"},
                "object": {"kind": "class", "label": "ApplicationComponent", "id": "c1"},
                "provenance": {"text_offset_start": 3, "text_offset_end": 9, "raw": "Gitaly"},
            },
            {
                "subject": {"kind": "individual", "label": "gitaly"},
                "predicate": {"label": "is_a"},
                "object": {"kind": "class", "label": "application.applicationcomponent"},
                "passages": [{"start": 40, "end": 46, "quote": "Gitaly"}],
            },
            {
                "subject": {"kind": "individual", "label": "GitLab Shell"},
                "predicate": {"label": "Uses"},
                "object": {"kind": "individual", "label": "Gitaly"},
            },
        ]
        individuals, relationships = predictions_from_triples(triples, {"c1": COMPONENT})
        assert len(individuals) == 1
        assert individuals[0].title == "Gitaly"
        assert individuals[0].class_refs == (COMPONENT,)
        assert [(p.start, p.end) for p in individuals[0].evidence] == [(3, 9), (40, 46)]
        assert relationships == [PredictedRelationship("GitLab Shell", "uses", "Gitaly")]


class TestGoldFiles:
    """The committed gold files are sound, and each scores perfectly against itself."""

    def test_there_are_benchmark_documents(self):
        assert benchmark_documents()

    @pytest.mark.parametrize("document_id", benchmark_documents())
    def test_gold_file_is_valid(self, document_id):
        assert validate_gold(document_id) == []

    @pytest.mark.parametrize("document_id", benchmark_documents())
    def test_gold_scores_perfectly_against_itself(self, document_id):
        gold = load_gold(document_id)
        titles = {g.key: g.title for g in gold.individuals}
        predicted = [Predicted(g.title, (g.class_ref,), g.evidence) for g in gold.individuals]
        relationships = [
            PredictedRelationship(titles[r.source], r.predicate, titles[r.target])
            for r in gold.relationships
        ]
        result = score(gold, predicted, relationships)
        assert result.missed == []
        assert result.metrics["typed_f1"] == 1.0
        assert result.metrics["relationship_recall"] == 1.0

    def test_validation_reports_a_shared_name_and_evidence_without_offsets(self, tmp_path):
        document_id = benchmark_documents()[0]
        shutil.copy(BENCHMARK_DIR / SCHEMA_BUNDLE, tmp_path / SCHEMA_BUNDLE)
        shutil.copytree(BENCHMARK_DIR / document_id, tmp_path / document_id)
        path = tmp_path / document_id / "gold.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        first, second = data["individuals"][0], data["individuals"][1]
        second["aliases"] = [*second.get("aliases", []), first["title"]]
        del first["evidence"][0]["start"]
        path.write_text(json.dumps(data), encoding="utf-8")

        problems = validate_gold(document_id, tmp_path)
        assert any("is also a name of" in p and second["key"] in p for p in problems), problems
        assert f"{first['key']}: evidence needs quote, start and end" in problems

    def test_a_value_without_a_value_or_with_a_misplaced_quote_is_reported(self, tmp_path):
        document_id = "edit_check"
        shutil.copy(BENCHMARK_DIR / SCHEMA_BUNDLE, tmp_path / SCHEMA_BUNDLE)
        shutil.copytree(BENCHMARK_DIR / document_id, tmp_path / document_id)
        path = tmp_path / document_id / "gold.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        item = data["individuals"][0]
        quote = item["evidence"][0]
        item["data_evidence"] = {
            "unset": dict(quote),
            "moved": {**quote, "start": quote["start"] + 1},
        }
        item["data"] = {**item.get("data", {}), "moved": "x"}
        path.write_text(json.dumps(data), encoding="utf-8")

        problems = validate_gold(document_id, tmp_path)
        assert f"{item['key']}: data_evidence for unset, which has no value" in problems
        assert any(p.startswith(f"{item['key']} moved: quote is not at") for p in problems)

    @pytest.mark.parametrize("document_id", benchmark_documents())
    def test_aliases_do_not_collide_between_individuals(self, document_id):
        gold = load_gold(document_id)
        owners: dict[str, str] = {}
        for individual in gold.individuals:
            for name in individual.names:
                assert owners.setdefault(name, individual.key) == individual.key, name
