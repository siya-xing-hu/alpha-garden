"""Volume ratio indicator: today's volume / average volume over `window` days."""

from __future__ import annotations

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, register


@register("volume_ratio")
class VolumeRatio(IndicatorBase):
    @property
    def name(self) -> str:
        return "volume_ratio"

    def __init__(self, window: int = 5) -> None:
        super().__init__(params={"window": window})

    def compute(self, snapshot: StockSnapshot) -> float:
        hist = snapshot.history
        if hist is None or len(hist) < self.params["window"] + 1:
            return 0.0
        vol = hist["volume"]
        avg = vol.iloc[-self.params["window"] - 1 : -1].mean()
        if avg is None or avg == 0 or pd.isna(avg):
            return 0.0
        return float(vol.iloc[-1] / avg)
