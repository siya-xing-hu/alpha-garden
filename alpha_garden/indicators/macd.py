"""MACD indicator: returns the histogram value on the current bar."""

from __future__ import annotations

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("macd")
class MACD(IndicatorBase):
    @property
    def name(self) -> str:
        return "macd"

    def __init__(self, fast: int = 12, slow: int = 26, signal: int = 9) -> None:
        super().__init__(params={"fast": fast, "slow": slow, "signal": signal})

    def compute(self, snapshot: StockSnapshot) -> float:
        hist = snapshot.history
        need = self.params["slow"] + self.params["signal"]
        if hist is None or len(hist) < need:
            return 0.0
        close = hist["close"]
        ema_fast = close.ewm(span=self.params["fast"], adjust=False).mean()
        ema_slow = close.ewm(span=self.params["slow"], adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=self.params["signal"], adjust=False).mean()
        histogram = macd_line - signal_line
        return float(histogram.iloc[-1])
