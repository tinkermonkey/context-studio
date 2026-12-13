"""
Unit tests: the one rule by which every orchestrator takes the model,
temperature and output-token limit of an LLM call
(domain/pipelines/orchestration/base.py): what the run's input names, then
what the configuration the orchestrator was built with names. No orchestrator
has a model of its own.
"""

import pytest

from domain.pipelines.exceptions import PipelineInputError
from domain.pipelines.orchestration.base import implementation_settings, llm_parameters

CONFIG = {"model": "configured", "temperature": 0.2, "max_tokens": 3000}


class TestTheRule:
    def test_the_runs_input_wins(self):
        named = {"model": "named", "temperature": 0.9, "max_tokens": 500}

        assert llm_parameters(named, CONFIG, 2000) == named

    def test_what_the_input_leaves_out_is_the_configurations(self):
        assert llm_parameters({"text": "t"}, CONFIG, 2000) == CONFIG

    def test_each_parameter_is_taken_on_its_own(self):
        assert llm_parameters({"max_tokens": 700}, CONFIG, 2000) == {**CONFIG, "max_tokens": 700}

    def test_a_temperature_of_zero_in_the_input_is_a_temperature(self):
        assert llm_parameters({"temperature": 0.0}, CONFIG, 2000)["temperature"] == 0.0

    def test_no_limit_named_is_the_stages_own(self):
        assert llm_parameters({"model": "m"}, {}, 2000) == {
            "model": "m",
            "temperature": 0.0,
            "max_tokens": 2000,
        }

    def test_no_limit_named_and_none_of_the_stages_is_none(self):
        assert llm_parameters({"model": "m"}, None)["max_tokens"] is None

    @pytest.mark.parametrize("input_data, config", [({}, {}), ({"model": ""}, None)])
    def test_no_model_named_is_an_input_error(self, input_data, config):
        with pytest.raises(PipelineInputError, match="model is required"):
            llm_parameters(input_data, config, 2000)


class TestNoModelOfTheirOwn:
    def test_implementation_settings_carry_no_run_parameters(self):
        settings = implementation_settings({**CONFIG, "top_n": 8, "sources": ["DBpedia"]})

        assert settings == {"top_n": 8, "sources": ["DBpedia"]}
