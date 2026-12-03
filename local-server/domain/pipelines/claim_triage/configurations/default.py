"""
Default configuration for the claim triage pipeline.

The decision model is the configured default instance (decision_model None).
The categories are the run's configuration: a client with its own triage
vocabulary passes it as `categories` (category -> when it applies). The
default set below names kinds of problem any taxonomy can have, and nothing
specific to one client.
"""

DEFAULT_CATEGORIES = {
    "definition": (
        "A definition is unclear or wrong, or contradicts the entity's attributes or"
        " relationships"
    ),
    "attribute": (
        "An attribute's name, type, required-ness or allowed values are wrong or inconsistent"
        " with its siblings"
    ),
    "missing_attribute": "Instances cannot be described because an attribute is absent",
    "overlap": (
        "Two classes or relationship types cover the same things and need a boundary or"
        " precedence rule"
    ),
    "relationship": (
        "A relationship type points the wrong way, repeats another, or its meaning does not fit"
    ),
    "missing_relationship": "A relationship that real data needs does not exist",
    "other": "None of the above",
}


def get_default_config() -> dict:
    """Return the default triage configuration."""
    return {
        "description": "Triage questions per claim, answered by the default decision model",
        "decision_model": None,
        "context_policy": "summary",
        "categories": dict(DEFAULT_CATEGORIES),
    }
