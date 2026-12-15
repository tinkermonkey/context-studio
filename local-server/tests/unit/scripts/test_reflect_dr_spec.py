"""
Unit tests (#2213): the relationship reflection run on the DR spec is costed
from its prompts before any call, priced so the run records its cost, and
refuses to spend without --spend.
"""

import os
import sys

import pytest

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adapters.decision.llm import SYSTEM_PROMPT, build_user_prompt
from scripts.benchmark_external import PRICES
from scripts.reflect_dr_spec import (
    CHARS_PER_TOKEN,
    INSTANCE,
    MODEL,
    OUTPUT_TOKENS,
    estimate_table,
    main,
    projected_cost,
    prompt_tokens,
    sonnet_decision_models,
    tokens_cost,
)


def test_the_decision_model_is_sonnet_priced_from_the_price_card():
    config = sonnet_decision_models()
    instance = config.models[INSTANCE]
    rate_in, _write, _read, rate_out = PRICES[MODEL]
    assert config.default == INSTANCE
    assert (instance.adapter, instance.model) == ("llm", MODEL)
    assert (instance.price_per_mtok_in, instance.price_per_mtok_out) == (rate_in, rate_out)


def test_a_prompt_is_counted_with_the_system_prompt():
    expected = round(
        (len(SYSTEM_PROMPT) + len(build_user_prompt("evidence", {}))) / CHARS_PER_TOKEN
    )
    assert prompt_tokens("evidence", {}) == expected


def test_the_cost_spans_the_output_range_over_one_call_per_prompt():
    rate_in, _write, _read, rate_out = PRICES[MODEL]
    low, high = projected_cost([1_000, 3_000])
    base = 4_000 * rate_in / 1e6
    assert low == pytest.approx(base + 2 * OUTPUT_TOKENS[0] * rate_out / 1e6)
    assert high == pytest.approx(base + 2 * OUTPUT_TOKENS[1] * rate_out / 1e6)


def test_the_table_lists_the_largest_scheme_first_and_a_total():
    table = estimate_table({"product": [100], "security": [200, 300]}).splitlines()
    assert table[2].startswith("| security | 2 | 500 |")
    assert table[3].startswith("| product | 1 | 100 |")
    assert table[-1].startswith("| all | 3 | 600 |")


def test_run_refuses_to_spend_without_the_flag():
    with pytest.raises(SystemExit, match="--spend"):
        main(["run", "--scope", "security"])


def test_refine_refuses_to_spend_without_the_flag():
    with pytest.raises(SystemExit, match="--spend"):
        main(["refine", "--scope", "security"])


def test_tokens_are_costed_at_the_models_prices():
    rate_in, _write, _read, rate_out = PRICES["claude-haiku-5-5"]
    expected = (2_000_000 * rate_in + 100_000 * rate_out) / 1e6
    assert tokens_cost("claude-haiku-5-5", 2_000_000, 100_000) == pytest.approx(expected)
    assert tokens_cost("unpriced-model", 10, 10) is None
