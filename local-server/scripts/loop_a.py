"""
Loop A of the extraction refinement loops (karpathy_loop_design.md §4.1).

Coordinate ascent over a variant's configuration knobs under a regression
gate, with random restarts, and the telemetry directory its evaluations are
written to. `scripts/quality_tournament.py` (Loop B) tunes each registered
variant with it before scoring the tuned configuration on the full corpus.
"""

import random
from pathlib import Path

_METRICS_DIR = (
    Path(__file__).parent.parent / "tests" / "integration" / "fixtures" / "pipelines" / "_metrics"
)


def _make_embed_fn(embedding):
    """Cache label -> embedding vector lookups for the soft-metric's tier-3 comparisons."""
    cache: dict[str, list[float]] = {}

    def embed(label: str) -> list[float]:
        if label not in cache:
            cache[label] = embedding.embed(label)
        return cache[label]

    return embed


async def coordinate_ascent(
    evaluate,
    base_config,
    space,
    primary,
    emitter,
    pipeline_tag,
    passes,
    floor_key: str | None = None,
    restarts: int = 1,
    rng: random.Random | None = None,
    model: str = "",
):
    """
    Per-knob optimization under a regression gate, with random restarts.

    For each knob, tries each value (holding the current best for other
    knobs), keeping a value only if it strictly improves the `primary` metric
    *and* does not push `floor_key` below the incumbent baseline. `floor_key`
    defaults to `primary` itself, reproducing the original single-metric
    regression gate; the tournament passes floor_key="strict_f1" against
    primary="soft_f1" per karpathy_loop_design.md §4.1 — maximize soft-F1(dev),
    never trade away strict-F1(dev)). `model` labels the telemetry rows.

    `restarts` controls how many independent ascent passes are run: restart 0
    always starts at `base_config` with the knobs in declared order (the
    original, deterministic greedy behavior). Restarts 1..N-1 shuffle the knob
    order and jitter the starting point (a random value per knob) before
    ascending — a plain single-start greedy pass demonstrably plateaus at
    baseline (documentation/karpathy_loop_design.md §4.1). Every restart can
    only ever *raise* the global best; a restart that wanders somewhere worse
    is simply discarded; it cannot regress the winner from an earlier restart
    or push the floor metric below the incumbent baseline.

    Escalating to successive halving (allocating fewer evals to weaker
    starting points early) is future work, only worth the added complexity if
    the search space grows past ~10^3 combinations — it does not today.
    """
    floor_key = floor_key or primary
    rng = rng or random.Random(0)

    baseline_metrics = await evaluate(dict(base_config))
    baseline_primary = baseline_metrics[primary]
    baseline_floor = baseline_metrics[floor_key]
    best_config = dict(base_config)
    best_metrics = dict(baseline_metrics)
    best_primary = baseline_primary
    evals = 0
    emitter.emit(
        pipeline_type=pipeline_tag,
        fixture_id="aggregate",
        model=model,
        config_ref="baseline",
        config_version=evals,
        metrics=baseline_metrics,
        mode="offline",
        source="closed_loop",
    )
    print(
        f"baseline {primary} = {baseline_primary:.3f}  "
        f"({floor_key} floor = {baseline_floor:.3f})  ({_fmt(baseline_metrics)})"
    )

    for restart in range(max(1, restarts)):
        if restart == 0:
            # Deterministic greedy pass from the incumbent, knobs in declared order.
            current_config = dict(base_config)
            current_primary = baseline_primary
            knob_order = list(space.keys())
        else:
            knob_order = list(space.keys())
            rng.shuffle(knob_order)
            jittered = {knob: rng.choice(values) for knob, values in space.items()}
            jittered_metrics = await evaluate(jittered)
            evals += 1
            emitter.emit(
                pipeline_type=pipeline_tag,
                fixture_id="aggregate",
                model=model,
                config_ref=f"restart_{restart}_start",
                config_version=evals,
                metrics=jittered_metrics,
                mode="offline",
                source="closed_loop",
            )
            # A jittered start only becomes this restart's ascent origin if it
            # doesn't already violate the floor gate; otherwise fall back to
            # the incumbent so the restart still explores a shuffled knob
            # order without starting from a disqualified point. The global-
            # best ratchet is gated identically — a floor-violating jittered
            # start must never become (or contaminate) best_metrics/best_config,
            # even if its primary metric looks better in isolation.
            print(
                f"restart {restart}: jittered start {_fmt(jittered_metrics)} "
                f"(order={knob_order})"
            )
            if jittered_metrics[floor_key] + 1e-9 >= baseline_floor:
                current_config = jittered
                current_primary = jittered_metrics[primary]
                if jittered_metrics[primary] > best_primary + 1e-9:
                    best_primary = jittered_metrics[primary]
                    best_metrics = jittered_metrics
                    best_config = dict(current_config)
            else:
                current_config = dict(base_config)
                current_primary = baseline_primary

        for _pass in range(passes):
            for knob in knob_order:
                for value in space[knob]:
                    if current_config.get(knob) == value:
                        continue
                    trial = {**current_config, knob: value}
                    metrics = await evaluate(trial)
                    evals += 1
                    emitter.emit(
                        pipeline_type=pipeline_tag,
                        fixture_id="aggregate",
                        model=model,
                        config_ref="candidate",
                        config_version=evals,
                        metrics=metrics,
                        mode="offline",
                        source="closed_loop",
                    )
                    meets_floor = metrics[floor_key] + 1e-9 >= baseline_floor
                    improved_locally = metrics[primary] > current_primary + 1e-9
                    accept = meets_floor and improved_locally
                    marker = "✓ accept" if accept else "  reject"
                    print(
                        f"  [restart {restart}] {marker}  {knob}={value!s:<14} "
                        f"{primary}={metrics[primary]:.3f} (local best {current_primary:.3f}, "
                        f"global best {best_primary:.3f})"
                    )
                    if accept:
                        current_config = trial
                        current_primary = metrics[primary]
                        if metrics[primary] > best_primary + 1e-9:
                            best_primary = metrics[primary]
                            best_metrics = metrics
                            best_config = dict(current_config)

    # Regression gate: the loop must not have moved below baseline on either
    # the metric it optimized or the metric it was told never to trade away.
    assert best_primary >= baseline_primary - 1e-9, "regression gate violated (primary)"
    assert best_metrics[floor_key] >= baseline_floor - 1e-9, "regression gate violated (floor)"
    emitter.emit(
        pipeline_type=pipeline_tag,
        fixture_id="aggregate",
        model=model,
        config_ref="tuned",
        config_version=evals + 1,
        metrics=best_metrics,
        mode="offline",
        source="closed_loop",
    )
    return (
        best_config,
        baseline_metrics,
        best_metrics,
        baseline_primary,
        best_primary,
        evals,
    )


def _fmt(metrics: dict[str, float]) -> str:
    return ", ".join(f"{k}={v:.3f}" for k, v in metrics.items())
