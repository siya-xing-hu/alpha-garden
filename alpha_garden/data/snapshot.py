"""Snapshot builder: turns a `DataLoader` into per-day `MarketContext`s."""

from __future__ import annotations

from datetime import date

from alpha_garden.core.snapshot import MarketContext, StockSnapshot
from alpha_garden.data.loader import DataLoader


class SnapshotBuilder:
    def __init__(self, loader: DataLoader, lookback: int = 60) -> None:
        self.loader = loader
        self.lookback = lookback

    def build(self, as_of: date) -> MarketContext:
        ctx = MarketContext(trade_date=as_of)
        for symbol in self.loader.universe():
            bar = self.loader.bar(symbol, as_of)
            if bar is None:
                continue
            history = self.loader.history(symbol, as_of, self.lookback)
            snap = StockSnapshot(
                symbol=symbol,
                date=as_of,
                open=float(bar["open"]),
                high=float(bar["high"]),
                low=float(bar["low"]),
                close=float(bar["close"]),
                volume=float(bar["volume"]),
                market_cap=float(bar["market_cap"]) if "market_cap" in bar.index else None,
                history=history,
            )
            ctx.add(snap)
        return ctx
