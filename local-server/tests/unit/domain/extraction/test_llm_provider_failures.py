"""
Unit tests for LLM provider failures in triple extraction.

A provider that fails to answer says nothing about the text. A failure that may
pass (a rate limit, a server error, a timeout) is asked again after a short
wait, within the same attempts as an incomplete response. One that cannot pass
(a rejected key, an unknown model) is not asked again. A failure that any other
text would meet too is reported as such, so a run of many chunks can stop. The
tokens of every response count, whether or not the extraction used it. These
rules are the extraction service's for each call; the relate call
(ExtractionService.relate) shows them.
"""

import json
import os
import sys
from types import SimpleNamespace

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

import pytest

from domain.extraction.llm_calls import MAX_LLM_ATTEMPTS as _MAX_LLM_ATTEMPTS
from domain.extraction.services import ExtractionService
from domain.pipelines.exceptions import (
    LLMProviderError,
    LLMRateLimitError,
    LLMRequestRefusedError,
    LLMTransientError,
)
from domain.pipelines.ports import LLMResponse

TEXT = "Nextflow runs on Slurm."

# What every scripted response costs: 10 tokens in, 5 out
RESPONSE_TOKENS = 15


def _typing(label):
    return {
        "subject": {"kind": "individual", "label": label},
        "predicate": {"label": "is_a"},
        "object": {"kind": "class", "label": "Tool"},
        "confidence": 0.9,
        "provenance": {"raw": label},
    }


TYPED = [_typing("Nextflow"), _typing("Slurm")]
RELATED = json.dumps(
    {
        "triples": [
            {
                "subject": {"kind": "individual", "label": "Nextflow"},
                "predicate": {"label": "runs on"},
                "object": {"kind": "individual", "label": "Slurm"},
                "confidence": 0.8,
                "provenance": {"raw": "runs on"},
            }
        ]
    }
)
CUT_SHORT = RELATED[:40]

SERVER_ERROR = LLMTransientError("OpenRouter API error: 503")
TIMEOUT = LLMTransientError("OpenRouter did not answer: ReadTimeout")
RATE_LIMIT = LLMRateLimitError("OpenRouter rate limit exceeded")
BAD_KEY = LLMRequestRefusedError("OpenRouter API key is invalid or unauthorized")
NO_MODEL = LLMRequestRefusedError("Model not found on OpenRouter: model-1")
# A failure the provider's client already retried: neither transient nor a refusal
SDK_OUTAGE = LLMProviderError("The anthropic provider answered with a server error: 529")


class _ScriptedLLM:
    """
    Answers each call with the next scripted step: an exception is raised, a
    string is returned as a complete response's content.
    """

    def __init__(self, *steps):
        self._steps = list(steps)
        self.calls: list[str] = []
        self.forgotten: list[dict] = []

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        self.calls.append(user_prompt)
        step = self._steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return LLMResponse(
            content=step,
            tokens_in=10,
            tokens_out=5,
            duration_ms=1.0,
            finish_reason="stop",
            model=model,
        )

    def forget(self, **request):
        self.forgotten.append(request)


class _BareOntologyRepo:
    """A taxonomy with no classes or relationship types."""

    def get_taxonomy(self, taxonomy_id):
        return SimpleNamespace(id=taxonomy_id, title="Tools")

    def list_concept_schemes(self, taxonomy_id, limit=None):
        return []

    def list_property_definitions(self, *args, **kwargs):
        return []


def _extract(llm):
    """Run one relate call; returns (result, the waits between attempts)."""
    waits: list[float] = []
    service = ExtractionService(
        ontology_repo=_BareOntologyRepo(),
        embedding_service=None,
        llm=llm,
        nlp=None,
        reference_sources=[],
        event_publisher=None,
        extraction_repo=None,
        extraction_run_repo=None,
        sleep=waits.append,
    )
    result = service.relate(TEXT, TYPED, "tax-1", "model-1", 0.0)
    return result, waits


def _labels(result):
    return [(t["subject"]["label"], t["predicate"]["label"]) for t in result.triples]


EXPECTED = [("Nextflow", "runs on")]


class TestTransientFailureIsAskedAgain:
    @pytest.mark.parametrize("failure", [SERVER_ERROR, TIMEOUT, RATE_LIMIT])
    def test_a_failure_that_may_pass_then_an_answer_yields_the_answers_triples(self, failure):
        llm = _ScriptedLLM(failure, RELATED)
        result, waits = _extract(llm)
        assert _labels(result) == EXPECTED
        assert result.failure_reason is None
        assert result.warnings == []
        # The same request is made again, after one wait
        assert llm.calls[0] == llm.calls[1]
        assert len(llm.calls) == 2
        assert len(waits) == 1 and waits[0] > 0
        # No response was rejected, so there is none to forget
        assert llm.forgotten == []

    def test_each_wait_is_longer_than_the_one_before_and_all_are_short(self):
        llm = _ScriptedLLM(SERVER_ERROR, SERVER_ERROR, RELATED)
        result, waits = _extract(llm)
        assert _labels(result) == EXPECTED
        assert len(waits) == _MAX_LLM_ATTEMPTS - 1
        assert waits == sorted(waits) and waits[0] < waits[-1]
        assert sum(waits) <= 10

    def test_an_incomplete_response_is_asked_again_without_waiting(self):
        llm = _ScriptedLLM(CUT_SHORT, RELATED)
        result, waits = _extract(llm)
        assert _labels(result) == EXPECTED
        assert waits == []

    def test_failures_and_incomplete_responses_share_the_attempts(self):
        llm = _ScriptedLLM(SERVER_ERROR, CUT_SHORT, RELATED)
        result, _ = _extract(llm)
        assert _labels(result) == EXPECTED
        assert len(llm.calls) == _MAX_LLM_ATTEMPTS

        llm = _ScriptedLLM(CUT_SHORT, SERVER_ERROR, CUT_SHORT, RELATED)
        result, _ = _extract(llm)
        assert len(llm.calls) == _MAX_LLM_ATTEMPTS
        assert result.triples == []
        assert result.incomplete_response is True


class TestFailureThatNeverPasses:
    def test_a_server_error_on_every_attempt_fails_this_text_only(self):
        llm = _ScriptedLLM(*[SERVER_ERROR] * _MAX_LLM_ATTEMPTS)
        result, waits = _extract(llm)
        assert len(llm.calls) == _MAX_LLM_ATTEMPTS
        # No wait after the last attempt
        assert len(waits) == _MAX_LLM_ATTEMPTS - 1
        assert result.triples == []
        assert result.failure_reason == (
            "The LLM request for derive_relationships still failed after"
            f" {_MAX_LLM_ATTEMPTS} attempts: OpenRouter API error: 503"
        )
        assert result.warnings == [f"Extraction failed: {result.failure_reason}"]
        assert result.incomplete_response is False
        # The reason is the provider's, written for the caller
        assert result.provider_failed is True
        # Another text may be answered: the provider may be back by then
        assert result.provider_refused is False

    def test_a_rate_limit_on_every_attempt_is_a_refusal_any_text_would_meet(self):
        llm = _ScriptedLLM(*[RATE_LIMIT] * _MAX_LLM_ATTEMPTS)
        result, _ = _extract(llm)
        assert len(llm.calls) == _MAX_LLM_ATTEMPTS
        assert result.failure_reason == (
            "The LLM request for derive_relationships still failed after"
            f" {_MAX_LLM_ATTEMPTS} attempts: OpenRouter rate limit exceeded"
        )
        assert result.provider_failed is True
        assert result.provider_refused is True
        assert result.incomplete_response is False


class TestAttemptsThatFailedInDifferentWays:
    """
    No one failure outlasted the attempts, so the extraction says so and
    reports the last. A rate limit that was not met by every attempt is no
    refusal any other text would meet: it was never asked again.
    """

    @staticmethod
    def _mixed(last):
        return (
            "The LLM gave no complete answer for derive_relationships in"
            f" {_MAX_LLM_ATTEMPTS} attempts that failed in different ways, the last with: {last}"
        )

    @pytest.mark.parametrize(
        "attempts",
        [
            (SERVER_ERROR, SERVER_ERROR, RATE_LIMIT),
            (CUT_SHORT, CUT_SHORT, RATE_LIMIT),
            (RATE_LIMIT, SERVER_ERROR, RATE_LIMIT),
            (RATE_LIMIT, CUT_SHORT, RATE_LIMIT),
        ],
        ids=["503-503-429", "cut-cut-429", "429-503-429", "429-cut-429"],
    )
    def test_a_rate_limit_not_met_by_every_attempt_is_no_refusal(self, attempts):
        llm = _ScriptedLLM(*attempts)
        result, _ = _extract(llm)
        assert len(llm.calls) == _MAX_LLM_ATTEMPTS
        assert result.triples == []
        assert result.failure_reason == self._mixed("OpenRouter rate limit exceeded")
        assert "still failed after" not in result.failure_reason
        assert result.provider_failed is True
        assert result.provider_refused is False
        assert result.incomplete_response is False

    def test_rate_limits_then_a_server_error_reports_the_server_error(self):
        llm = _ScriptedLLM(RATE_LIMIT, RATE_LIMIT, SERVER_ERROR)
        result, _ = _extract(llm)
        assert result.failure_reason == self._mixed("OpenRouter API error: 503")
        assert result.provider_failed is True
        assert result.provider_refused is False

    def test_provider_failures_then_an_incomplete_response_is_an_incomplete_response(self):
        llm = _ScriptedLLM(RATE_LIMIT, SERVER_ERROR, CUT_SHORT)
        result, _ = _extract(llm)
        assert result.failure_reason.startswith(
            self._mixed("it holds no complete JSON object")[:-1]
        )
        assert "still incomplete after" not in result.failure_reason
        assert result.incomplete_response is True
        assert result.provider_failed is False
        assert result.provider_refused is False

    def test_two_kinds_of_failure_that_may_pass_are_one_way_of_failing(self):
        # A server error and a timeout are both "the provider did not answer"
        llm = _ScriptedLLM(SERVER_ERROR, TIMEOUT, SERVER_ERROR)
        result, _ = _extract(llm)
        assert result.failure_reason == (
            "The LLM request for derive_relationships still failed after"
            f" {_MAX_LLM_ATTEMPTS} attempts: OpenRouter API error: 503"
        )


class TestFailureThatCannotPass:
    @pytest.mark.parametrize("refusal", [BAD_KEY, NO_MODEL])
    def test_a_refusal_is_not_asked_again(self, refusal):
        llm = _ScriptedLLM(refusal, RELATED)
        result, waits = _extract(llm)
        assert len(llm.calls) == 1
        assert waits == []
        assert result.triples == []
        assert result.failure_reason == str(refusal)
        assert result.provider_failed is True
        assert result.provider_refused is True
        assert result.incomplete_response is False

    def test_a_failure_the_providers_client_already_retried_is_not_asked_again(self):
        llm = _ScriptedLLM(SDK_OUTAGE, RELATED)
        result, waits = _extract(llm)
        assert len(llm.calls) == 1
        assert waits == []
        assert result.triples == []
        # Its reason is the provider's, written for the caller
        assert result.failure_reason == str(SDK_OUTAGE)
        assert result.provider_failed is True
        # The next text may be answered
        assert result.provider_refused is False

    def test_a_failure_of_no_known_kind_is_not_asked_again(self):
        llm = _ScriptedLLM(RuntimeError("OpenRouter response missing 'usage' field"), RELATED)
        result, waits = _extract(llm)
        assert len(llm.calls) == 1
        assert waits == []
        assert result.failure_reason == "OpenRouter response missing 'usage' field"
        # Its reason is not known to be written for the caller
        assert result.provider_failed is False
        assert result.provider_refused is False

    def test_a_complete_extraction_is_no_refusal(self):
        result, _ = _extract(_ScriptedLLM(RELATED))
        assert result.failure_reason is None
        assert result.provider_failed is False
        assert result.provider_refused is False


class TestTokensOfEveryAttemptCount:
    def test_a_response_that_never_completes_counts_every_attempt(self):
        llm = _ScriptedLLM(*[CUT_SHORT] * _MAX_LLM_ATTEMPTS)
        result, _ = _extract(llm)
        assert result.incomplete_response is True
        assert result.metadata["tokens_used"] == _MAX_LLM_ATTEMPTS * RESPONSE_TOKENS

    def test_a_refusal_after_a_rejected_response_keeps_what_that_response_cost(self):
        llm = _ScriptedLLM(CUT_SHORT, BAD_KEY)
        result, _ = _extract(llm)
        assert result.provider_refused is True
        assert result.metadata["tokens_used"] == RESPONSE_TOKENS

    def test_a_call_that_raised_has_no_tokens_to_count(self):
        llm = _ScriptedLLM(*[SERVER_ERROR] * _MAX_LLM_ATTEMPTS)
        result, _ = _extract(llm)
        assert result.metadata["tokens_used"] == 0

    def test_a_rejected_response_counts_in_an_extraction_that_then_completes(self):
        llm = _ScriptedLLM(CUT_SHORT, SERVER_ERROR, RELATED)
        result, _ = _extract(llm)
        assert _labels(result) == EXPECTED
        assert result.metadata["tokens_used"] == 2 * RESPONSE_TOKENS
