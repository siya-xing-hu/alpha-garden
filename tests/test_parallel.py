"""Tests for parallel backtest runner."""

from __future__ import annotations

from datetime import date

from alpha_garden.backtest import ParallelBacktestRunner
from alpha_garden.data import InMemoryLoader
from alpha_garden.strategy import load_strategy
from examples.demo_ma_crossover import make_mock_frames


def _strategy(value: float) -> dict:
    return {
        "name": f"parallel_{value}",
        "version": "1.0.0",
        "condition": {
            "op": "AND",
            "args": [
                {
                    "indicator": "volume_ratio",
                    "params": {"window": 5},
                    "cmp": "gt",
                    "value": value,
                }
            ],
        },
    }


def test_parallel_runner_runs_multiple_strategies() -> None:
    frames = make_mock_frames(n_symbols=3, n_days=80, seed=0)
    loader = InMemoryLoader(frames)
    strategies = [load_strategy(_strategy(v)) for v in [0.5, 1.0, 1.5]]
    runner = ParallelBacktestRunner(loader, lookback=30, horizons=(1, 3, 5, 10), n_workers=2)
    results = runner.run(strategies, date(2024, 1, 2), date(2024, 3, 31))
    assert len(results) == 3
    for s in strategies:
        assert s.strategy_id in results
