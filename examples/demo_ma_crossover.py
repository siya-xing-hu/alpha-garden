"""Minimal demo: mock OHLCV → MA crossover + volume filter → 5-day backtest.

Run with: python examples/demo_ma_crossover.py
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.strategy import load_strategy


def make_mock_frames(
    n_symbols: int = 5, n_days: int = 80, seed: int = 42
) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    frames: dict[str, pd.DataFrame] = {}
    start = date(2024, 1, 2)
    dates = [start + timedelta(days=i) for i in range(n_days)]
    idx = pd.DatetimeIndex(pd.to_datetime(dates))

    for i in range(n_symbols):
        # geometric brownian with a slight upward drift so crossovers happen
        rets = rng.normal(loc=0.0008, scale=0.012, size=n_days)
        close = 100 * np.exp(np.cumsum(rets))
        open_ = close * (1 + rng.normal(0, 0.002, size=n_days))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.004, size=n_days)))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.004, size=n_days)))
        base_vol = 1_000_000 * (1 + i * 0.2)
        volume = base_vol * (1 + rng.normal(0, 0.3, size=n_days))
        volume = np.maximum(volume, 1)
        market_cap = close * 10_000_000

        df = pd.DataFrame(
            {
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
                "market_cap": market_cap,
            },
            index=idx,
        )
        frames[f"S{i+1}"] = df
    return frames


STRATEGY_DICT = {
    "name": "ma_cross_vol_filter",
    "version": "1.0.0",
    "description": "MA(5) crosses above MA(10) with volume > 1.5x 5-day average",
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


def main() -> None:
    frames = make_mock_frames()
    loader = InMemoryLoader(frames)
    strategy = load_strategy(STRATEGY_DICT)

    start = date(2024, 1, 2)
    end = date(2024, 3, 31)

    engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
    result = engine.run(strategy, start, end)

    print("\n=== Matched trades ===")
    if result.trades.empty:
        print("(no trades matched)")
    else:
        print(result.trades.to_string(index=False))

    print("\n=== Aggregate metrics ===")
    for k, v in result.metrics.items():
        print(f"  {k}: {v}")

    print("\nSummary:", result.summary())


if __name__ == "__main__":
    main()
