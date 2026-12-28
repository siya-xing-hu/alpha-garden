"""Strategy analyzer interface.

Explains why a strategy matched (or didn't) on a set of snapshots —
useful for debugging DSL conditions and for letting an LLM produce
human-readable explanations of strategy behavior.
"""

from __future__ import annotations

import abc
from typing import Any

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.strategy.schema import Strategy


class StrategyAnalyzer(abc.ABC):
    @abc.abstractmethod
    def explain(
        self,
        strategy: Strategy,
        matched_snapshots: list[StockSnapshot],
        **kwargs: Any,
    ) -> str:
        """Return a human-readable explanation of strategy behavior."""
