"""Turnover rate indicator: volume / shares outstanding (proxy: market_cap / close)."""

from __future__ import annotations

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("turnover_rate")
class TurnoverRate(IndicatorBase):
    @property
    def name(self) -> str:
        return "turnover_rate"

    def __init__(self) -> None:
        super().__init__(params={})

    def compute(self, snapshot: StockSnapshot) -> float:
        if snapshot.market_cap is None or snapshot.close in (0, None):
            return 0.0
        shares = snapshot.market_cap / snapshot.close
        if shares <= 0:
            return 0.0
        return float(snapshot.volume / shares)
