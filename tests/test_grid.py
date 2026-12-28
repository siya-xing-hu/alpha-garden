"""Tests for parameter grid search."""

from __future__ import annotations

from datetime import date

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.strategy import ParameterGrid, load_strategy
from examples.demo_ma_crossover import make_mock_frames


def _base() -> dict:
    return {
        "name": "grid_base",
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


def test_grid_generates_combinations() -> None:
    base = load_strategy(_base())
    grid = ParameterGrid(
        base,
        grid={
            ("volume_ratio", "window"): [3, 5],
            ("volume_ratio", "value"): [0.8, 1.0],
        },
    )
    strategies = grid.strategies()
    assert len(strategies) == 4


def test_grid_search_ranks_by_metric() -> None:
    frames = make_mock_frames(n_symbols=3, n_days=80, seed=0)
    loader = InMemoryLoader(frames)
    base = load_strategy(_base())
    grid = ParameterGrid(
        base,
        grid={("volume_ratio", "value"): [0.5, 1.0, 2.0]},
    )
    bt = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
    results = grid.search(bt, date(2024, 1, 2), date(2024, 3, 31), metric="mean_return_5d")
    assert len(results) == 3
    # sorted descending
    assert results[0].backtest.metrics["mean_return_5d"] >= results[-1].backtest.metrics["mean_return_5d"]
