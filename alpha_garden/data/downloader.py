"""Download OHLCV data from an adapter and save to CSV/Parquet."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from alpha_garden.data.adapters.base import DataAdapter


def download_to_csv(
    adapter: DataAdapter,
    symbols: list[str],
    start: date,
    end: date,
    out_dir: str | Path,
) -> dict[str, Path]:
    """Fetch each symbol and save to `{out_dir}/{symbol}.csv`."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}
    for symbol in symbols:
        df = adapter.fetch_daily(symbol, start, end)
        if df.empty:
            continue
        path = out / f"{symbol.replace('.', '_')}.csv"
        df.to_csv(path, index=False)
        saved[symbol] = path
    return saved


def download_to_parquet(
    adapter: DataAdapter,
    symbols: list[str],
    start: date,
    end: date,
    out_path: str | Path,
) -> Path:
    """Fetch all symbols and save to a single parquet file with a `symbol` column."""
    import pandas as pd

    frames = adapter.fetch_universe(symbols, start, end)
    if not frames:
        raise RuntimeError("No data fetched")
    big = pd.concat(
        [df.assign(symbol=sym) for sym, df in frames.items()],
        ignore_index=True,
    )
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    big.to_parquet(path, index=False)
    return path
