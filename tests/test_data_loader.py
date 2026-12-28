"""Tests for CSV / Parquet data loaders."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from alpha_garden.data import CSVDataLoader, ParquetDataLoader


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.date_range(date(2024, 1, 1), periods=10, freq="D"),
            "open": [100.0] * 10,
            "high": [101.0] * 10,
            "low": [99.0] * 10,
            "close": list(range(100, 110)),
            "volume": [1_000_000] * 10,
        }
    )


def test_csv_loader_one_file_per_symbol(tmp_path: Path) -> None:
    df = _sample_df()
    df.to_csv(tmp_path / "S1.csv", index=False)
    loader = CSVDataLoader(tmp_path)
    assert "S1" in loader.universe()
    bar = loader.bar("S1", date(2024, 1, 5))
    assert bar is not None
    assert bar["close"] == 104.0


def test_csv_loader_combined_file(tmp_path: Path) -> None:
    s1 = _sample_df()
    s1["symbol"] = "S1"
    s2 = _sample_df()
    s2["symbol"] = "S2"
    pd.concat([s1, s2]).to_csv(tmp_path / "all.csv", index=False)
    loader = CSVDataLoader(tmp_path / "all.csv")
    assert set(loader.universe()) == {"S1", "S2"}


def test_parquet_loader_one_file_per_symbol(tmp_path: Path) -> None:
    pytest.importorskip("pyarrow")
    df = _sample_df()
    df.to_parquet(tmp_path / "S1.parquet", index=False)
    loader = ParquetDataLoader(tmp_path)
    assert "S1" in loader.universe()
    assert loader.bar("S1", date(2024, 1, 10)) is not None
