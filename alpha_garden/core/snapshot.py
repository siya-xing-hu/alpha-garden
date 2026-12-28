"""Core snapshot and context types.

A `StockSnapshot` is the immutable per-symbol-per-day view that indicators
read from. The `features` dict is a cache: indicators may store their computed
outputs there so the same indicator isn't recomputed when multiple branches
of a strategy condition tree reference it.

`MarketContext` is the per-trading-day container the backtest engine iterates
over. It exposes a per-symbol history window for indicators that need more
than the current bar (e.g. moving averages).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Iterable

import pandas as pd


@dataclass
class StockSnapshot:
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    market_cap: float | None = None
    history: pd.DataFrame | None = None
    features: dict[str, Any] = field(default_factory=dict)

    def feature(self, key: str) -> Any:
        return self.features.get(key)

    def set_feature(self, key: str, value: Any) -> None:
        self.features[key] = value


@dataclass
class MarketContext:
    """All snapshots for a single trading day across the universe."""

    trade_date: date
    snapshots: dict[str, StockSnapshot] = field(default_factory=dict)

    def get(self, symbol: str) -> StockSnapshot | None:
        return self.snapshots.get(symbol)

    def symbols(self) -> Iterable[str]:
        return self.snapshots.keys()

    def add(self, snapshot: StockSnapshot) -> None:
        self.snapshots[snapshot.symbol] = snapshot
