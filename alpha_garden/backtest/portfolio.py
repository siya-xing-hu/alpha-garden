"""Portfolio construction: turns a list of selected symbols into weights.

Default is equal-weight. Future strategies can supply a different
weighter (risk parity, signal-weighted, etc.) without touching the engine.
"""

from __future__ import annotations

from typing import Iterable


def equal_weight(symbols: Iterable[str]) -> dict[str, float]:
    syms = list(symbols)
    if not syms:
        return {}
    w = 1.0 / len(syms)
    return {s: w for s in syms}
