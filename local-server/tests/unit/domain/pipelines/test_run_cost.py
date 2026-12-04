"""What a run records about its cost: the token split, and the price of its model (#1573)."""

from adapters.factories.orchestrator_factory import failed_run_llm_metadata, run_llm_metadata
from domain.extraction.llm_calls import TokenTally
from domain.pipelines.entities import PipelineType
from domain.pipelines.orchestration.base import PipelineState
from domain.pipelines.ports import LLMResponse
from domain.pipelines.pricing import MODEL_PRICES, price_for, run_cost_usd


def _response(tokens_in: int, tokens_out: int, tokens_cached: int = 0) -> LLMResponse:
    return LLMResponse(
        content="",
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        duration_ms=1,
        finish_reason="stop",
        model="m",
        tokens_cached=tokens_cached,
    )


def _state(model: str | None) -> PipelineState:
    return PipelineState(
        run_id="r",
        pipeline_type=PipelineType.INDIVIDUAL_EXTRACTION,
        input_data={"model": model} if model else {},
    )


class TestTokenTally:
    def test_it_splits_input_into_full_price_and_cached(self):
        tally = TokenTally()
        tally.add(_response(tokens_in=1000, tokens_out=50, tokens_cached=900))
        tally.add(_response(tokens_in=200, tokens_out=10))

        assert tally.usage() == {
            "tokens_used": 1260,
            "tokens_in": 300,
            "tokens_cached": 900,
            "tokens_out": 60,
        }

    def test_an_empty_tally_is_all_zeros(self):
        assert TokenTally().usage() == {
            "tokens_used": 0,
            "tokens_in": 0,
            "tokens_cached": 0,
            "tokens_out": 0,
        }


class TestPricing:
    def test_a_priced_model_costs_each_kind_of_token_at_its_own_price(self):
        usage = {"tokens_in": 1_000_000, "tokens_cached": 2_000_000, "tokens_out": 100_000}

        # Haiku 5.5: $0.10 input, $0.01 cache read, $0.50 output per million
        assert run_cost_usd(usage, "claude-haiku-5-5") == 0.10 + 0.02 + 0.05

    def test_a_model_without_a_price_has_no_cost(self):
        assert price_for("some/other-model") is None
        assert run_cost_usd({"tokens_in": 5, "tokens_out": 5}, "some/other-model") is None

    def test_a_run_that_recorded_no_token_counts_has_no_cost(self):
        assert run_cost_usd({}, "claude-haiku-5-5") is None

    def test_usage_that_does_not_split_out_cache_reads_has_no_cost(self):
        # tokens_in with cache reads included would be charged them at full price
        assert run_cost_usd({"tokens_in": 1000, "tokens_out": 10}, "claude-haiku-5-5") is None

    def test_the_cache_is_cheaper_than_input_for_every_priced_model(self):
        for price in MODEL_PRICES.values():
            assert price.cache_read < price.input < price.output


class TestRunMetadata:
    def test_a_finished_run_records_its_cost(self):
        result = _state("claude-haiku-5-5")
        result.llm_metadata = {"tokens_in": 1_000_000, "tokens_cached": 0, "tokens_out": 0}

        metadata = run_llm_metadata(_state("claude-haiku-5-5"), result)

        assert metadata["model"] == "claude-haiku-5-5"
        assert metadata["cost_usd"] == 0.10

    def test_a_failed_run_records_what_it_cost_before_it_failed(self):
        error = RuntimeError("boom")
        error.llm_metadata = {"tokens_in": 0, "tokens_cached": 0, "tokens_out": 1_000_000}

        assert failed_run_llm_metadata(_state("claude-haiku-5-5"), error)["cost_usd"] == 0.50

    def test_a_cost_the_orchestrator_already_recorded_is_kept(self):
        result = _state("claude-haiku-5-5")
        result.llm_metadata = {"tokens_in": 1_000_000, "cost_usd": 0.0042}

        assert run_llm_metadata(_state("claude-haiku-5-5"), result)["cost_usd"] == 0.0042

    def test_an_unpriced_model_gets_no_cost_key(self):
        result = _state("x/unpriced")
        result.llm_metadata = {"tokens_in": 10, "tokens_out": 10}

        assert "cost_usd" not in run_llm_metadata(_state("x/unpriced"), result)
