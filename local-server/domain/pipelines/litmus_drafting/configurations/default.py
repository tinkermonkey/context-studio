"""
Default configuration for the litmus drafting pipeline.

The LLM drafts each question; the decision model that measures the drafts is
config.json's litmus.decision_model (else the default instance) unless the
configuration names one, and the keep rule is config.json's litmus section.
"""


def get_default_config() -> dict:
    """Return the default litmus drafting configuration."""
    return {
        "description": (
            "Litmus tests drafted with Claude Sonnet 5.5 for confusable class pairs,"
            " measured on gold with the litmus decision model"
        ),
        "llm_provider": "anthropic",
        "model": "claude-sonnet-5-5",
        "temperature": 0.0,
        # A draft is one short JSON object
        "max_tokens": 1000,
        # The decision-model instance that measures drafts; None: litmus.decision_model
        "decision_model": None,
        # Pairs drafted in one run (gold confusions first, then close siblings)
        "max_pairs": 10,
        # Siblings at least this similar (cosine of their embeddings) are confusable
        "min_similarity": 0.75,
        # Gold passages of each class shown to the LLM, and measured on (others)
        "shown_per_class": 2,
        "measured_per_class": 8,
        # Pairs drafted and measured at once
        "concurrency": 4,
    }
