"""Tests for DuckDB persistence store."""

from __future__ import annotations

from datetime import date

from alpha_garden.data import DuckDBStore
from alpha_garden.strategy import load_strategy


def test_store_saves_and_lists_strategy() -> None:
    strategy = load_strategy(
        {"name": "store_test", "version": "1.0.0", "condition": {"op": "AND", "args": []}}
    )
    with DuckDBStore(path=":memory:") as store:
        store.save_strategy(strategy)
        stored = store.list_strategies()
        assert len(stored) == 1
        assert stored[0].name == "store_test"
        assert store.get_strategy(strategy.strategy_id) is not None


def test_store_saves_backtest() -> None:
    strategy = load_strategy(
        {"name": "bt_test", "version": "1.0.0", "condition": {"op": "AND", "args": []}}
    )
    with DuckDBStore(path=":memory:") as store:
        store.save_strategy(strategy)
        bid = store.save_backtest(
            strategy.strategy_id,
            date(2024, 1, 1),
            date(2024, 3, 31),
            {"mean_return_5d": 0.01},
            [{"date": "2024-01-15", "symbol": "S1"}],
        )
        assert bid is not None
        bts = store.list_backtests(strategy_id=strategy.strategy_id)
        assert len(bts) == 1
        assert bts[0].metrics["mean_return_5d"] == 0.01
