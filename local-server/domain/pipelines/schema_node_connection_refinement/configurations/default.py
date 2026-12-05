"""
Default configuration for Schema Node Connection Refinement pipeline.

Uses Claude Haiku 5.5 through Anthropic for proposing connection
deltas to improve schema relationships.
"""


def get_default_config() -> dict:
    """
    Return the default connection refinement configuration.

    Uses Claude Haiku 5.5 for proposing connection deltas
    (add/remove/modify relationships). Temperature 0.0 for consistency.

    Returns:
        Configuration dict with LLM settings and proposal parameters
    """
    return {
        "description": "Default schema node connection refinement with Claude Haiku 5.5",
        "llm_provider": "anthropic",
        "model": "claude-haiku-5-5",
        "temperature": 0.0,
        "max_tokens": 2000,
    }
