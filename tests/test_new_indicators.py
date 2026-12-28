"""Tests for RSI / MACD / Bollinger / ATR indicators."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators import indicator_registry


def _snapshot(close: list[float]) -> StockSnapshot:
    n = len(close)
    idx = pd.date_range(end=date(2024, 1, 31), periods=n, freq="D")
    hist = pd.DataFrame(
        {
            "open": close,
            "high": [c * 1.01 for c in close],
            "low": [c * 0.99 for c in close],
            "close": close,
            "volume": [1_000_000] * n,
        },
        index=idx,
    )
    return StockSnapshot(
        symbol="X",
        date=idx[-1].date(),
        open=close[-1],
        high=close[-1] * 1.01,
        low=close[-1] * 0.99,
        close=close[-1],
        volume=1_000_000,
        history=hist,
    )


def test_rsi_registered_and_computes() -> None:
    assert "rsi" in indicator_registry
    rsi_cls = indicator_registry.get("rsi")
    ind = rsi_cls(window=5)
    # strong uptrend -> RSI should be high
    snap = _snapshot(close=[10, 11, 12, 13, 14, 15])
    val = ind.compute(snap)
    assert 0 <= val <= 100
    assert val > 70


def test_macd_registered_and_computes() -> None:
    assert "macd" in indicator_registry
    macd_cls = indicator_registry.get("macd")
    ind = macd_cls(fast=3, slow=6, signal=2)
    snap = _snapshot(close=[10, 11, 12, 13, 14, 15, 16, 17])
    val = ind.compute(snap)
    assert isinstance(val, float)


def test_bollinger_registered_and_computes() -> None:
    assert "bollinger" in indicator_registry
    bb_cls = indicator_registry.get("bollinger")
    ind = bb_cls(window=5, std=2.0)
    snap = _snapshot(close=[10, 11, 12, 13, 14, 15])
    val = ind.compute(snap)
    assert isinstance(val, float)


def test_atr_registered_and_computes() -> None:
    assert "atr" in indicator_registry
    atr_cls = indicator_registry.get("atr")
    ind = atr_cls(window=5)
    snap = _snapshot(close=[10, 11, 12, 13, 14, 15])
    val = ind.compute(snap)
    assert val >= 0
