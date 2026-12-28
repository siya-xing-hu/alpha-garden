"""Condition tree evaluator.

Walks a `ConditionNode` tree against a `StockSnapshot`, calling the
indicator registry for leaves and combining booleans for combinator nodes.
Indicator outputs are cached on the snapshot's `features` dict so the same
indicator (same name+params) is computed at most once per snapshot.
"""

from __future__ import annotations

import operator
from typing import Any

from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.indicators.base import IndicatorBase, indicator_registry
from alpha_garden.strategy.dsl import ConditionNode

_COMPARATORS = {
    "eq": operator.eq,
    "ne": operator.ne,
    "gt": operator.gt,
    "ge": operator.ge,
    "lt": operator.lt,
    "le": operator.le,
}


def _get_indicator_value(
    node: ConditionNode,
    snapshot: StockSnapshot,
    cache: "AlphaCache | None" = None,
) -> Any:
    cls = indicator_registry.get(node.indicator)
    instance: IndicatorBase = cls(**(node.params or {}))
    key = instance.feature_key()
    if key not in snapshot.features:
        cached = cache.get(snapshot.symbol, snapshot.date, key) if cache else None
        if cached is not None:
            snapshot.set_feature(key, cached)
        else:
            value = instance.compute(snapshot)
            snapshot.set_feature(key, value)
            if cache is not None:
                cache.set(snapshot.symbol, snapshot.date, key, value)
    return snapshot.feature(key)


def evaluate(
    node: ConditionNode,
    snapshot: StockSnapshot,
    registry: "indicator_registry | None" = None,  # accepted for API symmetry
    cache: "AlphaCache | None" = None,
) -> bool:
    if node.op is not None:
        if node.op == "AND":
            return all(evaluate(a, snapshot) for a in node.args or [])
        if node.op == "OR":
            return any(evaluate(a, snapshot) for a in node.args or [])
        if node.op == "NOT":
            return not evaluate((node.args or [])[0], snapshot)
        raise ValueError(f"Unknown combinator {node.op!r}")

    # leaf
    value = _get_indicator_value(node, snapshot, cache)
    cmp_fn = _COMPARATORS[node.cmp]
    return bool(cmp_fn(value, node.value))
