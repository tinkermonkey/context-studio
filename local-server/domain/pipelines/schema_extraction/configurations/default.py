"""
Default configuration for Schema Extraction pipeline.

Uses Claude Haiku 5.5 through Anthropic (temperature 0.0).
"""


def get_default_config() -> dict:
    """
    Return the default schema extraction configuration.

    Returns:
        Configuration dict with LLM settings
    """
    return {
        "provider": "anthropic",
        "model": "claude-haiku-5-5",
        "temperature": 0.0,
        # The most output tokens one stage's call may produce (the largest a stage needs)
        "max_tokens": 4000,
        "confidence_threshold": 0.5,
        "description": "Default schema extraction pipeline with Claude Haiku 5.5",
    }
