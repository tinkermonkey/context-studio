"""Registration of the advocate review pipeline."""

from domain.pipelines.advocate_review.configurations.default import get_default_config
from domain.pipelines.advocate_review.orchestrator import AdvocateReviewOrchestrator
from domain.pipelines.entities import PipelineType
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)


def register_advocate_review(
    impl_registry: PipelineImplementationRegistry | None = None,
    config_registry: PipelineConfigurationRegistry | None = None,
) -> None:
    """
    Register the default implementation and its configuration, both "default"
    (what a run gets when it names no implementation or configuration).
    """
    if impl_registry is not None:
        impl_registry.register_impl(
            PipelineType.ADVOCATE_REVIEW, "default", AdvocateReviewOrchestrator, default=True
        )
    if config_registry is not None:
        config_registry.register(
            PipelineType.ADVOCATE_REVIEW, "default", "default", get_default_config(), default=True
        )
