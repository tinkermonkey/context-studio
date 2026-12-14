"""
Unit tests (#2155): near-duplicate gold individuals are proposed in a gold
check with the individual each set keeps as their one near match, and a
person's verdicts on them are written back to the gold file.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import json

import pytest

from scripts.extraction_benchmark import (
    GOLD_CHECK_IMPLEMENTATION,
    ApiError,
    GOLD_CHECK_KEY,
    check_duplicates,
    duplicate_operations,
    duplicate_sets,
    rewrite_gold,
)
from tests.integration.pipelines._harness.benchmark import BENCHMARK_DIR
from tests.unit.scripts.test_extraction_benchmark_spurious import AT, CLASS_REF, decide

KEPT, OTHER, THIRD = "needs-s3", "requires-s3", "s3-required"


def gold_file() -> dict:
    """Three wordings of one requirement, one with a relationship, and an excluded fourth."""

    def requirement(key, title, cls="motivation.requirement"):
        return {
            "key": key,
            "title": title,
            "class": cls,
            "tier": "supporting",
            "description": "",
            "evidence": [{"quote": "requires S3", "start": 10, "end": 21}],
            "checked": {"by": "user", "at": AT, "proposal": "proposal-0"},
        }

    return {
        "format": "extraction-benchmark/1",
        "individuals": [
            requirement(KEPT, "GitLab requires S3"),
            requirement(OTHER, "Require S3", "motivation.constraint"),
            {**requirement(THIRD, "S3 is required"), "aliases": ["S3 needed"]},
            requirement("gitlab", "GitLab", "application.applicationcollaboration"),
        ],
        "relationships": [
            {"source": "gitlab", "predicate": "associated-with", "target": OTHER, "evidence": []}
        ],
        "excluded": [
            {"label": "S3 requirement", "reason": "Duplicate"},
            {"label": "Ubuntu / RHEL", "reason": "Qualifiers."},
        ],
    }


SETS = [
    {"keep": KEPT, "merge": [OTHER, THIRD], "excluded": ["S3 requirement"], "why": "One sentence."}
]


def sets_file(tmp_path, sets) -> object:
    path = tmp_path / "sets.json"
    path.write_text(json.dumps({"sets": sets}), encoding="utf-8")
    return path


def duplicates_proposal(entity_of=None) -> dict:
    """The near-duplicates proposal, as the API returns it: all pending."""
    gold = gold_file()
    class_id = {i["class"]: f"id:{i['class']}" for i in gold["individuals"]}
    operations, mapping = duplicate_operations(
        gold, SETS, class_id, "src-1", entity_of or {KEPT: "ent-kept"}
    )
    return {
        "id": "proposal-3",
        "taxonomy_id": "tax-1",
        "client_metadata": {GOLD_CHECK_KEY: {"document": "doc", **mapping}},
        "operations": [
            {**o, "id": f"op-{o['seq']}", "status": "pending", "added_by_reviewer": False}
            for o in operations
        ],
    }


def rewrite(proposal, decisions, gold=None):
    return rewrite_gold(
        gold or gold_file(), proposal, decisions, CLASS_REF, gold_keys={"ent-kept": KEPT}
    )


def individual(written, key):
    return next((i for i in written["individuals"] if i["key"] == key), None)


class TestDuplicateSets:
    def test_reads_the_sets_a_file_names(self, tmp_path):
        assert duplicate_sets(gold_file(), sets_file(tmp_path, SETS)) == SETS

    def test_a_name_inside_a_slash_label_can_be_named(self, tmp_path):
        sets = [{"keep": KEPT, "excluded": ["RHEL"], "why": "."}]
        assert duplicate_sets(gold_file(), sets_file(tmp_path, sets)) == sets

    @pytest.mark.parametrize(
        "sets, problem",
        [
            ([{"keep": "nope", "merge": [OTHER], "why": ""}], "no gold individual 'nope'"),
            ([{"keep": KEPT, "excluded": ["Nope"], "why": ""}], "no excluded label 'Nope'"),
            ([{"keep": KEPT, "merge": [], "why": ""}], "names nothing to fold into"),
            (
                [
                    {"keep": KEPT, "merge": [OTHER], "why": ""},
                    {"keep": THIRD, "merge": [OTHER], "why": ""},
                ],
                "set 2: 'requires-s3' is in another set",
            ),
        ],
    )
    def test_refuses_what_the_gold_file_lacks_or_names_twice(self, tmp_path, sets, problem):
        with pytest.raises(SystemExit, match=problem):
            duplicate_sets(gold_file(), sets_file(tmp_path, sets))


class TestDuplicateOperations:
    def test_each_one_to_fold_in_is_offered_the_kept_individual_as_its_near_match(self):
        proposal = duplicates_proposal()
        meta = proposal["client_metadata"][GOLD_CHECK_KEY]

        first, second, label = proposal["operations"]

        assert [first["ref"], second["ref"]] == [OTHER, THIRD]
        assert first["fields"] == {"title": "Require S3", "class_ids": ["id:motivation.constraint"]}
        assert first["alternatives"] == [
            {"kind": "existing", "entity_id": "ent-kept", "similarity": None}
        ]
        assert "fold into 'GitLab requires S3'" in first["notes"]
        assert "One sentence." in first["notes"]
        assert first["evidence"][0]["source_id"] == "src-1"
        assert meta["elements"][THIRD]["aliases"] == ["S3 needed"]
        # The excluded label is a candidate offered the kept individual
        assert label["fields"]["title"] == "S3 requirement"
        assert meta["candidates"][label["ref"]]["alternatives"] == {"ent-kept": KEPT}
        assert meta["relationships"] == {}


class TestWriteGoldDuplicates:
    def test_used_as_existing_it_folds_into_the_kept_individual(self):
        proposal = duplicates_proposal()
        decisions = [
            decide(proposal, 1, "applied", result_entity_id="ent-kept", matched=True),
            decide(proposal, 2, "applied", result_entity_id="ent-kept", matched=True),
        ]

        written = rewrite(proposal, decisions).gold

        assert individual(written, OTHER) is None and individual(written, THIRD) is None
        kept = individual(written, KEPT)
        assert kept["aliases"] == ["Require S3", "S3 is required", "S3 needed"]
        assert "acceptable_classes" not in kept
        # Its relationships move to the kept individual
        assert written["relationships"][0]["target"] == KEPT

    def test_a_class_noted_also_defensible_joins_the_kept_individuals_acceptable_classes(self):
        proposal = duplicates_proposal()
        decision = decide(
            proposal,
            1,
            "applied",
            result_entity_id="ent-kept",
            matched=True,
            annotations={"also_defensible": ["id:motivation.constraint"]},
        )

        kept = individual(rewrite(proposal, [decision]).gold, KEPT)

        assert kept["acceptable_classes"] == ["motivation.constraint"]

    def test_an_excluded_label_used_as_existing_is_an_alias_and_no_longer_excluded(self):
        proposal = duplicates_proposal()
        decision = decide(proposal, 3, "applied", result_entity_id="ent-kept")

        result = rewrite(proposal, [decision])

        assert individual(result.gold, KEPT)["aliases"] == ["S3 requirement"]
        assert [e["label"] for e in result.gold["excluded"]] == ["Ubuntu / RHEL"]
        assert any("no longer excluded" in note for note in result.notes)

    def test_each_name_of_a_slash_label_is_its_own_candidate_and_only_it_is_unexcluded(self):
        gold = gold_file()
        sets = [{"keep": KEPT, "excluded": ["Ubuntu / RHEL"], "why": "Platforms."}]
        class_id = {i["class"]: f"id:{i['class']}" for i in gold["individuals"]}
        operations, mapping = duplicate_operations(
            gold, sets, class_id, "src-1", {KEPT: "ent-kept"}
        )
        assert [o["fields"]["title"] for o in operations] == ["Ubuntu", "RHEL"]
        proposal = {
            "id": "proposal-3",
            "taxonomy_id": "tax-1",
            "client_metadata": {GOLD_CHECK_KEY: {"document": "doc", **mapping}},
            "operations": [
                {**o, "id": f"op-{o['seq']}", "status": "pending", "added_by_reviewer": False}
                for o in operations
            ],
        }
        decision = decide(proposal, 1, "applied", result_entity_id="ent-kept")

        result = rewrite(proposal, [decision])

        assert individual(result.gold, KEPT)["aliases"] == ["Ubuntu"]
        assert [e["label"] for e in result.gold["excluded"]] == ["S3 requirement", "RHEL"]

    def test_a_folded_name_that_is_part_of_a_slash_label_takes_only_that_part(self):
        gold = gold_file()
        gold["excluded"].append({"label": "Require S3 / S3 bucket", "reason": "Duplicate"})
        proposal = duplicates_proposal()
        decision = decide(proposal, 1, "applied", result_entity_id="ent-kept", matched=True)

        result = rewrite(proposal, [decision], gold)

        labels = [e["label"] for e in result.gold["excluded"]]
        assert labels == ["S3 requirement", "Ubuntu / RHEL", "S3 bucket"]

    def test_a_tier_noted_on_a_folded_name_is_said_not_written(self):
        proposal = duplicates_proposal()
        decision = decide(proposal, 1, "applied", result_entity_id="ent-kept", matched=True)
        decision["annotations"] = {"tier": "core"}

        result = rewrite(proposal, [decision])

        assert individual(result.gold, KEPT)["tier"] == "supporting"
        assert any("tier 'core'" in note for note in result.notes)

    def test_an_excluded_label_rejected_stays_excluded_as_it_was(self):
        proposal = duplicates_proposal()
        decision = decide(proposal, 3, "rejected", reason="Not the same.")

        assert rewrite(proposal, [decision]).gold == gold_file()

    def test_accepted_as_new_it_stays_a_separate_individual_checked_by_this_review(self):
        proposal = duplicates_proposal()
        decision = decide(proposal, 1, "applied", result_entity_id="ent-new")

        other = individual(rewrite(proposal, [decision]).gold, OTHER)

        assert other["title"] == "Require S3"
        assert other["checked"]["proposal"] == "proposal-3"

    def test_undecided_sets_change_nothing(self):
        assert rewrite(duplicates_proposal(), []).gold == gold_file()


class _FakeApi:
    """Just enough of the API for check --duplicates on edit_check."""

    def __init__(self, dataset=True, kept_in_dataset=False, proposals=()):
        self.dataset = dataset
        self.individuals = [{"id": "ent-kept", "title": "Edit check"}] if kept_in_dataset else []
        self.proposals = list(proposals)
        self.bodies = []

    def get(self, path, **query):
        if path == "/api/datasets":
            return [{"id": "ds-1", "identifier": "gold-check-edit_check"}] if self.dataset else []
        if path == "/api/proposals":
            return {"items": self.proposals}
        if path == "/api/individuals":
            return {"items": self.individuals}
        if path == "/api/sources":
            return {"items": [{"id": "source-1", "status": "ready"}]}
        if path.endswith("/text"):
            return {"text": (BENCHMARK_DIR / "edit_check" / "source.md").read_text("utf-8")}
        raise AssertionError(path)

    def upload(self, path, body, filename, data):
        self.bodies.append((path, {}, body))
        return {"id": "source-1", "status": "ready"}

    def post(self, path, body, **query):
        self.bodies.append((path, query, body))
        if path == "/api/datasets":
            self.dataset = True
            return {"id": "ds-1", "identifier": body["identifier"]}
        if path.endswith("/apply"):
            # The kept individuals land in the dataset
            self.individuals = [{"id": "ent-kept", "title": "Edit check"}]
            return {"id": "kept", "operations": [{"id": "op-1", "status": "applied"}]}
        operations = [
            {**o, "id": f"op-{o['seq']}", "status": "pending"} for o in body["operations"]
        ]
        return {"id": f"proposal-{len(self.bodies)}", "operations": operations}


class _FakeSchema:
    taxonomy_id = "tax-1"

    def __init__(self):
        gold = json.loads((BENCHMARK_DIR / "edit_check" / "gold.json").read_text("utf-8"))
        self.class_id = {i["class"]: f"id:{i['class']}" for i in gold["individuals"]}


def edit_check_sets(tmp_path):
    gold = json.loads((BENCHMARK_DIR / "edit_check" / "gold.json").read_text("utf-8"))
    kept = next(i for i in gold["individuals"] if i["key"] == "edit-check")
    other = next(i for i in gold["individuals"] if i["key"] != kept["key"])
    return sets_file(tmp_path, [{"keep": kept["key"], "merge": [other["key"]], "why": "Test."}])


class TestCheckDuplicates:
    def test_puts_the_kept_individuals_in_the_dataset_then_proposes_the_sets(self, tmp_path):
        api = _FakeApi()

        proposal = check_duplicates(api, _FakeSchema(), "edit_check", edit_check_sets(tmp_path))

        paths = [path for path, _, _ in api.bodies]
        assert paths == ["/api/proposals", "/api/proposals", "/api/proposals/proposal-2/apply"] + [
            "/api/proposals",
            "/api/proposals",
        ]
        kept_body = api.bodies[1][2]
        assert [o["fields"]["title"] for o in kept_body["operations"]] == ["Edit Check"]
        assert GOLD_CHECK_KEY not in kept_body.get("client_metadata", {})  # write-gold ignores it
        body = api.bodies[-1][2]
        assert body["review_only"] is True
        assert body["client_metadata"]["origin"]["implementation_id"] == GOLD_CHECK_IMPLEMENTATION
        assert body["operations"][0]["alternatives"][0]["entity_id"] == "ent-kept"
        assert proposal["id"] == "proposal-5"

    def test_a_kept_individual_already_in_the_dataset_is_not_put_there_again(self, tmp_path):
        api = _FakeApi(kept_in_dataset=True)

        check_duplicates(api, _FakeSchema(), "edit_check", edit_check_sets(tmp_path))

        assert [path for path, _, _ in api.bodies] == ["/api/proposals", "/api/proposals"]

    def test_with_no_dataset_yet_it_makes_one_and_reads_the_source_in(self, tmp_path):
        api = _FakeApi(dataset=False)

        proposal = check_duplicates(api, _FakeSchema(), "edit_check", edit_check_sets(tmp_path))

        paths = [path for path, _, _ in api.bodies]
        assert paths[:2] == ["/api/datasets", "/api/sources"]
        assert api.bodies[0][2]["identifier"] == "gold-check-edit_check"
        assert proposal["operations"][0]["alternatives"][0]["entity_id"] == "ent-kept"

    def test_a_class_the_workspace_lacks_stops_it_before_anything_is_made(self, tmp_path):
        api = _FakeApi(dataset=False)
        schema = _FakeSchema()
        schema.class_id = {}

        with pytest.raises(SystemExit, match="has no class"):
            check_duplicates(api, schema, "edit_check", edit_check_sets(tmp_path))
        assert api.bodies == []

    def test_kept_individuals_that_do_not_apply_stop_it(self, tmp_path):
        api = _FakeApi()
        api.post = lambda path, body, **query: (  # type: ignore[method-assign]
            {"id": "kept", "operations": [{"id": "op-1", "status": "failed"}]}
        )

        with pytest.raises(ApiError, match="did not apply"):
            check_duplicates(api, _FakeSchema(), "edit_check", edit_check_sets(tmp_path))

    def test_an_open_gold_check_stops_it(self, tmp_path):
        open_check = {"id": "proposal-0", "status": "open", "client_metadata": {GOLD_CHECK_KEY: {}}}
        api = _FakeApi(proposals=[open_check])
        with pytest.raises(SystemExit, match="proposal-0 still holds gold to review"):
            check_duplicates(api, _FakeSchema(), "edit_check", edit_check_sets(tmp_path))
