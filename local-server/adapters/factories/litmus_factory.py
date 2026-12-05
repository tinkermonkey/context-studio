"""LitmusMeasurement from config.json's litmus section, for the app and the scripts."""

from __future__ import annotations

from config import Settings
from domain.decision.ports import DecisionModels
from domain.litmus.measurement import LitmusMeasurement
from domain.litmus.services import LitmusService
from domain.litmus.value_objects import KeepRule
from utils.logger import get_logger

logger = get_logger(__name__)


def build_litmus_measurement(
    settings: Settings, litmus_service: LitmusService, decision_models: DecisionModels
) -> LitmusMeasurement:
    """
    Measures litmus tests with config.json's litmus section (#1994). A
    litmus.decision_model naming no configured instance is reported here and
    left out, so measuring uses the decision models' default.
    """
    litmus = settings.litmus
    model = litmus.decision_model
    if model is not None and model not in settings.decision_models.models:
        logger.warning(
            "litmus.decision_model %r is not a configured decision model; litmus tests"
            " are measured with the default (%r)",
            model,
            settings.decision_models.default,
        )
        model = None
    keep_rule = KeepRule(min_agreement=litmus.keep_agreement, min_examples=litmus.keep_min_examples)
    return LitmusMeasurement(litmus_service, decision_models, keep_rule, default_model=model)
