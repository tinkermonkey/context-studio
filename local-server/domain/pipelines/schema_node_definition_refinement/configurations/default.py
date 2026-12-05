"""
Default configuration for Schema Node Definition Refinement pipeline.

Uses Claude Haiku 5.5 through Anthropic for generating refined
definitions based on schema neighborhood context.
"""


def get_default_config() -> dict:
    """
    Return the default definition refinement configuration.

    Uses Claude Haiku 5.5 for generating 2-3 candidate refined
    definitions with rationale. Temperature 0.0 for consistency.

    Returns:
        Configuration dict with LLM settings and generation parameters
    """
    return {
        "description": "Default schema node definition refinement with Claude Haiku 5.5",
        "llm_provider": "anthropic",
        "model": "claude-haiku-5-5",
        "temperature": 0.0,
        "max_tokens": 2000,
    }
