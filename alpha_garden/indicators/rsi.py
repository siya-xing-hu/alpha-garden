"""Relative Strength Index (RSI) indicator."""

from __future__ import annotations

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("rsi")
class RSI(IndicatorBase):
    @property
    def name(self) -> str:
        return "rsi"

    def __init__(self, window: int = 14) -> None:
        super().__init__(params={"window": window})

    def compute(self, snapshot: StockSnapshot) -> float:
        hist = snapshot.history
        if hist is None or len(hist) < self.params["window"] + 1:
            return 50.0
        close = hist["close"]
        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = (-delta).clip(lower=0)
        avg_gain = gain.rolling(self.params["window"]).mean()
        avg_loss = loss.rolling(self.params["window"]).mean()
        rs = avg_gain.iloc[-1] / avg_loss.iloc[-1] if avg_loss.iloc[-1] != 0 else float("inf")
        return 100.0 - (100.0 / (1.0 + rs))
