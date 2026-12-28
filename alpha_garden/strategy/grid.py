"""Parameter grid search over strategy DSLs.

Given a base strategy and a grid specification, generate all parameter
combinations, optionally run backtests, and return ranked results.
"""

from __future__ import annotations

import copy
import itertools
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from alpha_garden.strategy.dsl import ConditionNode
from alpha_garden.strategy.schema import Strategy

if TYPE_CHECKING:
    from alpha_garden.backtest.engine import BacktestEngine, BacktestResult


GridSpec = dict[tuple[str | None, str], list[Any]]


@dataclass
class GridResult:
    strategy: Strategy
    backtest: "BacktestResult | None" = None
    params: dict[str, Any] | None = None


def _collect_leaves(node: ConditionNode) -> list[ConditionNode]:
    if node.op is not None:
        leaves: list[ConditionNode] = []
        for child in node.args or []:
            leaves.extend(_collect_leaves(child))
        return leaves
    return [node]


def _set_param(node: ConditionNode, indicator: str | None, param: str, value: Any) -> bool:
    """Set a parameter or comparison value on the first matching leaf."""
    if node.op is not None:
        modified = False
        for child in node.args or []:
            modified = _set_param(child, indicator, param, value) or modified
        return modified
    if node.indicator != indicator:
        return False
    if param.startswith(":"):
        # special keys: :value sets the comparison value
        if param == ":value":
            node.value = value
            return True
        return False
    if node.params is not None and param in node.params:
        node.params[param] = value
        return True
    return False


def _current_params(node: ConditionNode, spec: GridSpec) -> dict[str, Any]:
    leaves = _collect_leaves(node)
    out: dict[str, Any] = {}
    for (indicator, param), _ in spec.items():
        for leaf in leaves:
            if leaf.indicator != indicator:
                continue
            if param == ":value":
                out[f"{indicator}.value"] = leaf.value
                break
            if leaf.params and param in leaf.params:
                out[f"{indicator}.{param}"] = leaf.params[param]
                break
    return out


class ParameterGrid:
    """Generate strategy variants from a parameter grid."""

    def __init__(self, base_strategy: Strategy, grid: GridSpec) -> None:
        self.base = base_strategy
        self.grid = grid

    def strategies(self) -> list[Strategy]:
        keys = list(self.grid.keys())
        values = [self.grid[k] for k in keys]
        variants: list[Strategy] = []
        for combo in itertools.product(*values):
            condition = copy.deepcopy(self.base.condition)
            name_parts: list[str] = []
            for (indicator, param), value in zip(keys, combo):
                _set_param(condition, indicator, param, value)
                name_parts.append(f"{param}={value}")
            strategy = Strategy(
                name=f"{self.base.name}-grid-{'_'.join(name_parts)}",
                version=self.base.version,
                condition=condition,
                description=self.base.description,
                parent_id=self.base.strategy_id,
            )
            variants.append(strategy)
        return variants

    def search(
        self,
        backtest_engine: BacktestEngine,
        start: date,
        end: date,
        metric: str = "mean_return_5d",
    ) -> list[GridResult]:
        results: list[GridResult] = []
        for strategy in self.strategies():
            bt = backtest_engine.run(strategy, start, end)
            results.append(
                GridResult(
                    strategy=strategy,
                    backtest=bt,
                    params=_current_params(strategy.condition, self.grid),
                )
            )
        results.sort(
            key=lambda r: (r.backtest.metrics.get(metric, -float("inf"))),
            reverse=True,
        )
        return results
