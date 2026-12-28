"""AKShare adapter for Chinese A-share OHLCV data.

Install: pip install akshare
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from alpha_garden.data.adapters.base import DataAdapter


class AKShareAdapter(DataAdapter):
    @property
    def name(self) -> str:
        return "akshare"

    def __init__(self) -> None:
        try:
            import akshare as ak
        except ImportError as exc:
            raise RuntimeError(
                "akshare is not installed. Install with: pip install akshare"
            ) from exc
        self._ak = ak

    def fetch_daily(
        self,
        symbol: str,
        start: date,
        end: date,
    ) -> pd.DataFrame:
        # akshare expects symbol like "000001" (not "000001.SZ")
        sym = symbol.split(".")[0]
        df = self._ak.stock_zh_a_hist(
            symbol=sym,
            period="daily",
            start_date=start.strftime("%Y%m%d"),
            end_date=end.strftime("%Y%m%d"),
            adjust="qfq",  # forward-adjusted
        )
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.rename(
            columns={
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
            }
        )
        df = df[["date", "open", "high", "low", "close", "volume"]]
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)
        return df
