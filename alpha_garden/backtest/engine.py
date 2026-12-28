"""Backtest engine.

Iterates trading days, builds snapshots, runs the strategy engine, and
records per-trade forward returns. Decoupled from any specific strategy:
the strategy is passed in, the engine never imports a strategy module.

Result: a `BacktestResult` containing a trades DataFrame (one row per
symbol per matched day) and aggregate metrics dict.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Callable

import pandas as pd

from alpha_garden.backtest.metrics import aggregate_metrics, forward_returns
from alpha_garden.core.engine import StrategyEngine
from alpha_garden.data.loader import DataLoader
from alpha_garden.data.snapshot import SnapshotBuilder
from alpha_garden.strategy.schema import Strategy

CostFn = Callable[[float], float]


def default_costs(
    commission: float = 0.0003,
    slippage: float = 0.001,
    tax: float = 0.001,
) -> CostFn:
    """Return a cost function that subtracts round-trip costs from a raw return.

    Defaults approximate A-share trading costs:
    - commission: 0.03% one-way
    - slippage: 0.10% one-way
    - stamp tax: 0.10% on sell only (modeled as 0.05% round-trip)
    """
    total = 2 * commission + 2 * slippage + tax

    def apply(ret: float) -> float:
        return ret - total

    return apply


@dataclass
class BacktestResult:
    trades: pd.DataFrame
    metrics: dict[str, float] = field(default_factory=dict)

    def summary(self) -> str:
        m = self.metrics
        return (
            f"trades={m.get('n_trades', 0)} "
            f"mean_5d={m.get('mean_return_5d', 0):.4f} "
            f"win_5d={m.get('win_rate_5d', 0):.2%} "
            f"max_dd={m.get('max_drawdown', 0):.4f}"
        )


class BacktestEngine:
    def __init__(
        self,
        loader: DataLoader,
        lookback: int = 60,
        horizons: tuple[int, ...] = (1, 3, 5, 10),
        engine: StrategyEngine | None = None,
        cost_fn: CostFn | None = None,
    ) -> None:
        self.loader = loader
        self.snapshot_builder = SnapshotBuilder(loader, lookback=lookback)
        self.horizons = horizons
        self.engine = engine or StrategyEngine()
        self.cost_fn = cost_fn

    def run(
        self,
        strategy: Strategy,
        start: date,
        end: date,
    ) -> BacktestResult:
        rows: list[dict[str, Any]] = []
        for trade_date in self.loader.trade_dates(start, end):
            ctx = self.snapshot_builder.build(trade_date)
            for symbol, snap in ctx.snapshots.items():
                try:
                    matched = self.engine.match(strategy, snap)
                except Exception:
                    matched = False
                if not matched:
                    continue
                rets = forward_returns(
                    self.loader, symbol, trade_date, horizons=self.horizons
                )
                row: dict[str, Any] = {
                    "date": trade_date,
                    "symbol": symbol,
                    "entry_close": snap.close,
                }
                for h in self.horizons:
                    raw = rets.get(h)
                    if raw is not None and self.cost_fn is not None:
                        raw = self.cost_fn(raw)
                    row[f"return_{h}d"] = raw
                rows.append(row)

        trades = pd.DataFrame(rows)
        metrics = aggregate_metrics(trades)
        return BacktestResult(trades=trades, metrics=metrics)
