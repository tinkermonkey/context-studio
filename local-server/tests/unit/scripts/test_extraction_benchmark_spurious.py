"""
Unit tests (#1982): the benchmark's spurious items (what recorded runs extract
that matches nothing in gold) are proposed in a gold check, and the verdicts on
them are written back to the gold file.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import copy

import pytest

from scripts.benchmark_spurious import Candidate, RecordedRun, spurious_candidates
from scripts.extraction_benchmark import (
    GOLD_CHECK_IMPLEMENTATION,
    GOLD_CHECK_KEY,
    candidate_operations,
    check_candidates,
    gold_digest,
    near_matches,
    rewrite_gold,
)
from tests.integration.pipelines._harness.benchmark import (
    BENCHMARK_DIR,
    Gold,
    GoldIndividual,
    Passage,
    Predicted,
)

AT = "2026-12-05T12:00:00+00:00"


class _ClassRefs(dict):
    """Class id "id:<ref>" -> its ref."""

    def __missing__(self, identifier):
        if not identifier.startswith("id:"):
            raise KeyError(identifier)
        return identifier[3:]

    def __contains__(self, identifier):
        return isinstance(identifier, str) and identifier.startswith("id:")


CLASS_REF = _ClassRefs()


def gold() -> Gold:
    return Gold(
        document_id="doc",
        individuals=(
            GoldIndividual(
                key="gitaly",
                title="Gitaly",
                class_ref="application.applicationcomponent",
                tier="core",
                evidence=(Passage(100, 160, "Gitaly provides high-level RPC access"),),
            ),
            GoldIndividual(
                key="praefect",
                title="Praefect",
                class_ref="application.applicationcomponent",
                tier="core",
                aliases=("Gitaly Cluster router",),
                evidence=(Passage(300, 340, "Praefect routes requests"),),
            ),
        ),
        relationships=(),
        excluded=frozenset({"gitlab doc"}),  # name keys, as load_gold makes them
    )


def predicted(title, ref="technology.artifact", at=None):
    evidence = (Passage(at, at + 20, f"quote of {title}"),) if at is not None else ()
    return Predicted(title, (ref,), evidence)


class TestSpuriousCandidates:
    def test_deduplicated_by_name_with_runs_title_class_and_earliest_passage(self):
        runs = [
            RecordedRun("replay a", (predicted("Log directory", at=900), predicted("Gitaly"))),
            RecordedRun("B take 1", (predicted("log directories", at=500),)),
            RecordedRun(
                "B take 2",
                (
                    predicted("Log directory", "technology.node", at=700),
                    predicted("Puma", "technology.systemsoftware", at=50),
                ),
            ),
        ]

        candidates = spurious_candidates(gold(), runs)

        assert [c.title for c in candidates] == ["Log directory", "Puma"]
        log = candidates[0]
        assert log.runs == ["replay a", "B take 1", "B take 2"]
        assert log.classes == ["technology.artifact", "technology.node"]
        assert log.passage == Passage(500, 520, "quote of log directories")

    def test_gold_names_aliases_and_excluded_entries_are_not_candidates(self):
        runs = [
            RecordedRun(
                "replay a",
                (
                    predicted("Gitaly", "application.applicationcomponent"),
                    predicted("Gitaly Cluster router"),
                    predicted("GitLab docs"),
                ),
            )
        ]

        assert spurious_candidates(gold(), runs) == []

    def test_a_run_counts_once_however_often_it_names_a_candidate(self):
        runs = [RecordedRun("A take 2", (predicted("Puma"), predicted("Puma", "technology.node")))]

        [puma] = spurious_candidates(gold(), runs)

        assert puma.runs == ["A take 2"]


class TestNearMatches:
    ENTITIES = {"gitaly": "ent-gitaly", "praefect": "ent-praefect"}

    def test_a_name_sharing_most_words_with_a_gold_name_or_alias(self):
        candidate = Candidate("Gitaly Cluster router service", passage=Passage(0, 10, "x"))

        assert near_matches(candidate, gold(), self.ENTITIES) == [
            ("ent-praefect", "praefect", 0.75)
        ]

    def test_a_passage_sharing_most_of_a_gold_passage(self):
        candidate = Candidate("RPC access layer", passage=Passage(110, 150, "RPC access"))

        assert near_matches(candidate, gold(), self.ENTITIES) == [("ent-gitaly", "gitaly", 1.0)]

    def test_only_individuals_in_the_dataset_are_offered(self):
        candidate = Candidate("RPC access layer", passage=Passage(110, 150, "RPC access"))

        assert near_matches(candidate, gold(), {"praefect": "ent-praefect"}) == []

    def test_unrelated_names_are_not_offered(self):
        assert near_matches(Candidate("Puma"), gold(), self.ENTITIES) == []


class TestCandidateOperations:
    def test_an_individual_create_per_candidate_with_its_evidence_runs_and_near_matches(self):
        candidate = Candidate(
            "RPC access layer",
            classes=["unknown.class", "technology.node", "technology.artifact"],
            runs=["replay a", "B take 1"],
            passage=Passage(110, 150, "RPC access"),
        )
        class_id = {"technology.node": "id:technology.node", "technology.artifact": "id:x"}

        operations, mapping, skipped = candidate_operations(
            [candidate], 17, class_id, "src-1", gold(), {"gitaly": "ent-gitaly"}
        )

        [operation] = operations
        assert operation["ref"] == "spurious-1"
        assert operation["fields"] == {
            "title": "RPC access layer",
            "class_ids": ["id:technology.node"],
        }
        assert operation["notes"] == (
            "spurious candidate: proposed by 2 of 17 recorded runs (replay a, B take 1);"
            " also typed technology.artifact"
        )
        assert operation["evidence"] == [
            {"source_id": "src-1", "page": None, "start": 110, "end": 150, "quote": "RPC access"}
        ]
        assert operation["alternatives"] == [
            {"kind": "existing", "entity_id": "ent-gitaly", "similarity": 1.0}
        ]
        assert mapping == {
            "spurious-1": {
                "title": "RPC access layer",
                "runs": 2,
                "alternatives": {"ent-gitaly": "gitaly"},
            }
        }
        assert skipped == []

    def test_a_candidate_with_no_class_in_the_schema_is_left_out(self):
        candidate = Candidate("Thing", classes=["unknown.class"], runs=["a", "b"])

        operations, mapping, skipped = candidate_operations([candidate], 17, {}, "s", gold(), {})

        assert operations == [] and mapping == {}
        assert skipped == ["'Thing' (unknown.class)"]


# ---------------------------------------------------------------- write-gold


def gold_file() -> dict:
    return {
        "format": "extraction-benchmark/1",
        "individuals": [
            {
                "key": "gitaly",
                "title": "Gitaly",
                "class": "application.applicationcomponent",
                "tier": "core",
                "description": "Git RPC service.",
                "evidence": [{"quote": "Gitaly", "start": 100, "end": 106}],
            }
        ],
        "relationships": [],
        "excluded": [{"label": "GitLab docs", "reason": "Navigation."}],
    }


def candidates_proposal() -> dict:
    """A spurious-candidates proposal, as the API returns it: all pending."""
    candidates = [
        Candidate(
            "Gitaly service", ["application.applicationservice"], ["a", "b"], Passage(100, 106)
        ),
        Candidate("Puma", ["technology.systemsoftware"], ["a", "b", "c"], Passage(10, 14, "Puma")),
    ]
    operations, mapping, _ = candidate_operations(
        candidates,
        17,
        {c.classes[0]: f"id:{c.classes[0]}" for c in candidates},
        "src-1",
        gold(),
        {"gitaly": "ent-gitaly"},
    )
    # The near match of "Gitaly service" is gitaly, by name
    assert mapping["spurious-1"]["alternatives"] == {"ent-gitaly": "gitaly"}
    return {
        "id": "proposal-2",
        "taxonomy_id": "tax-1",
        "client_metadata": {
            GOLD_CHECK_KEY: {
                "document": "doc",
                "elements": {},
                "relationships": {},
                "candidates": mapping,
            }
        },
        "operations": [
            {**o, "id": f"op-{o['seq']}", "status": "pending", "added_by_reviewer": False}
            for o in operations
        ],
    }


def decide(proposal, seq, status, decision=None, **fields):
    """Set an operation's outcome and return its decision, as the gold API lists it."""
    operation = next(o for o in proposal["operations"] if o["seq"] == seq)
    operation["status"] = status
    for name in ("reason", "reason_code", "applied_fields", "result_entity_id", "matched"):
        if fields.get(name) is not None:
            operation[name] = fields[name]
    return {
        "operation_id": operation["id"],
        "seq": seq,
        "decision": decision or ("rejected" if status == "rejected" else "applied"),
        "decided_by": "user",
        "decided_at": AT,
        "applied_fields": fields.get("applied_fields"),
        "reason": fields.get("reason"),
        "reason_code": fields.get("reason_code"),
        "annotations": fields.get("annotations"),
        "superseded_at": None,
    }


def rewrite(gold, proposal, decisions):
    return rewrite_gold(gold, proposal, decisions, CLASS_REF).gold


class TestWriteGoldCandidates:
    def test_accepted_it_is_a_new_checked_supporting_individual_with_its_passage(self):
        proposal = candidates_proposal()
        decision = decide(proposal, 2, "applied", result_entity_id="ent-new")

        written = rewrite(gold_file(), proposal, [decision])

        added = written["individuals"][-1]
        assert added == {
            "key": "puma",
            "title": "Puma",
            "class": "technology.systemsoftware",
            "tier": "supporting",
            "description": "",
            "evidence": [{"quote": "Puma", "start": 10, "end": 14}],
            "checked": {"by": "user", "at": AT, "proposal": "proposal-2"},
        }

    def test_accepted_with_a_tier_and_another_class(self):
        proposal = candidates_proposal()
        edit = {"title": "Puma", "class_ids": ["id:technology.node"]}
        decision = decide(
            proposal,
            2,
            "applied",
            decision="applied_with_edits",
            applied_fields=edit,
            result_entity_id="ent-new",
            annotations={"tier": "core"},
        )

        added = rewrite(gold_file(), proposal, [decision])["individuals"][-1]

        assert (added["class"], added["tier"]) == ("technology.node", "core")

    def test_accepted_as_a_near_match_its_title_is_an_alias_of_that_individual(self):
        proposal = candidates_proposal()
        decision = decide(proposal, 1, "applied", result_entity_id="ent-gitaly")

        written = rewrite(gold_file(), proposal, [decision])

        assert len(written["individuals"]) == 1
        gitaly = written["individuals"][0]
        assert gitaly["aliases"] == ["Gitaly service"]
        assert "checked" not in gitaly  # the alias is the verdict; gitaly was checked before

    def test_an_alias_gold_already_has_is_not_added_twice(self):
        proposal = candidates_proposal()
        source = gold_file()
        source["individuals"][0]["aliases"] = ["Gitaly services"]
        decision = decide(proposal, 1, "applied", result_entity_id="ent-gitaly")

        assert rewrite(source, proposal, [decision]) == source

    @pytest.mark.parametrize(
        ("reason", "reason_code", "written"),
        [
            ("Only named in a command", "mentioned_only", "Only named in a command"),
            (None, "too_generic", "Too generic to be an element."),
        ],
    )
    def test_rejected_it_goes_to_excluded(self, reason, reason_code, written):
        proposal = candidates_proposal()
        decision = decide(proposal, 2, "rejected", reason=reason, reason_code=reason_code)

        result = rewrite(gold_file(), proposal, [decision])

        assert result["excluded"][-1] == {"label": "Puma", "reason": written}
        assert len(result["individuals"]) == 1

    def test_a_rejected_title_with_a_slash_is_not_excluded_but_noted(self):
        # An excluded label's " / " separates names: written as is, it would exclude its parts
        proposal = candidates_proposal()
        proposal["client_metadata"][GOLD_CHECK_KEY]["candidates"]["spurious-2"][
            "title"
        ] = "Puma / Unicorn"
        decision = decide(proposal, 2, "rejected", reason="Not an element.")

        result = rewrite_gold(gold_file(), proposal, [decision], CLASS_REF)

        assert result.gold["excluded"] == gold_file()["excluded"]
        assert any("'Puma / Unicorn' is not excluded" in note for note in result.notes)

    @pytest.mark.parametrize(
        ("titles", "excluded"),
        [(["Puma", "Puma worker"], False), (["Puma server", "Puma worker"], True)],
    )
    def test_split_it_is_excluded_unless_a_part_keeps_its_title(self, titles, excluded):
        # #2139: a part keeping the title is the candidate, added as the reviewer added it
        proposal = candidates_proposal()
        candidate = next(o for o in proposal["operations"] if o["seq"] == 2)
        decisions = [decide(proposal, 2, "rejected", reason_code="split")]
        for seq, title in enumerate(titles, start=10):
            proposal["operations"].append(
                {
                    **candidate,
                    "id": f"op-{seq}",
                    "seq": seq,
                    "ref": f"part-{seq}",
                    "added_by_reviewer": True,
                    "split_from": candidate["id"],
                    "fields": {**candidate["fields"], "title": title},
                }
            )
            decisions.append(decide(proposal, seq, "applied"))

        result = rewrite(gold_file(), proposal, decisions)

        assert ("Puma" in {e["label"] for e in result["excluded"]}) is excluded
        assert [i["title"] for i in result["individuals"][1:]] == titles

    def test_accepted_as_a_gold_individual_no_longer_in_the_file_is_noted(self):
        proposal = candidates_proposal()
        decision = decide(proposal, 1, "applied", result_entity_id="ent-gitaly")
        without_gitaly = {**gold_file(), "individuals": []}

        result = rewrite_gold(without_gitaly, proposal, [decision], CLASS_REF)

        assert result.gold["individuals"] == []
        assert any("'gitaly', which is no longer in the file" in note for note in result.notes)

    def test_accepted_as_a_gold_individual_it_was_not_offered_is_an_alias_of_it(self):
        # #2135: a near match found since it was proposed, not one of its alternatives
        proposal = candidates_proposal()
        decision = decide(proposal, 2, "applied", result_entity_id="ent-gitaly", matched=True)

        result = rewrite_gold(
            gold_file(), proposal, [decision], CLASS_REF, gold_keys={"ent-gitaly": "gitaly"}
        )

        assert [i["key"] for i in result.gold["individuals"]] == ["gitaly"]
        assert result.gold["individuals"][0]["aliases"] == ["Puma"]

    @pytest.mark.parametrize("new_first", [True, False])
    def test_accepted_as_one_another_candidate_made_is_an_alias_of_it_in_any_order(self, new_first):
        # #2135: one landed earlier in the same review; the seqs decide nothing
        proposal = candidates_proposal()
        made, matched = (2, 1) if new_first else (1, 2)
        decisions = [
            decide(proposal, made, "applied", result_entity_id="ent-made"),
            decide(proposal, matched, "applied", result_entity_id="ent-made", matched=True),
        ]

        written = rewrite(gold_file(), proposal, decisions)

        titles = {1: "Gitaly service", 2: "Puma"}
        added = written["individuals"][1:]
        assert [i["title"] for i in added] == [titles[made]]
        assert added[0]["aliases"] == [titles[matched]]

    def test_accepted_as_an_individual_that_is_no_gold_individual_is_noted(self):
        proposal = candidates_proposal()
        decision = decide(proposal, 2, "applied", result_entity_id="ent-other", matched=True)

        result = rewrite_gold(gold_file(), proposal, [decision], CLASS_REF)

        assert result.gold == gold_file()
        assert any("ent-other, which is no gold individual" in n for n in result.notes)

    def test_undecided_candidates_change_nothing_and_writing_again_adds_nothing(self):
        proposal = candidates_proposal()
        assert rewrite(gold_file(), proposal, []) == gold_file()

        decisions = [
            decide(proposal, 1, "applied", result_entity_id="ent-gitaly"),
            decide(proposal, 2, "applied", result_entity_id="ent-new"),
        ]
        once = rewrite(gold_file(), proposal, decisions)

        assert rewrite(copy.deepcopy(once), proposal, decisions) == once


# ---------------------------------------------------------------- check --spurious


class _FakeApi:
    """Just enough of the API for check --spurious."""

    def __init__(self, dataset=True, proposals=(), status="pending"):
        self.dataset = dataset
        self.proposals = list(proposals)
        self.status = status
        self.bodies = []

    def get(self, path, **query):
        if path == "/api/datasets":
            return [{"id": "ds-1", "identifier": "gold-check-edit_check"}] if self.dataset else []
        if path == "/api/proposals":
            return {"items": self.proposals}
        if path == "/api/individuals":
            return {"items": [{"id": "ent-1", "title": "Edit check"}]}
        if path == "/api/sources":
            return {"items": [{"id": "source-1", "status": "ready"}]}
        if path.endswith("/text"):
            return {"text": (BENCHMARK_DIR / "edit_check" / "source.md").read_text("utf-8")}
        raise AssertionError(path)

    def post(self, path, body, **query):
        self.bodies.append((path, query, body))
        operations = [
            {**o, "id": f"op-{o['seq']}", "status": self.status} for o in body["operations"]
        ]
        return {"id": "proposal-1", "operations": operations}


def gold_check(status, candidates=False, digest="older-digest"):
    """A gold check (or candidates) proposal in the dataset, as the list summarises it."""
    meta = {"candidates": {"spurious-1": {}}} if candidates else {}
    return {
        "id": "proposal-0",
        "status": status,
        "client_metadata": {GOLD_CHECK_KEY: meta, "origin": {"digest": digest}},
    }


class _FakeSchema:
    taxonomy_id = "tax-1"
    class_id = {"technology.artifact": "id:technology.artifact"}


RUNS = [
    RecordedRun("replay a", (predicted("Thing one", at=0), predicted("Thing two", at=10))),
    RecordedRun("B take 1", (predicted("Thing one", at=5),)),
]


class TestCheckCandidates:
    def test_proposes_what_enough_runs_agree_on_for_review_in_the_gold_check_dataset(self):
        api = _FakeApi()

        proposal = check_candidates(api, _FakeSchema(), "edit_check", 2, RUNS)

        assert proposal["id"] == "proposal-1"
        [(_, dry, _), (_, _, body)] = api.bodies
        assert dry == {"dry_run": "true"}
        assert body["review_only"] is True  # #1628: no approval policy applies it
        assert body["dataset_id"] == "ds-1"
        assert body["client_metadata"]["origin"]["implementation_id"] == GOLD_CHECK_IMPLEMENTATION
        meta = body["client_metadata"][GOLD_CHECK_KEY]
        assert meta["document"] == "edit_check"
        assert [c["title"] for c in meta["candidates"].values()] == ["Thing one"]
        assert body["operations"][0]["evidence"][0]["source_id"] == "source-1"

    def test_min_runs_one_takes_every_candidate(self):
        api = _FakeApi()

        check_candidates(api, _FakeSchema(), "edit_check", 1, RUNS)

        assert len(api.bodies[-1][2]["operations"]) == 2

    def test_without_the_gold_check_dataset_it_says_to_check_the_gold_first(self):
        with pytest.raises(SystemExit, match="Run check --document edit_check"):
            check_candidates(_FakeApi(dataset=False), _FakeSchema(), "edit_check", 2, RUNS)

    def test_an_open_candidates_proposal_stops_it(self):
        api = _FakeApi(proposals=[gold_check("open", candidates=True)])
        with pytest.raises(SystemExit, match="proposal-0 still holds spurious candidates"):
            check_candidates(api, _FakeSchema(), "edit_check", 2, RUNS)

    def test_an_open_gold_check_stops_it(self):
        # Its creates are not applied yet: there is no checked gold to compare with
        api = _FakeApi(proposals=[gold_check("open")])
        with pytest.raises(SystemExit, match="proposal-0 still holds gold to review"):
            check_candidates(api, _FakeSchema(), "edit_check", 2, RUNS)

    @pytest.mark.parametrize("candidates", [False, True])
    def test_a_reviewed_check_not_written_back_stops_it(self, candidates):
        api = _FakeApi(proposals=[gold_check("done", candidates, gold_digest("edit_check"))])
        with pytest.raises(SystemExit, match="Run write-gold --document edit_check first"):
            check_candidates(api, _FakeSchema(), "edit_check", 2, RUNS)

    def test_checks_written_back_or_reverted_do_not_stop_it(self):
        api = _FakeApi(
            proposals=[
                gold_check("done", False, "older-digest"),
                gold_check("done", True, "older-digest"),
                gold_check("reverted", True, gold_digest("edit_check")),
                {"id": "other", "status": "open", "client_metadata": {}},
            ]
        )

        assert check_candidates(api, _FakeSchema(), "edit_check", 2, RUNS)["id"] == "proposal-1"

    def test_an_operation_the_approval_policy_applied_stops_it(self):
        with pytest.raises(SystemExit, match="approval policy"):
            check_candidates(_FakeApi(status="applied"), _FakeSchema(), "edit_check", 2, RUNS)
