"""Strategy execution engine.

The engine owns an `IndicatorRegistry` and a condition evaluator. Given a
`Strategy` and a `StockSnapshot`, it returns whether the strategy matches.
Indicator outputs are cached on the snapshot's `features` dict so the same
indicator isn't recomputed across branches of the condition tree.

An optional `AlphaCache` can be supplied to share computations across
snapshots (e.g. across many strategy evaluations on the same trading day).

The engine has no knowledge of any specific indicator or strategy — those
are plugins and pure data respectively.
"""

from __future__ import annotations

from alpha_garden.core.cache import AlphaCache
from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators import indicator_registry
from alpha_garden.strategy.evaluator import evaluate
from alpha_garden.strategy.schema import Strategy


class StrategyEngine:
    def __init__(
        self,
        registry: "indicator_registry" = indicator_registry,
        cache: AlphaCache | None = None,
    ) -> None:
        self.registry = registry
        self.cache = cache

    def match(self, strategy: Strategy, snapshot: StockSnapshot) -> bool:
        return evaluate(strategy.condition, snapshot, self.registry, self.cache)
