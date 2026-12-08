"""The summary scripts/run_pipeline.py ends a run with."""

from dataclasses import replace

from domain.pipelines.bootstrap import register_pipelines
from domain.pipelines.entities import PipelineRunStatus, PipelineType
from domain.pipelines.orchestration.base import PipelineState
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from scripts.run_pipeline import summarize_run

SELECTION = register_pipelines(
    PipelineImplementationRegistry(), PipelineConfigurationRegistry()
).resolve(PipelineType.LITMUS_DRAFTING, None, None)


def _state(**fields) -> PipelineState:
    state = PipelineState(
        run_id="script-run",
        pipeline_type=PipelineType.LITMUS_DRAFTING,
        input_data={},
        current_status=PipelineRunStatus.COMPLETED,
    )
    return replace(state, **fields)


def test_summary_names_what_ran_and_the_results_counts_proposal_and_cost():
    state = _state(
        result={
            "status": "completed_with_warnings",
            "pairs_found": 4,
            "tests_proposed": 2,
            "proposal_id": "prop-1",
            "cost_usd": 0.0123,
            "pairs": [{}, {}, {}],
            "keep_rule": {"min_agreement": 0.8, "min_examples": 3},
        }
    )

    lines = summarize_run(SELECTION, state).splitlines()

    assert lines[0] == "pipeline: litmus_drafting"
    assert f"implementation: {SELECTION.implementation_id}" in lines
    assert f"configuration: {SELECTION.configuration_ref}" in lines
    assert "status: completed_with_warnings" in lines
    assert "pairs_found: 4" in lines
    assert "proposal_id: prop-1" in lines
    assert "cost_usd: 0.0123" in lines
    assert "pairs: 3 items" in lines
    assert "keep_rule: 2 entries" in lines


def test_summary_adds_the_llm_usage_the_result_does_not_carry():
    state = _state(
        result={"proposal_id": "prop-1", "cost_usd": 0.5},
        llm_metadata={"model": "m", "tokens_in": 10, "cost_usd": 9.9, "wall_ms": 120},
    )

    lines = summarize_run(SELECTION, state).splitlines()

    assert "status: completed" in lines
    assert "model: m" in lines
    assert "tokens_in: 10" in lines
    assert "wall_ms: 120" in lines
    assert "cost_usd: 0.5" in lines
    assert "cost_usd: 9.9" not in lines


def test_summary_of_a_run_with_no_result_still_reports_its_status():
    lines = summarize_run(SELECTION, _state(result=None)).splitlines()

    assert "status: completed" in lines
