"""
Default configuration for the advocate review pipeline.

An advocate that names a configuration (Advocate.configuration_ref) is run
with that configuration's model, temperature and output limit; one that names
none is run with the run's.
"""

from domain.pipelines.advocate_review.advice import MAX_OUTPUT_TOKENS


def get_default_config() -> dict:
    """Return the default advocate review configuration."""
    return {
        "description": "Advocates give opinions on a proposal with Claude Sonnet 5.5",
        "llm_provider": "anthropic",
        "model": "claude-sonnet-5-5",
        "temperature": 0.0,
        # One answer covers every operation asked about, each with a short rationale
        "max_tokens": MAX_OUTPUT_TOKENS,
        # Advocates asked at once
        "concurrency": 4,
        # The most operations one briefing covers; name seqs to ask about others
        "max_operations": 40,
        # How much design intent the briefing carries: "summary" (the taxonomy's
        # summary, each class's scheme note and definition), "full" (also the
        # taxonomy's vision) or "none"
        "context_policy": "summary",
        # Rounds of taxonomy lookups an advocate may make before it answers (when
        # the app wires a chat model and lookup tools); 0 asks it without tools
        "lookup_rounds": 4,
    }
