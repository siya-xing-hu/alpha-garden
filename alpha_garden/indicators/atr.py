"""Average True Range (ATR) indicator."""

from __future__ import annotations

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("atr")
class ATR(IndicatorBase):
    @property
    def name(self) -> str:
        return "atr"

    def __init__(self, window: int = 14) -> None:
        super().__init__(params={"window": window})

    def compute(self, snapshot: StockSnapshot) -> float:
        hist = snapshot.history
        if hist is None or len(hist) < self.params["window"] + 1:
            return 0.0
        high = hist["high"]
        low = hist["low"]
        close = hist["close"]
        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(self.params["window"]).mean()
        return float(atr.iloc[-1])
