"""Registration of the litmus drafting pipeline."""

from domain.pipelines.entities import PipelineType
from domain.pipelines.litmus_drafting.configurations.default import get_default_config
from domain.pipelines.litmus_drafting.orchestrator import LitmusDraftingOrchestrator
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)


def register_litmus_drafting(
    impl_registry: PipelineImplementationRegistry | None = None,
    config_registry: PipelineConfigurationRegistry | None = None,
) -> None:
    """Register the default implementation and its configuration, both "default"."""
    if impl_registry is not None:
        impl_registry.register_impl(
            PipelineType.LITMUS_DRAFTING,
            "default",
            LitmusDraftingOrchestrator,
            default=True,
        )
    if config_registry is not None:
        config_registry.register(
            PipelineType.LITMUS_DRAFTING,
            "default",
            "default",
            get_default_config(),
            default=True,
        )
