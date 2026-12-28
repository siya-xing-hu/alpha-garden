"""Evolution engine.

Orchestrates a multi-generation loop:

    population --mutate--> offspring --backtest--> metrics --select--> population

Results are tracked in a `StrategyRegistry` so the full lineage of any
candidate can be reconstructed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from alpha_garden.backtest.engine import BacktestEngine, BacktestResult
from alpha_garden.evolution.mutator import StrategyMutator
from alpha_garden.evolution.registry import StrategyRegistry
from alpha_garden.evolution.selector import StrategySelector
from alpha_garden.strategy.schema import Strategy


@dataclass
class GenerationResult:
    generation: int
    population: list[Strategy]
    results: dict[str, BacktestResult]
    champion: Strategy | None = None
    champion_score: float = 0.0


@dataclass
class EvolutionResult:
    base_strategy: Strategy
    generations: list[GenerationResult] = field(default_factory=list)
    registry: StrategyRegistry = field(default_factory=StrategyRegistry)

    def champions(self) -> list[tuple[int, Strategy | None, float]]:
        return [(g.generation, g.champion, g.champion_score) for g in self.generations]


class EvolutionEngine:
    """Run strategy evolution experiments."""

    def __init__(
        self,
        backtest_engine: BacktestEngine,
        mutator: StrategyMutator,
        selector: StrategySelector,
        registry: StrategyRegistry | None = None,
        n_generations: int = 5,
        population_size: int = 6,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> None:
        self.backtest_engine = backtest_engine
        self.mutator = mutator
        self.selector = selector
        self.registry = registry or StrategyRegistry()
        self.n_generations = n_generations
        self.population_size = population_size
        self.start_date = start_date
        self.end_date = end_date

    def run(self, base_strategy: Strategy) -> EvolutionResult:
        self.registry.add(base_strategy)
        population = [base_strategy]
        result = EvolutionResult(base_strategy=base_strategy, registry=self.registry)

        for gen in range(1, self.n_generations + 1):
            # 1. mutate current population into offspring
            offspring: list[Strategy] = []
            for strategy in population:
                for child in self.mutator.mutate(strategy):
                    self.registry.add(child)
                    offspring.append(child)

            # 2. evaluate all candidates (parents + offspring)
            candidates: list[tuple[Strategy, dict[str, float]]] = []
            generation_results: dict[str, BacktestResult] = {}
            for candidate in population + offspring:
                bt = self.backtest_engine.run(
                    candidate,
                    self.start_date or self.backtest_engine.loader.trade_dates(
                        date(2000, 1, 1), date(2099, 12, 31)
                    )[0],
                    self.end_date or self.backtest_engine.loader.trade_dates(
                        date(2000, 1, 1), date(2099, 12, 31)
                    )[-1],
                )
                generation_results[candidate.strategy_id or candidate.name] = bt
                candidates.append((candidate, bt.metrics))

            # 3. select next generation
            selected = self.selector.select(candidates, top_k=self.population_size)
            population = selected if selected else population

            # 4. record champion
            champion: Strategy | None = None
            champion_score = float("-inf")
            for strategy, metrics in candidates:
                if strategy not in population:
                    continue
                score = self.selector.score(metrics)
                if score > champion_score:
                    champion_score = score
                    champion = strategy

            result.generations.append(
                GenerationResult(
                    generation=gen,
                    population=list(population),
                    results=generation_results,
                    champion=champion,
                    champion_score=champion_score if champion else 0.0,
                )
            )

        return result
