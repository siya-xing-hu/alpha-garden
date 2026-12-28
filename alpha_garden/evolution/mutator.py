"""Strategy mutator interface + concrete implementation.

A mutator takes a `Strategy` and returns one or more mutated descendants.
Mutations are typically small perturbations to indicator params (e.g.
fast=5 → fast=6) or condition swaps. Each descendant should carry
`parent_id` pointing back at the source strategy.
"""

from __future__ import annotations

import abc
import copy
import random
from dataclasses import dataclass, field
from typing import Any

from alpha_garden.strategy.dsl import ConditionNode
from alpha_garden.strategy.schema import Strategy


class StrategyMutator(abc.ABC):
    @abc.abstractmethod
    def mutate(self, strategy: Strategy, **kwargs: Any) -> list[Strategy]:
        """Return a list of mutated descendants of `strategy`."""


@dataclass
class ParamBounds:
    """Declarative bounds for one parameter."""

    min: float | None = None
    max: float | None = None
    step: float | None = None


class RandomParamMutator(StrategyMutator):
    """Randomly perturb numeric indicator parameters.

    For each offspring, pick one leaf condition, then pick one numeric param
    and perturb it. `bounds` lets you declare (min, max, step) per
    `(indicator, param)` pair; otherwise a relative +/- `perturbation_ratio`
    is applied around the current value.
    """

    def __init__(
        self,
        n_offspring: int = 8,
        mutation_rate: float = 1.0,
        perturbation_ratio: float = 0.25,
        bounds: dict[tuple[str, str], ParamBounds] | None = None,
        seed: int | None = None,
    ) -> None:
        self.n_offspring = n_offspring
        self.mutation_rate = mutation_rate
        self.perturbation_ratio = perturbation_ratio
        self.bounds = bounds or {}
        self.rng = random.Random(seed)

    def mutate(self, strategy: Strategy, **kwargs: Any) -> list[Strategy]:
        offspring: list[Strategy] = []
        for i in range(self.n_offspring):
            if self.rng.random() > self.mutation_rate:
                continue
            new_condition = copy.deepcopy(strategy.condition)
            leaves = _collect_leaves(new_condition)
            if not leaves:
                continue
            leaf = self.rng.choice(leaves)
            if not leaf.params:
                continue
            param_name = self.rng.choice(list(leaf.params.keys()))
            value = leaf.params[param_name]
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            new_value = self._perturb(leaf.indicator, param_name, value)
            leaf.params[param_name] = new_value
            new_strategy = Strategy(
                name=f"{strategy.name}-mut{i + 1}",
                version=strategy.version,
                condition=new_condition,
                description=strategy.description,
                parent_id=strategy.strategy_id,
                meta={**strategy.meta, "mutated_param": param_name},
            )
            offspring.append(new_strategy)
        return offspring

    def _perturb(
        self, indicator: str | None, param_name: str, value: float
    ) -> float | int:
        key = (indicator or "", param_name)
        bound = self.bounds.get(key, ParamBounds())
        is_int = isinstance(value, int)
        if bound.min is not None and bound.max is not None:
            low, high = bound.min, bound.max
        else:
            delta = abs(value) * self.perturbation_ratio
            delta = max(delta, 0.001)
            low, high = value - delta, value + delta
        if bound.min is not None:
            low = max(low, bound.min)
        if bound.max is not None:
            high = min(high, bound.max)
        new_value = self.rng.uniform(low, high)
        if bound.step is not None:
            new_value = round(new_value / bound.step) * bound.step
        if is_int:
            new_value = int(round(new_value))
        return new_value


def _collect_leaves(node: ConditionNode) -> list[ConditionNode]:
    if node.op is not None:
        leaves: list[ConditionNode] = []
        for child in node.args or []:
            leaves.extend(_collect_leaves(child))
        return leaves
    return [node]


