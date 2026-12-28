"""Test AND/OR/NOT evaluation over the DSL."""

from __future__ import annotations

from datetime import date

import pandas as pd

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators import indicator_registry
from alpha_garden.strategy.evaluator import evaluate
from alpha_garden.strategy.loader import load_strategy


def _snap(volume_ratio_value: float) -> StockSnapshot:
    # build a history that makes volume_ratio return the desired value
    # volume_ratio = last_vol / mean(prior 5)
    # set prior 5 = 100, last = volume_ratio_value * 100
    last = volume_ratio_value * 100
    vol = [100, 100, 100, 100, 100, last]
    idx = pd.date_range(end=date(2024, 1, 31), periods=len(vol), freq="D")
    hist = pd.DataFrame(
        {
            "open": [10.0] * 6,
            "high": [10.0] * 6,
            "low": [10.0] * 6,
            "close": [10.0] * 6,
            "volume": vol,
        },
        index=idx,
    )
    return StockSnapshot(
        symbol="X",
        date=idx[-1].date(),
        open=10.0,
        high=10.0,
        low=10.0,
        close=10.0,
        volume=last,
        history=hist,
    )


def test_and_condition_evaluates() -> None:
    strat = load_strategy(
        {
            "name": "vol_and",
            "version": "1.0.0",
            "condition": {
                "op": "AND",
                "args": [
                    {
                        "indicator": "volume_ratio",
                        "params": {"window": 5},
                        "cmp": "gt",
                        "value": 1.5,
                    },
                    {
                        "indicator": "volume_ratio",
                        "params": {"window": 5},
                        "cmp": "lt",
                        "value": 3.0,
                    },
                ],
            },
        }
    )
    assert evaluate(strat.condition, _snap(2.0)) is True
    assert evaluate(strat.condition, _snap(4.0)) is False
    assert evaluate(strat.condition, _snap(1.0)) is False


def test_or_and_not() -> None:
    strat = load_strategy(
        {
            "name": "or_not",
            "version": "1.0.0",
            "condition": {
                "op": "OR",
                "args": [
                    {
                        "indicator": "volume_ratio",
                        "params": {"window": 5},
                        "cmp": "gt",
                        "value": 2.0,
                    },
                    {
                        "op": "NOT",
                        "args": [
                            {
                                "indicator": "volume_ratio",
                                "params": {"window": 5},
                                "cmp": "lt",
                                "value": 1.0,
                            }
                        ],
                    },
                ],
            },
        }
    )
    # 2.5 → first branch true
    assert evaluate(strat.condition, _snap(2.5)) is True
    # 1.2 → first false, NOT (1.2<1.0 = false) → true
    assert evaluate(strat.condition, _snap(1.2)) is True
