"""MA crossover indicator: did fast MA cross above slow MA on this bar?"""

from __future__ import annotations

from typing import Any

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("ma_crossover")
class MACrossover(IndicatorBase):
    @property
    def name(self) -> str:
        return "ma_crossover"

    def __init__(self, fast: int = 5, slow: int = 10) -> None:
        super().__init__(params={"fast": fast, "slow": slow})

    def compute(self, snapshot: StockSnapshot) -> bool:
        hist = snapshot.history
        if hist is None or len(hist) < self.params["slow"] + 1:
            return False
        close = hist["close"]
        fast = close.rolling(self.params["fast"]).mean()
        slow = close.rolling(self.params["slow"]).mean()
        if len(fast) < 2 or pd.isna(fast.iloc[-1]) or pd.isna(fast.iloc[-2]):
            return False
        if pd.isna(slow.iloc[-1]) or pd.isna(slow.iloc[-2]):
            return False
        prev_diff = fast.iloc[-2] - slow.iloc[-2]
        curr_diff = fast.iloc[-1] - slow.iloc[-1]
        return prev_diff <= 0 and curr_diff > 0
