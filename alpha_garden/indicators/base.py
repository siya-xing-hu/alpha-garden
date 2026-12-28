"""Indicator plugin base class and registry.

To add a new indicator:
1. Create a module under `alpha_garden/indicators/`.
2. Subclass `IndicatorBase`, set `name` and `params` (a dict of param→default).
3. Implement `compute(snapshot) -> float | bool`.
4. Decorate the class with `@register("your_name")`.

The package `__init__` imports every submodule so registration is automatic
on `import alpha_garden.indicators`.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any

from alpha_garden.core.registry import PluginRegistry
from alpha_garden.core.snapshot import StockSnapshot


@dataclass
class IndicatorBase(abc.ABC):
    params: dict[str, Any] = field(default_factory=dict)

    @property
    @abc.abstractmethod
    def name(self) -> str:
        ...

    @abc.abstractmethod
    def compute(self, snapshot: StockSnapshot) -> Any:
        """Return a scalar (float or bool) for this snapshot."""

    def feature_key(self) -> str:
        """Cache key — must be stable for given name+params."""
        parts = [self.name] + [f"{k}={self.params.get(k)}" for k in sorted(self.params)]
        return "|".join(parts)


indicator_registry: PluginRegistry["IndicatorBase"] = PluginRegistry()


def register(name: str):
    return indicator_registry.register(name)
