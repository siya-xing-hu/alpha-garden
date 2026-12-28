"""Global cache for indicator computations.

The per-snapshot `features` dict already avoids recomputing the same
indicator within one strategy evaluation. `AlphaCache` extends that to
survive across evaluations (e.g. when many strategies are backtested over
the same universe and dates).

Cache key: (symbol, date, feature_key).
"""

from __future__ import annotations

from typing import Any


class AlphaCache:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str, str], Any] = {}

    def get(self, symbol: str, as_of: date, feature_key: str) -> Any:
        return self._data.get((symbol, as_of.isoformat(), feature_key))

    def set(self, symbol: str, as_of: date, feature_key: str, value: Any) -> None:
        self._data[(symbol, as_of.isoformat(), feature_key)] = value

    def clear(self) -> None:
        self._data.clear()

    def __contains__(self, key: tuple[str, str, str]) -> bool:
        return key in self._data
