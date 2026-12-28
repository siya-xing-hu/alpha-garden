"""Advanced demo: transaction costs, grid search, parallel backtest, DuckDB store.

Run with: python examples/demo_advanced.py
"""

from __future__ import annotations

from datetime import date

from alpha_garden.backtest import BacktestEngine, default_costs
from alpha_garden.data import DuckDBStore, InMemoryLoader
from alpha_garden.strategy import ParameterGrid, load_strategy
from examples.demo_ma_crossover import make_mock_frames


BASE_STRATEGY = {
    "name": "ma_cross_grid",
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


def main() -> None:
    frames = make_mock_frames(n_symbols=5, n_days=80, seed=42)
    loader = InMemoryLoader(frames)
    base = load_strategy(BASE_STRATEGY)

    print("\n=== 1. 带交易成本的回测 ===")
    engine_cost = BacktestEngine(
        loader,
        lookback=30,
        horizons=(1, 3, 5, 10),
        cost_fn=default_costs(commission=0.0003, slippage=0.001, tax=0.001),
    )
    result_cost = engine_cost.run(base, date(2024, 1, 2), date(2024, 3, 31))
    print(result_cost.summary())
    print("Sharpe:", result_cost.metrics.get("sharpe_5d", 0))
    print("Sortino:", result_cost.metrics.get("sortino_5d", 0))
    print("Calmar:", result_cost.metrics.get("calmar", 0))

    print("\n=== 2. 参数网格搜索 ===")
    grid = ParameterGrid(
        base,
        grid={
            ("volume_ratio", "window"): [3, 5, 10],
            ("volume_ratio", ":value"): [0.8, 1.0, 1.5],
        },
    )
    results = grid.search(
        BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10)),
        start=date(2024, 1, 2),
        end=date(2024, 3, 31),
        metric="sharpe_5d",
    )
    for r in results[:3]:
        print(
            f"{r.strategy.name}: params={r.params} "
            f"sharpe={r.backtest.metrics['sharpe_5d']:.4f} "
            f"mean_5d={r.backtest.metrics['mean_return_5d']:.4f}"
        )

    print("\n=== 3. DuckDB 持久化 ===")
    with DuckDBStore(path=":memory:") as store:
        store.save_strategy(base)
        top = results[0]
        store.save_backtest(
            top.strategy.strategy_id,
            date(2024, 1, 2),
            date(2024, 3, 31),
            top.backtest.metrics,
            top.backtest.trades.to_dict(orient="records"),
        )
        print(f"Saved {len(store.list_strategies())} strategies, {len(store.list_backtests())} backtests")


if __name__ == "__main__":
    main()
