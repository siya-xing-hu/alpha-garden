"""End-to-end backtest smoke test using the demo's mock data."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.strategy import load_strategy


def _frames() -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(0)
    n = 80
    idx = pd.date_range(date(2024, 1, 2), periods=n)
    frames: dict[str, pd.DataFrame] = {}
    for i in range(3):
        r = rng.normal(0.001, 0.015, n)
        close = 100 * np.exp(np.cumsum(r))
        vol = 1_000_000 * (1 + 0.3 * rng.normal(0, 1, n))
        vol = np.maximum(vol, 1)
        frames[f"S{i}"] = pd.DataFrame(
            {
                "open": close,
                "high": close * 1.005,
                "low": close * 0.995,
                "close": close,
                "volume": vol,
                "market_cap": close * 10_000_000,
            },
            index=idx,
        )
    return frames


def test_backtest_returns_result_with_metrics() -> None:
    loader = InMemoryLoader(_frames())
    strategy = load_strategy(
        {
            "name": "ma_cross_vol",
            "version": "1.0.0",
            "condition": {
                "op": "AND",
                "args": [
                    {
                        "indicator": "ma_crossover",
                        "params": {"fast": 5, "slow": 10},
                        "cmp": "eq",
                        "value": True,
                    },
                    {
                        "indicator": "volume_ratio",
                        "params": {"window": 5},
                        "cmp": "gt",
                        "value": 1.0,
                    },
                ],
            },
        }
    )
    engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
    result = engine.run(strategy, date(2024, 1, 2), date(2024, 3, 31))
    assert set(result.metrics) >= {"n_trades", "mean_return_5d", "win_rate_5d"}
    assert result.metrics["n_trades"] >= 0
    assert isinstance(result.trades, pd.DataFrame)
