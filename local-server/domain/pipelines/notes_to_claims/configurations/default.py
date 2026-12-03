"""
Default configuration for the notes-to-claims pipeline.

The categories are the run's configuration, shared in meaning with the claim
triage pipeline's: the default is triage's neutral set, and a client with its
own vocabulary passes it as `categories`.
"""

from domain.pipelines.claim_triage.configurations.default import DEFAULT_CATEGORIES


def get_default_config() -> dict:
    """Return the default notes-to-claims configuration."""
    return {
        "description": "Split notes into atomic claims with OpenRouter Gemini 3 Flash",
        "llm_provider": "openrouter",
        "model": "google/gemini-3-flash-preview",
        "temperature": 0.0,
        "max_tokens": 4000,
        # Notes split at once (DR's split-notes.ts default)
        "concurrency": 6,
        "categories": dict(DEFAULT_CATEGORIES),
    }
