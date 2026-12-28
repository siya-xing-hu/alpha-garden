"""Tests for data adapters."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from alpha_garden.data.adapters.base import DataAdapter
from alpha_garden.data.adapters.akshare import AKShareAdapter
from alpha_garden.data.adapters.yfinance import YFinanceAdapter
from alpha_garden.data.downloader import download_to_csv


class FakeAdapter(DataAdapter):
    @property
    def name(self) -> str:
        return "fake"

    def fetch_daily(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        dates = pd.date_range(start=start, end=end, freq="D")
        return pd.DataFrame(
            {
                "date": dates,
                "open": [100.0] * len(dates),
                "high": [101.0] * len(dates),
                "low": [99.0] * len(dates),
                "close": [100.0] * len(dates),
                "volume": [1_000_000] * len(dates),
            }
        )


def test_fake_adapter_fetch_universe(tmp_path) -> None:
    adapter = FakeAdapter()
    frames = adapter.fetch_universe(["S1", "S2"], date(2024, 1, 1), date(2024, 1, 10))
    assert set(frames.keys()) == {"S1", "S2"}


def test_download_to_csv(tmp_path) -> None:
    adapter = FakeAdapter()
    saved = download_to_csv(
        adapter, ["S1", "S2"], date(2024, 1, 1), date(2024, 1, 10), tmp_path
    )
    assert len(saved) == 2
    assert (tmp_path / "S1.csv").exists()


NETWORK = False  # set to True only when running with reliable internet


@pytest.mark.skipif(not NETWORK, reason="network access disabled by default")
def test_akshare_adapter_smoke() -> None:
    pytest.importorskip("akshare")
    adapter = AKShareAdapter()
    df = adapter.fetch_daily("000001", date(2024, 1, 1), date(2024, 1, 31))
    assert not df.empty
    assert set(df.columns) >= {"date", "open", "high", "low", "close", "volume"}


@pytest.mark.skipif(not NETWORK, reason="network access disabled by default")
def test_yfinance_adapter_smoke() -> None:
    pytest.importorskip("yfinance")
    adapter = YFinanceAdapter()
    df = adapter.fetch_daily("AAPL", date(2024, 1, 1), date(2024, 1, 31))
    assert not df.empty
    assert set(df.columns) >= {"date", "open", "high", "low", "close", "volume"}
