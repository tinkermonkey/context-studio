"""
What a pipeline configuration's model costs.

A configuration has a price because its model does: the price is looked up by
the model id the configuration's runs execute with, so a user-created
configuration of a priced model is priced too. A model not listed has no
price, and what a run of it cost is not known (never guessed).

Prices are USD per million tokens. ``cache_read`` is the price of input tokens
read from the provider's prompt cache. Tokens written to the cache are counted
as input, so a run that writes the cache is priced a little under what it was
billed (a cache write costs 1.25 times the input price).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class ModelPrice:
    """USD per million tokens: input, cache reads and output."""

    input: float
    cache_read: float
    output: float


# Anthropic's published prices for the Claude 5.5 models
MODEL_PRICES: dict[str, ModelPrice] = {
    "claude-opus-5-5": ModelPrice(input=4.0, cache_read=0.20, output=20.0),
    "claude-sonnet-5-5": ModelPrice(input=2.0, cache_read=0.10, output=10.0),
    "claude-haiku-5-5": ModelPrice(input=0.10, cache_read=0.01, output=0.50),
}


def price_for(model: str | None) -> ModelPrice | None:
    """The price of a model, or None when it has none listed."""
    return MODEL_PRICES.get(model) if model else None


def run_cost_usd(usage: Mapping[str, Any], model: str | None) -> float | None:
    """
    What a run's model calls cost, from its token counts (``tokens_in``,
    ``tokens_cached`` and ``tokens_out``, as TokenTally.usage gives them).

    Returns:
        USD rounded to a millionth; None when the model has no price or the
        run recorded no token counts
    """
    price = price_for(model)
    if price is None or not any(key in usage for key in ("tokens_in", "tokens_out")):
        return None
    cost = (
        int(usage.get("tokens_in") or 0) * price.input
        + int(usage.get("tokens_cached") or 0) * price.cache_read
        + int(usage.get("tokens_out") or 0) * price.output
    ) / 1e6
    return round(cost, 6)
