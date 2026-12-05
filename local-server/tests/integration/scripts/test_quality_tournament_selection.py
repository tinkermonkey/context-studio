"""
What the tournament measures is chosen like any run (scripts/quality_tournament.py):
its benchmark pass takes an implementation and a configuration, its variants
say which implementation, configuration and model they run, its telemetry and
digest are labeled with what ran, and its stale-cassette gate and the
triple-corpus guard follow the chosen target.

Nothing here loads a model or replays a corpus.
"""

import argparse
import asyncio
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dataclasses import replace

import pytest

import scripts.quality_tournament as quality_tournament
from domain.pipelines.selection import RUN_PARAMETERS
from scripts import benchmark_replay
from scripts.benchmark_replay import DocumentResult, resolve_target, summarize
from scripts.quality_tournament import (
    EXIT_BENCHMARK_NOT_SCORED,
    EXIT_STALE_CASSETTES,
    Variant,
    _amain,
    _emit_scoreboard_row,
    _exit_code,
    _guard,
    _make_default_variant,
    _other_guards,
    _render_benchmark_section,
    _render_scoreboard_digest,
    _render_stale_section,
    _stale_for_target,
    _write_benchmark_report,
    scenario_input,
    triple_corpus_target,
)
from tests.fixtures.pipeline_fixtures import load_fixture
from tests.integration.pipelines._harness.report import MetricsEmitter

TWO_PASS = "default"
# A configuration of the two-pass implementation the triple corpus was not recorded with
OTHER_CONFIGURATION = "two-pass-other"


class _Resolver:
    """A resolver whose one selection runs a given orchestrator class."""

    def __init__(self, selection, orchestrator):
        self._selection = replace(selection, implementation=orchestrator)

    def resolve(self, *_):
        return self._selection


FIND_THEN_TYPE = "find_then_type"
_GROUPS = ("dev", "holdout", "bootstrap", "wave4", "arxiv")


def _row(variant: str, strict_f1: float = 0.93, **ran: str) -> dict:
    """A variant's result as `_run_variant` returns it, with the keys the renderers read."""
    metrics = {
        "strict_f1": strict_f1,
        "soft_f1": strict_f1 + 0.01,
        "candidate_recall": 1.0,
        "predicate_recall": 1.0,
        "label_accuracy_strict": 1.0,
        "label_accuracy_soft": 1.0,
    }
    return {
        "variant": variant,
        "implementation": ran.get("implementation", TWO_PASS),
        "configuration": ran.get("configuration", "extraction-default"),
        "model": ran.get("model", "claude-haiku-5-5"),
        "tuned_knobs": {},
        "error_report_json": "report.json",
        **{group: dict(metrics) for group in _GROUPS},
    }


def _variant(name: str, implementation: str, configuration: str) -> Variant:
    async def run_scenario(config, scenario):
        return []

    return Variant(
        name=name,
        base_config={},
        knob_space={},
        run_scenario=run_scenario,
        implementation=implementation,
        configuration=configuration,
    )


class TestWhatTheVariantsRun:
    def test_the_default_variants_run_the_registered_implementation_with_its_recorded_model(self):
        target = triple_corpus_target()
        implementations, configurations = benchmark_replay.pipeline_registries()
        registered = configurations.get_latest(
            benchmark_replay.PIPELINE_TYPE, TWO_PASS, "extraction-default"
        )

        assert target.implementation == TWO_PASS
        assert target.configuration == "extraction-default"
        assert target.model == registered.config["model"]
        for grounding, name in ((False, "default"), (True, "default+grounding")):
            variant = _make_default_variant(None, grounding=grounding)
            assert variant.name == name
            assert variant.implementation == TWO_PASS
            assert variant.configuration == target.configuration
            assert variant.model == target.model

    def test_a_corpus_scenario_runs_with_its_configurations_model_not_the_fixtures(self):
        """Every orchestrator honours a model in its input: the fixture's must not reach it."""
        fixture = load_fixture("individual_extraction", "sme_waypoint_business_operations")
        assert fixture["model"] == "claude-opus-4-7", "the fixture pins a model"
        stripped = scenario_input("sme_waypoint_business_operations")
        assert not set(stripped) & set(RUN_PARAMETERS)
        assert stripped["text"] == fixture["text"]
        for target in (triple_corpus_target(),):
            run_input = target.run_input(stripped)
            assert run_input["model"] == "claude-haiku-5-5"

    async def test_the_open_v1_variant_runs_with_its_configurations_model(self, monkeypatch):
        seen: list[dict] = []

        class Recording:
            def __init__(self, **_):
                pass

            async def execute(self, state):
                seen.append(dict(state.input_data))
                state.result = {"triples": []}
                return state

        resolver = benchmark_replay.pipeline_resolver()
        selection = resolver.resolve(benchmark_replay.PIPELINE_TYPE, "open_v1")
        monkeypatch.setattr(
            benchmark_replay,
            "pipeline_resolver",
            lambda: _Resolver(selection, Recording),
        )
        variant = quality_tournament._make_open_v1_variant(None, None)
        assert variant.model == selection.parameters["model"]
        await variant.run_scenario(variant.base_config, "sme_waypoint_business_operations")
        (run_input,) = seen
        assert run_input["model"] == selection.parameters["model"]
        assert run_input["model"] != "claude-opus-4-7"
        assert run_input["max_tokens"] == selection.parameters["max_tokens"]

    def test_no_variant_and_no_helper_of_the_removed_grounded_variant_remains(self):
        assert not [name for name in dir(quality_tournament) if "grounded" in name.lower()]
        assert not hasattr(quality_tournament, "DEFAULT_PIPELINE_MODEL")


class TestGuard:
    def test_the_guard_is_the_row_of_the_variant_that_runs_the_target(self):
        results = [_row("default+grounding", 0.5), _row("default", 0.93), _row("open_v1", 0.03)]
        guard = _guard(results, {}, resolve_target(TWO_PASS))

        assert guard["applies"] is True
        assert (guard["variant"], guard["status"]) == ("default", "scored")
        assert guard["strict_f1"] == 0.93
        assert guard["soft_f1"] == pytest.approx(0.94)
        assert guard["model"] == "claude-haiku-5-5"

    def test_the_guard_does_not_apply_to_an_implementation_no_variant_runs(self):
        """The `default` row is there to be read, and is not taken for find_then_type's."""
        guard = _guard([_row("default", 0.93)], {}, resolve_target(FIND_THEN_TYPE))

        assert guard["applies"] is False
        assert "find_then_type" in guard["reason"]
        assert "strict_f1" not in guard

    def test_the_guard_does_not_apply_to_another_configuration_of_the_recorded_implementation(
        self,
    ):
        """The triple corpus was recorded with one configuration; its row is that one's."""
        target = replace(resolve_target(TWO_PASS), configuration=OTHER_CONFIGURATION)
        guard = _guard([_row("default", 0.93)], {}, target)

        assert guard["applies"] is False
        assert OTHER_CONFIGURATION in guard["reason"]
        assert "extraction-default" in guard["reason"]
        assert "strict_f1" not in guard

    def test_the_corpus_measure_is_reported_under_its_own_name_when_it_is_not_the_targets(self):
        results = [_row("default", 0.93)]
        for target in (
            resolve_target(FIND_THEN_TYPE),
            replace(resolve_target(TWO_PASS), configuration=OTHER_CONFIGURATION),
        ):
            (other,) = _other_guards(results, {}, target)
            assert (other["implementation"], other["configuration"]) == (
                TWO_PASS,
                "extraction-default",
            )
            assert (other["status"], other["strict_f1"]) == ("scored", 0.93)
        assert _other_guards(results, {}, resolve_target(TWO_PASS)) == []
        stale = {"default": {"calls": 17, "misses": 3}}
        (other,) = _other_guards(results, stale, resolve_target(FIND_THEN_TYPE))
        assert other["status"] == "stale" and "strict_f1" not in other

    def test_a_guard_that_applies_but_has_no_score_says_why(self):
        target = resolve_target(TWO_PASS)
        unregistered = _guard([_row("open_v1")], {}, target)
        assert (unregistered["applies"], unregistered["status"]) == (True, "not_registered")
        assert "strict_f1" not in unregistered
        stale = {"default": {"calls": 17, "misses": 3}}
        assert _guard([_row("default")], stale, target)["status"] == "stale"
        assert "strict_f1" not in _guard([_row("default")], stale, target)


class TestStaleGate:
    VARIANTS = {
        "default": _variant("default", TWO_PASS, "extraction-default"),
        "default+grounding": _variant("default+grounding", TWO_PASS, "extraction-default"),
        "open_v1": _variant("open_v1", "open_v1", "extraction-open-v1"),
    }

    def test_only_variants_that_run_the_target_gate_the_run(self):
        stale = {name: {"calls": 4, "misses": 1} for name in ("default+grounding", "open_v1")}

        assert _stale_for_target(stale, self.VARIANTS, resolve_target(TWO_PASS)) == [
            "default+grounding"
        ]
        assert _stale_for_target(stale, self.VARIANTS, resolve_target(FIND_THEN_TYPE)) == []

    def test_a_variant_of_the_implementation_with_another_configuration_does_not_gate(self):
        """Two-pass with another configuration is not what the triple-corpus variants run."""
        stale = {"default": {"calls": 17, "misses": 3}}
        target = replace(resolve_target(TWO_PASS), configuration=OTHER_CONFIGURATION)
        assert _stale_for_target(stale, self.VARIANTS, target) == []
        assert _stale_for_target(stale, self.VARIANTS, resolve_target(TWO_PASS)) == ["default"]

    def test_a_stale_benchmark_recording_is_named_with_the_command_that_records_it(self):
        target = resolve_target(FIND_THEN_TYPE)
        results = [
            DocumentResult("edit_check", "stale", calls=40, misses=12),
            DocumentResult("gitlab_architecture", "not_recorded"),
        ]
        section = _render_stale_section({}, results, target)

        assert section.startswith("## STALE CASSETTES")
        assert "`find_then_type` with `extraction-find-then-type`: 12 of 40" in section
        assert f"benchmark_replay.py --record --spend {target.flags}" in section
        assert "record_default_cassettes" not in section

    @pytest.mark.parametrize(
        "gating, status, expected",
        [
            ([], "scored", 0),
            (["default"], "scored", EXIT_STALE_CASSETTES),
            ([], "stale", EXIT_STALE_CASSETTES),
            (["default"], "not_recorded", EXIT_STALE_CASSETTES),
            ([], "not_recorded", EXIT_BENCHMARK_NOT_SCORED),
            ([], "failed", EXIT_BENCHMARK_NOT_SCORED),
            ([], "partial", EXIT_BENCHMARK_NOT_SCORED),
        ],
    )
    def test_the_run_exits_zero_only_when_the_targets_numbers_can_be_read(
        self, gating, status, expected
    ):
        assert _exit_code(gating, status) == expected
        assert 0 not in (EXIT_STALE_CASSETTES, EXIT_BENCHMARK_NOT_SCORED)
        assert EXIT_STALE_CASSETTES != EXIT_BENCHMARK_NOT_SCORED

    def test_nothing_stale_renders_nothing(self):
        scored = [DocumentResult("edit_check", "not_recorded")]
        assert _render_stale_section({}, scored, resolve_target(TWO_PASS)) == ""
        assert _render_stale_section({}) == ""


class TestLabels:
    def test_a_scoreboard_row_holds_the_model_and_configuration_that_ran(self, tmp_path):
        emitter = MetricsEmitter(tmp_path)
        _emit_scoreboard_row(emitter, "dev", _row("default+grounding"), {"strict_f1": 0.9})
        target = resolve_target(FIND_THEN_TYPE)
        _emit_scoreboard_row(emitter, "benchmark_dev", target.describe(), {"typed_f1": 0.46})

        (metrics_file,) = tmp_path.iterdir()
        variant_row, benchmark_row = (
            json.loads(line) for line in metrics_file.read_text().splitlines()
        )
        assert variant_row["model"] == "claude-haiku-5-5"
        assert variant_row["config_ref"] == "extraction-default"
        assert variant_row["implementation"] == TWO_PASS
        assert variant_row["variant"] == "default+grounding"
        assert variant_row["fixture_id"] == "dev"
        assert benchmark_row["model"] == target.model
        assert benchmark_row["config_ref"] == "extraction-find-then-type"
        assert benchmark_row["implementation"] == FIND_THEN_TYPE
        assert "variant" not in benchmark_row
        assert benchmark_row["metrics"] == {"typed_f1": 0.46}

    def test_a_label_never_replaces_a_field_of_the_row(self, tmp_path):
        MetricsEmitter(tmp_path).emit(
            pipeline_type="t",
            fixture_id="dev",
            model="m",
            config_ref="c",
            config_version=1,
            metrics={},
            labels={"model": "other", "variant": "v"},
        )
        (metrics_file,) = tmp_path.iterdir()
        row = json.loads(metrics_file.read_text())
        assert (row["model"], row["variant"]) == ("m", "v")

    def test_the_digest_says_what_each_variant_ran_and_decides_no_promotion(self):
        results = [_row("default"), _row("open_v1", 0.03, implementation="open_v1")]
        digest = _render_scoreboard_digest("run-1", results, {})

        assert "## What each variant ran" in digest
        assert (
            "- **default**: implementation `default`, configuration "
            "`extraction-default`, model `claude-haiku-5-5`"
        ) in digest
        assert "- **open_v1**: implementation `open_v1`" in digest
        assert "A/B Evaluation" not in digest and "grounded_v1" not in digest

    @pytest.mark.parametrize("implementation", [TWO_PASS, FIND_THEN_TYPE])
    def test_the_benchmark_section_is_headed_by_what_ran(self, implementation, tmp_path):
        target = resolve_target(implementation)
        results = [DocumentResult("edit_check", "not_recorded")]
        guard = _guard([_row("default", 0.93)], {}, target)
        section = _render_benchmark_section(
            results, summarize(results, target), tmp_path / "b.json", target, guard
        )

        assert section.startswith(
            f"## Benchmark: `{implementation}` with `{target.configuration}` ({target.model})"
        )
        assert f"benchmark_replay.py --record --spend {target.flags}" in section
        assert f"`{benchmark_replay.cassette_dir(target).name}/`" in section
        if implementation == FIND_THEN_TYPE:
            assert "Triple-corpus guard: not applicable" in section
            assert "0.930" not in section
        else:
            assert "Triple-corpus guard: the `default` variant's dev strict-F1 0.930" in section

    def test_the_benchmark_report_says_what_ran_and_carries_the_guard(self, tmp_path, monkeypatch):
        monkeypatch.setattr(quality_tournament, "_EXPERIMENTS_REPORTS_DIR", tmp_path)
        target = resolve_target(FIND_THEN_TYPE)
        results = [DocumentResult("edit_check", "not_recorded")]
        rows = [_row("default", 0.93)]
        guard = _guard(rows, {}, target)
        path = _write_benchmark_report(
            "run-1", results, summarize(results, target), guard, _other_guards(rows, {}, target)
        )

        report = json.loads(path.read_text())
        assert report["implementation"] == FIND_THEN_TYPE
        assert report["configuration"] == "extraction-find-then-type"
        assert report["model"] == target.model
        assert report["status"] == "not_recorded"
        assert report["guard"]["applies"] is False
        (other,) = report["other_guards"]
        assert (other["implementation"], other["strict_f1"]) == (TWO_PASS, 0.93)


class TestTargetFlags:
    @pytest.mark.parametrize(
        "implementation, configuration",
        [("no_such", None), (FIND_THEN_TYPE, "extraction-default"), ("open_v1", None)],
    )
    def test_a_target_that_cannot_run_ends_the_tournament_before_it_loads_anything(
        self, implementation, configuration, capsys
    ):
        args = argparse.Namespace(implementation=implementation, configuration=configuration)
        assert asyncio.run(_amain(args)) == 1
        assert "ERROR" in capsys.readouterr().out

    def test_the_flags_reach_the_tournament(self, monkeypatch):
        seen = {}

        async def fake_amain(args):
            seen.update(vars(args))
            return 0

        monkeypatch.setattr(quality_tournament, "_amain", fake_amain)
        monkeypatch.setattr(
            sys,
            "argv",
            ["quality_tournament.py", "--implementation", FIND_THEN_TYPE, "--configuration", "c"],
        )
        assert quality_tournament.main() == 0
        assert (seen["implementation"], seen["configuration"]) == (FIND_THEN_TYPE, "c")
        assert seen["pipeline"] == "individual"

        monkeypatch.setattr(sys, "argv", ["quality_tournament.py"])
        quality_tournament.main()
        assert (seen["implementation"], seen["configuration"]) == (None, None)
