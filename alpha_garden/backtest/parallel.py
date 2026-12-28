"""Parallel backtest runner.

Run many strategies or parameter combinations across multiple processes.
Useful for grid search, random search, and evolution batch evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from multiprocessing import Pool
from typing import Any, Callable

from alpha_garden.backtest.engine import BacktestEngine, BacktestResult
from alpha_garden.data.loader import DataLoader
from alpha_garden.strategy.schema import Strategy


def _run_one(args: tuple[dict, Strategy, date, date]) -> tuple[str, BacktestResult]:
    engine_config, strategy, start, end = args
    engine = BacktestEngine(
        engine_config["loader"],
        lookback=engine_config.get("lookback", 30),
        horizons=engine_config.get("horizons", (1, 3, 5, 10)),
    )
    return strategy.strategy_id or strategy.name, engine.run(strategy, start, end)


@dataclass
class ParallelBacktestRunner:
    """Run backtests for multiple strategies in parallel."""

    loader: DataLoader
    lookback: int = 30
    horizons: tuple[int, ...] = (1, 3, 5, 10)
    n_workers: int = 4

    def run(
        self,
        strategies: list[Strategy],
        start: date,
        end: date,
    ) -> dict[str, BacktestResult]:
        engine_config = {
            "loader": self.loader,
            "lookback": self.lookback,
            "horizons": self.horizons,
        }
        # ensure every strategy has a stable id before forking
        for i, s in enumerate(strategies):
            if s.strategy_id is None:
                s.strategy_id = f"{s.name}-{i}"
        args = [(engine_config, s, start, end) for s in strategies]
        with Pool(processes=min(self.n_workers, len(args))) as pool:
            results = pool.map(_run_one, args)
        return {sid: result for sid, result in results}


# re-export
__all__ = ["ParallelBacktestRunner"]
