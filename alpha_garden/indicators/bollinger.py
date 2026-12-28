"""Bollinger Bands indicator: normalized position within the band."""

from __future__ import annotations

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("bollinger")
class BollingerBands(IndicatorBase):
    @property
    def name(self) -> str:
        return "bollinger"

    def __init__(self, window: int = 20, std: float = 2.0) -> None:
        super().__init__(params={"window": window, "std": std})

    def compute(self, snapshot: StockSnapshot) -> float:
        hist = snapshot.history
        if hist is None or len(hist) < self.params["window"]:
            return 0.0
        close = hist["close"]
        ma = close.rolling(self.params["window"]).mean()
        band = close.rolling(self.params["window"]).std()
        upper = ma + self.params["std"] * band
        lower = ma - self.params["std"] * band
        if pd.isna(upper.iloc[-1]) or pd.isna(lower.iloc[-1]) or upper.iloc[-1] == lower.iloc[-1]:
            return 0.0
        # %B: 0 at lower, 1 at upper
        return float((close.iloc[-1] - lower.iloc[-1]) / (upper.iloc[-1] - lower.iloc[-1]))
