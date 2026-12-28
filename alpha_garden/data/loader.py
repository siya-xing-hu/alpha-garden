"""Data loaders.

`DataLoader` is the abstract interface. `InMemoryLoader` is the default
in-memory implementation. `CSVDataLoader` and `ParquetDataLoader` load
OHLCV data from disk.

Expected file formats:
- One file per symbol: `data/csv/AAPL.csv` with columns
  date, open, high, low, close, volume (and optional market_cap).
- One combined file: `data/all.csv` with columns
  date, symbol, open, high, low, close, volume (and optional market_cap).
"""

from __future__ import annotations

import abc
from datetime import date
from pathlib import Path
from typing import Iterable

import pandas as pd


class DataLoader(abc.ABC):
    @abc.abstractmethod
    def history(self, symbol: str, up_to: date, lookback: int) -> pd.DataFrame:
        """Return up to `lookback` rows ending on (and including) `up_to`."""

    @abc.abstractmethod
    def trade_dates(self, start: date, end: date) -> list[date]:
        """Return sorted unique trading dates in [start, end]."""

    @abc.abstractmethod
    def universe(self) -> Iterable[str]:
        """All symbols this loader knows about."""

    @abc.abstractmethod
    def bar(self, symbol: str, as_of: date) -> pd.Series | None:
        """Single bar for a symbol on a date, or None if missing."""


class InMemoryLoader(DataLoader):
    def __init__(self, frames: dict[str, pd.DataFrame]) -> None:
        # normalize: index must be DatetimeIndex sorted ascending
        self._frames: dict[str, pd.DataFrame] = {}
        for sym, df in frames.items():
            df = df.copy()
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()
            self._frames[sym] = df

    def history(self, symbol: str, up_to: date, lookback: int) -> pd.DataFrame:
        df = self._frames.get(symbol)
        if df is None:
            return pd.DataFrame()
        ts = pd.Timestamp(up_to)
        window = df.loc[:ts]
        return window.iloc[-lookback:] if lookback > 0 else window

    def trade_dates(self, start: date, end: date) -> list[date]:
        s = pd.Timestamp(start)
        e = pd.Timestamp(end)
        all_idx: pd.DatetimeIndex | None = None
        for df in self._frames.values():
            idx = df.index[(df.index >= s) & (df.index <= e)]
            all_idx = idx if all_idx is None else all_idx.union(idx)
        if all_idx is None or len(all_idx) == 0:
            return []
        return [d.date() for d in all_idx.sort_values().unique()]

    def universe(self) -> list[str]:
        return list(self._frames.keys())

    def bar(self, symbol: str, as_of: date) -> pd.Series | None:
        df = self._frames.get(symbol)
        if df is None:
            return None
        ts = pd.Timestamp(as_of)
        if ts not in df.index:
            return None
        return df.loc[ts]


def _normalize_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize an OHLCV frame to DatetimeIndex sorted ascending."""
    df = df.copy()
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    return df


class CSVDataLoader(DataLoader):
    """Load OHLCV data from CSV files.

    Supports:
    - `directory` of `{symbol}.csv` files
    - single `path` with a `symbol` column
    """

    def __init__(self, path: str | Path, symbol_col: str = "symbol") -> None:
        self._frames: dict[str, pd.DataFrame] = {}
        p = Path(path)
        if p.is_dir():
            for csv_file in sorted(p.glob("*.csv")):
                sym = csv_file.stem
                df = pd.read_csv(csv_file)
                self._frames[sym] = _normalize_frame(df)
        else:
            big = _normalize_frame(pd.read_csv(p))
            if symbol_col not in big.columns:
                raise ValueError(f"Combined CSV must have a '{symbol_col}' column")
            for sym, grp in big.groupby(symbol_col):
                self._frames[str(sym)] = _normalize_frame(grp.drop(columns=[symbol_col]))

    def history(self, symbol: str, up_to: date, lookback: int) -> pd.DataFrame:
        df = self._frames.get(symbol)
        if df is None:
            return pd.DataFrame()
        ts = pd.Timestamp(up_to)
        window = df.loc[:ts]
        return window.iloc[-lookback:] if lookback > 0 else window

    def trade_dates(self, start: date, end: date) -> list[date]:
        s, e = pd.Timestamp(start), pd.Timestamp(end)
        all_idx: pd.DatetimeIndex | None = None
        for df in self._frames.values():
            idx = df.index[(df.index >= s) & (df.index <= e)]
            all_idx = idx if all_idx is None else all_idx.union(idx)
        if all_idx is None or len(all_idx) == 0:
            return []
        return [d.date() for d in all_idx.sort_values().unique()]

    def universe(self) -> list[str]:
        return list(self._frames.keys())

    def bar(self, symbol: str, as_of: date) -> pd.Series | None:
        df = self._frames.get(symbol)
        if df is None:
            return None
        ts = pd.Timestamp(as_of)
        if ts not in df.index:
            return None
        return df.loc[ts]


class ParquetDataLoader(DataLoader):
    """Load OHLCV data from Parquet files.

    Supports:
    - `directory` of `{symbol}.parquet` files
    - single `path` with a `symbol` column
    """

    def __init__(self, path: str | Path, symbol_col: str = "symbol") -> None:
        self._frames: dict[str, pd.DataFrame] = {}
        p = Path(path)
        if p.is_dir():
            for pq_file in sorted(p.glob("*.parquet")):
                sym = pq_file.stem
                df = pd.read_parquet(pq_file)
                self._frames[sym] = _normalize_frame(df)
        else:
            big = _normalize_frame(pd.read_parquet(p))
            if symbol_col not in big.columns:
                raise ValueError(f"Combined parquet must have a '{symbol_col}' column")
            for sym, grp in big.groupby(symbol_col):
                self._frames[str(sym)] = _normalize_frame(grp.drop(columns=[symbol_col]))

    def history(self, symbol: str, up_to: date, lookback: int) -> pd.DataFrame:
        df = self._frames.get(symbol)
        if df is None:
            return pd.DataFrame()
        ts = pd.Timestamp(up_to)
        window = df.loc[:ts]
        return window.iloc[-lookback:] if lookback > 0 else window

    def trade_dates(self, start: date, end: date) -> list[date]:
        s, e = pd.Timestamp(start), pd.Timestamp(end)
        all_idx: pd.DatetimeIndex | None = None
        for df in self._frames.values():
            idx = df.index[(df.index >= s) & (df.index <= e)]
            all_idx = idx if all_idx is None else all_idx.union(idx)
        if all_idx is None or len(all_idx) == 0:
            return []
        return [d.date() for d in all_idx.sort_values().unique()]

    def universe(self) -> list[str]:
        return list(self._frames.keys())

    def bar(self, symbol: str, as_of: date) -> pd.Series | None:
        df = self._frames.get(symbol)
        if df is None:
            return None
        ts = pd.Timestamp(as_of)
        if ts not in df.index:
            return None
        return df.loc[ts]
