"""Tests for the evolution module."""

from __future__ import annotations

from datetime import date

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.evolution import (
    EvolutionEngine,
    FitnessSelector,
    ParamBounds,
    RandomParamMutator,
    StrategyRegistry,
)
from alpha_garden.strategy import load_strategy
from examples.demo_ma_crossover import make_mock_frames


def _base_strategy() -> dict:
    return {
        "name": "evo_base",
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


def test_random_param_mutator_produces_descendants() -> None:
    base = load_strategy(_base_strategy())
    mutator = RandomParamMutator(n_offspring=5, seed=1)
    children = mutator.mutate(base)
    assert len(children) > 0
    for child in children:
        assert child.parent_id == base.strategy_id
        assert child.name.startswith(base.name)


def test_fitness_selector_filters_by_min_trades() -> None:
    base = load_strategy(_base_strategy())
    selector = FitnessSelector(min_trades=2)
    candidates = [
        (base, {"n_trades": 1, "mean_return_5d": 0.1}),
        (base, {"n_trades": 5, "mean_return_5d": 0.05}),
        (base, {"n_trades": 5, "mean_return_5d": 0.08}),
    ]
    selected = selector.select(candidates, top_k=2)
    assert len(selected) == 2


def test_evolution_engine_runs_multiple_generations() -> None:
    frames = make_mock_frames(n_symbols=3, n_days=80, seed=0)
    loader = InMemoryLoader(frames)
    base = load_strategy(_base_strategy())

    bt = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
    mutator = RandomParamMutator(
        n_offspring=6,
        seed=7,
        bounds={
            ("volume_ratio", "window"): ParamBounds(min=3, max=10, step=1),
            ("volume_ratio", "value"): ParamBounds(min=0.5, max=2.0),
        },
    )
    selector = FitnessSelector(min_trades=1)
    registry = StrategyRegistry()

    evo = EvolutionEngine(
        backtest_engine=bt,
        mutator=mutator,
        selector=selector,
        registry=registry,
        n_generations=2,
        population_size=3,
        start_date=date(2024, 1, 2),
        end_date=date(2024, 3, 31),
    )

    result = evo.run(base)
    assert len(result.generations) == 2
    assert len(registry.list()) >= 1 + 2 * 3
    for gen in result.generations:
        assert gen.champion is not None or len(gen.population) == 0
