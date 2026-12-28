"""进化 demo：从 MA crossover + volume filter 出发，自动搜索更优参数。

Run with: python examples/demo_evolution.py
"""

from __future__ import annotations

from datetime import date

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.evolution import (
    EvolutionEngine,
    FitnessSelector,
    ParamBounds,
    RandomParamMutator,
)
from alpha_garden.strategy import load_strategy

# reuse mock data generator from the crossover demo
from examples.demo_ma_crossover import make_mock_frames


BASE_STRATEGY = {
    "name": "ma_cross_vol_filter",
    "version": "1.0.0",
    "description": "MA(5) crosses above MA(10) with volume ratio filter",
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

    backtest_engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))

    mutator = RandomParamMutator(
        n_offspring=12,
        mutation_rate=1.0,
        perturbation_ratio=0.3,
        bounds={
            ("volume_ratio", "window"): ParamBounds(min=3, max=15, step=1),
            ("volume_ratio", "value"): ParamBounds(min=0.5, max=3.0),
            ("ma_crossover", "fast"): ParamBounds(min=2, max=15, step=1),
            ("ma_crossover", "slow"): ParamBounds(min=5, max=30, step=1),
        },
        seed=42,
    )

    selector = FitnessSelector(min_trades=3)

    evo = EvolutionEngine(
        backtest_engine=backtest_engine,
        mutator=mutator,
        selector=selector,
        n_generations=4,
        population_size=5,
        start_date=date(2024, 1, 2),
        end_date=date(2024, 3, 31),
    )

    result = evo.run(base)

    print("\n=== 每代冠军 ===")
    for gen, champion, score in result.champions():
        if champion is None:
            print(f"Gen {gen}: no champion")
            continue
        bt = result.generations[gen - 1].results[champion.strategy_id]
        print(
            f"Gen {gen}: {champion.name}  "
            f"fitness={score:.4f}  "
            f"trades={bt.metrics['n_trades']}  "
            f"mean_5d={bt.metrics['mean_return_5d']:.4f}  "
            f"win_5d={bt.metrics['win_rate_5d']:.2%}"
        )

    final_champion = result.generations[-1].champion
    if final_champion:
        print("\n=== 最终冠军策略 ===")
        print(final_champion.to_dict())


if __name__ == "__main__":
    main()
