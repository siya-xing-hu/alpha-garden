"""Base interface for data adapters.

An adapter turns an external data source (AKShare, yfinance, etc.) into a
standard OHLCV DataFrame that can be fed into `CSVDataLoader` /
`ParquetDataLoader` or `InMemoryLoader`.
"""

from __future__ import annotations

import abc
from datetime import date

import pandas as pd


class DataAdapter(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Adapter name."""

    @abc.abstractmethod
    def fetch_daily(
        self,
        symbol: str,
        start: date,
        end: date,
    ) -> pd.DataFrame:
        """Return a DataFrame with columns: date, open, high, low, close, volume."""

    def fetch_universe(
        self,
        symbols: list[str],
        start: date,
        end: date,
    ) -> dict[str, pd.DataFrame]:
        """Fetch multiple symbols and return {symbol: df}."""
        frames: dict[str, pd.DataFrame] = {}
        for sym in symbols:
            df = self.fetch_daily(sym, start, end)
            if df is not None and not df.empty:
                frames[sym] = df
        return frames
