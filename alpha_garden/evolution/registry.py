"""Strategy registry — versioned in-memory store.

Tracks every strategy by id and parent so lineages can be reconstructed.
A strategy that came from mutation should have its `parent_id` set to the
parent's `strategy_id` before being added.
"""

from __future__ import annotations

import uuid
from typing import Iterable

from alpha_garden.strategy.schema import Strategy


class StrategyRegistry:
    def __init__(self) -> None:
        self._by_id: dict[str, Strategy] = {}

    def add(self, strategy: Strategy) -> Strategy:
        if strategy.strategy_id is None:
            strategy.strategy_id = f"{strategy.name}-{uuid.uuid4().hex[:8]}"
        self._by_id[strategy.strategy_id] = strategy
        return strategy

    def get(self, strategy_id: str) -> Strategy | None:
        return self._by_id.get(strategy_id)

    def list(self) -> list[Strategy]:
        return list(self._by_id.values())

    def lineage(self, strategy_id: str) -> list[Strategy]:
        chain: list[Strategy] = []
        s = self.get(strategy_id)
        while s is not None:
            chain.append(s)
            if s.parent_id is None:
                break
            s = self.get(s.parent_id)
        return chain

    def filter(self, predicate) -> Iterable[Strategy]:
        return [s for s in self._by_id.values() if predicate(s)]
