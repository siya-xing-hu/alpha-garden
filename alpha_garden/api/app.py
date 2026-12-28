"""FastAPI app factory with full endpoints.

Endpoints:
- GET  /health
- GET  /indicators                 list registered indicators
- POST /indicators/{name}/compute  compute one indicator on mock snapshot
- GET  /strategies                 list strategies in registry
- POST /strategies                 create / register a strategy
- GET  /strategies/{id}            get strategy by id
- POST /backtest                   run backtest
- POST /evolution/run              run evolution experiment
"""

from __future__ import annotations

from datetime import date
from typing import Any

try:
    from fastapi import Body, FastAPI, HTTPException
    from pydantic import BaseModel, Field
except ImportError as _exc:  # pragma: no cover - api extra handles this
    FastAPI = None  # type: ignore
    BaseModel = None  # type: ignore
    Body = None  # type: ignore
    Field = None  # type: ignore
    HTTPException = None  # type: ignore

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.evolution import (
    EvolutionEngine,
    FitnessSelector,
    ParamBounds,
    RandomParamMutator,
    StrategyRegistry,
)
from alpha_garden.indicators import indicator_registry
from alpha_garden.strategy import load_strategy
from examples.demo_ma_crossover import make_mock_frames


class StrategyIn(BaseModel):  # type: ignore[misc]
    name: str
    version: str
    description: str = ""
    condition: dict[str, Any]


class BacktestIn(BaseModel):  # type: ignore[misc]
    strategy: dict[str, Any]
    start: date
    end: date
    lookback: int = 30
    horizons: list[int] = Field(default_factory=lambda: [1, 3, 5, 10])  # type: ignore[misc]


class EvolutionIn(BaseModel):  # type: ignore[misc]
    strategy: dict[str, Any]
    n_generations: int = 3
    population_size: int = 5
    n_offspring: int = 10
    start: date
    end: date
    min_trades: int = 3


def create_app():  # type: ignore[no-untyped-def]
    if FastAPI is None:
        raise RuntimeError(
            "FastAPI is not installed. Install with: pip install -e '.[api]'"
        )

    app = FastAPI(title="alpha-garden")

    # in-memory state (replace with DB in production)
    registry = StrategyRegistry()
    loader = InMemoryLoader(make_mock_frames())
    backtest_engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/indicators")
    def list_indicators() -> list[str]:
        return indicator_registry.names()

    @app.get("/indicators/{name}/schema")
    def indicator_schema(name: str) -> dict:
        cls = indicator_registry.get(name)
        instance = cls()
        return {"name": name, "params": instance.params}

    @app.post("/strategies")
    def create_strategy(payload: StrategyIn = Body(...)) -> dict:  # type: ignore[valid-type]
        try:
            strategy = load_strategy(payload.model_dump())
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        registry.add(strategy)
        return strategy.to_dict()

    @app.get("/strategies")
    def list_strategies() -> list[dict]:
        return [s.to_dict() for s in registry.list()]

    @app.get("/strategies/{strategy_id}")
    def get_strategy(strategy_id: str) -> dict:
        s = registry.get(strategy_id)
        if s is None:
            raise HTTPException(status_code=404, detail="strategy not found")
        return s.to_dict()

    @app.post("/backtest")
    def run_backtest(payload: BacktestIn = Body(...)) -> dict:  # type: ignore[valid-type]
        try:
            strategy = load_strategy(payload.strategy)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        engine = BacktestEngine(
            loader,
            lookback=payload.lookback,
            horizons=tuple(payload.horizons),
        )
        result = engine.run(strategy, payload.start, payload.end)
        return {
            "metrics": result.metrics,
            "trades": result.trades.to_dict(orient="records"),
            "summary": result.summary(),
        }

    @app.post("/evolution/run")
    def run_evolution(payload: EvolutionIn = Body(...)) -> dict:  # type: ignore[valid-type]
        try:
            base = load_strategy(payload.strategy)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        mutator = RandomParamMutator(
            n_offspring=payload.n_offspring,
            bounds={
                ("volume_ratio", "window"): ParamBounds(min=3, max=15, step=1),
                ("volume_ratio", "value"): ParamBounds(min=0.5, max=3.0),
                ("ma_crossover", "fast"): ParamBounds(min=2, max=15, step=1),
                ("ma_crossover", "slow"): ParamBounds(min=5, max=30, step=1),
            },
        )
        selector = FitnessSelector(min_trades=payload.min_trades)
        evo = EvolutionEngine(
            backtest_engine=backtest_engine,
            mutator=mutator,
            selector=selector,
            registry=registry,
            n_generations=payload.n_generations,
            population_size=payload.population_size,
            start_date=payload.start,
            end_date=payload.end,
        )
        result = evo.run(base)
        champions = []
        for gen, champion, score in result.champions():
            if champion is None:
                continue
            bt = result.generations[gen - 1].results[champion.strategy_id]
            champions.append(
                {
                    "generation": gen,
                    "strategy": champion.to_dict(),
                    "fitness": score,
                    "metrics": bt.metrics,
                }
            )
        return {
            "champions": champions,
            "final_champion": result.generations[-1].champion.to_dict()
            if result.generations[-1].champion
            else None,
        }

    return app
