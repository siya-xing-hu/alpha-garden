"""yfinance adapter for US/global stock OHLCV data.

Install: pip install yfinance
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from alpha_garden.data.adapters.base import DataAdapter


class YFinanceAdapter(DataAdapter):
    @property
    def name(self) -> str:
        return "yfinance"

    def __init__(self) -> None:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise RuntimeError(
                "yfinance is not installed. Install with: pip install yfinance"
            ) from exc
        self._yf = yf

    def fetch_daily(
        self,
        symbol: str,
        start: date,
        end: date,
    ) -> pd.DataFrame:
        ticker = self._yf.Ticker(symbol)
        df = ticker.history(start=start, end=end, auto_adjust=True)
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.reset_index()
        df = df.rename(
            columns={
                "Date": "date",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            }
        )
        df = df[["date", "open", "high", "low", "close", "volume"]]
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        df = df.sort_values("date").reset_index(drop=True)
        return df
