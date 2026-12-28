"""Strategy selector interface + concrete implementation.

Given a list of (strategy, metrics) candidates, pick the top-k by some
fitness measure. The default implementation ranks by mean N-day return
with a drawdown and minimum-trade penalty, but any function can be
substituted.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Any, Callable

from alpha_garden.strategy.schema import Strategy


class StrategySelector(abc.ABC):
    @abc.abstractmethod
    def select(
        self,
        candidates: list[tuple[Strategy, dict[str, float]]],
        top_k: int,
        **kwargs: Any,
    ) -> list[Strategy]:
        """Return the top-k strategies from `candidates`."""

    def score(self, metrics: dict[str, float]) -> float:
        """Return a scalar score for the given metrics; higher is better."""
        return 0.0


FitnessFn = Callable[[dict[str, float]], float]


def default_fitness(metrics: dict[str, float]) -> float:
    """Default fitness: mean 5d return penalized by drawdown and trade count.

    Reward: mean_return_5d + 0.3 * win_rate_5d
    Penalty: -0.5 * abs(max_drawdown) + small penalty if too few trades.
    """
    mean_ret = metrics.get("mean_return_5d", 0.0)
    win_rate = metrics.get("win_rate_5d", 0.0)
    max_dd = metrics.get("max_drawdown", 0.0)
    n_trades = metrics.get("n_trades", 0)
    if n_trades < 3:
        return -1.0
    return mean_ret + 0.3 * win_rate + 0.5 * max_dd - 0.05 * max(0, 10 - n_trades)


@dataclass
class FitnessSelector(StrategySelector):
    """Select the top-k strategies by a fitness function."""

    fitness_fn: FitnessFn = default_fitness
    min_trades: int = 3

    def score(self, metrics: dict[str, float]) -> float:
        if metrics.get("n_trades", 0) < self.min_trades:
            return -1.0
        return self.fitness_fn(metrics)

    def select(
        self,
        candidates: list[tuple[Strategy, dict[str, float]]],
        top_k: int,
        **kwargs: Any,
    ) -> list[Strategy]:
        scored: list[tuple[float, Strategy]] = []
        for strategy, metrics in candidates:
            s = self.score(metrics)
            if s <= -1.0:
                continue
            scored.append((s, strategy))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scored[:top_k]]
