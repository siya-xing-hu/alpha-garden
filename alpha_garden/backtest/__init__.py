"""Backtest package: engine + metrics + portfolio construction."""

from alpha_garden.backtest.engine import BacktestEngine, BacktestResult, default_costs
from alpha_garden.backtest.metrics import forward_returns, aggregate_metrics
from alpha_garden.backtest.portfolio import equal_weight
from alpha_garden.backtest.parallel import ParallelBacktestRunner

__all__ = [
    "BacktestEngine",
    "BacktestResult",
    "default_costs",
    "forward_returns",
    "aggregate_metrics",
    "equal_weight",
    "ParallelBacktestRunner",
]
