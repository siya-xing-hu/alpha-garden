"""Generic plugin registry.

Used by the indicators package (and any future plugin family). A subclass
or instance declares a name → class mapping; plugins self-register at
import time via the `register` decorator.
"""

from __future__ import annotations

from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


class PluginRegistry(Generic[T]):
    def __init__(self) -> None:
        self._items: dict[str, type[T]] = {}

    def register(self, name: str) -> Callable[[type[T]], type[T]]:
        def decorator(cls: type[T]) -> type[T]:
            if name in self._items:
                # allow re-import to be idempotent in test/dev loops
                pass
            self._items[name] = cls
            return cls

        return decorator

    def get(self, name: str) -> type[T]:
        if name not in self._items:
            raise KeyError(
                f"No plugin registered as {name!r}. "
                f"Available: {sorted(self._items)}"
            )
        return self._items[name]

    def create(self, name: str, **params: Any) -> T:
        return self.get(name)(**params)

    def names(self) -> list[str]:
        return sorted(self._items)

    def __contains__(self, name: object) -> bool:
        return name in self._items
