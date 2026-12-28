"""Test that an indicator computes a value via the registry."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators import indicator_registry


def _snapshot_with_history(close: list[float], volume: list[float]) -> StockSnapshot:
    idx = pd.date_range(end=date(2024, 1, 31), periods=len(close), freq="D")
    hist = pd.DataFrame(
        {"open": close, "high": close, "low": close, "close": close, "volume": volume},
        index=idx,
    )
    return StockSnapshot(
        symbol="X",
        date=idx[-1].date(),
        open=close[-1],
        high=close[-1],
        low=close[-1],
        close=close[-1],
        volume=volume[-1],
        history=hist,
    )


def test_volume_ratio_registered_and_computes() -> None:
    assert "volume_ratio" in indicator_registry
    cls = indicator_registry.get("volume_ratio")
    ind = cls(window=5)
    # last volume is 2x the average of the prior 5
    vol = [100, 100, 100, 100, 100, 200]
    snap = _snapshot_with_history(close=[10] * 6, volume=vol)
    assert ind.compute(snap) == 2.0


def test_ma_crossover_detected() -> None:
    cls = indicator_registry.get("ma_crossover")
    ind = cls(fast=2, slow=4)
    # crossover happens on the last bar: fast MA crosses above slow MA
    closes = [5, 4, 3, 3, 4, 5]
    snap = _snapshot_with_history(close=closes, volume=[100] * len(closes))
    assert bool(ind.compute(snap)) is True
