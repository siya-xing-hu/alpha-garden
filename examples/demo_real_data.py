"""Real data demo: download A-share data via AKShare and run a strategy backtest.

This demo requires `akshare`:
    pip install akshare

Run with: python examples/demo_real_data.py
"""

from __future__ import annotations

from datetime import date, timedelta

from alpha_garden.backtest import BacktestEngine
from alpha_garden.data import CSVDataLoader
from alpha_garden.data.adapters.akshare import AKShareAdapter
from alpha_garden.data.downloader import download_to_csv
from alpha_garden.strategy import load_strategy


STRATEGY = {
    "name": "rsi_oversold_a_share",
    "version": "1.0.0",
    "description": "RSI < 30 with volume ratio > 1.0",
    "condition": {
        "op": "AND",
        "args": [
            {
                "indicator": "rsi",
                "params": {"window": 14},
                "cmp": "lt",
                "value": 30,
            },
            {
                "indicator": "volume_ratio",
                "params": {"window": 5},
                "cmp": "gt",
                "value": 1.0,
            },
        ],
    },
}


def main() -> None:
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=180)

    symbols = ["000001", "000002", "600519"]  # 平安银行、万科、贵州茅台

    print(f"Downloading {len(symbols)} symbols from AKShare ({start} ~ {end})...")
    adapter = AKShareAdapter()
    paths = download_to_csv(adapter, symbols, start, end, out_dir="data/real")
    print(f"Saved: {list(paths.values())}")

    loader = CSVDataLoader("data/real")
    strategy = load_strategy(STRATEGY)
    engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
    result = engine.run(strategy, start, end)

    print("\n=== 绩效指标 ===")
    for k, v in result.metrics.items():
        print(f"  {k}: {v}")
    print("\nSummary:", result.summary())

    if not result.trades.empty:
        print("\n=== 命中记录 ===")
        print(result.trades.tail(20).to_string(index=False))


if __name__ == "__main__":
    main()
