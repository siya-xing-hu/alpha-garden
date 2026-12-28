"""Backtest metrics: forward returns + aggregate stats.

Pure functions over pandas DataFrames so they can be reused outside the
engine (e.g. by evolution's selector when ranking candidate strategies).
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


def forward_returns(
    loader,
    symbol: str,
    entry_date,
    horizons: Iterable[int] = (1, 3, 5, 10),
) -> dict[int, float | None]:
    out: dict[int, float | None] = {}
    for h in horizons:
        entry = loader.bar(symbol, entry_date)
        if entry is None:
            out[h] = None
            continue
        # find the bar h trading-days later
        dates = loader.trade_dates(entry_date, entry_date)
        # we need a forward-looking date — re-derive from the symbol's index
        df = loader._frames.get(symbol)  # type: ignore[attr-defined]
        if df is None:
            out[h] = None
            continue
        ts = pd.Timestamp(entry_date)
        idx = df.index[df.index >= ts]
        if len(idx) <= h:
            out[h] = None
            continue
        exit_close = float(df.loc[idx[h], "close"])
        entry_close = float(entry["close"])
        out[h] = (exit_close - entry_close) / entry_close if entry_close else None
    return out


def _equity_curve(returns: pd.Series) -> pd.Series:
    return (1 + returns.fillna(0)).cumprod()


def _drawdown_series(returns: pd.Series) -> pd.Series:
    equity = _equity_curve(returns)
    peak = equity.cummax()
    return (equity - peak) / peak


def aggregate_metrics(
    trades: pd.DataFrame,
    risk_free_rate: float = 0.0,
    periods_per_year: float = 252.0 / 5.0,  # 5-day holding period
    benchmark_returns: pd.Series | None = None,
) -> dict[str, float]:
    if trades.empty:
        return {
            "n_trades": 0,
            "mean_return_5d": 0.0,
            "win_rate_5d": 0.0,
            "max_drawdown": 0.0,
            "sharpe_5d": 0.0,
            "sortino_5d": 0.0,
            "volatility_annual": 0.0,
            "calmar": 0.0,
        }
    r5 = trades["return_5d"].dropna()
    if r5.empty:
        return {"n_trades": int(len(trades)), **{k: 0.0 for k in _METRIC_KEYS}}

    mean_ret = float(r5.mean())
    win_rate = float((r5 > 0).mean())
    dd = _drawdown_series(r5)
    max_dd = float(dd.min())

    # per-trade volatility, annualized for the holding period
    vol = float(r5.std())
    annual_vol = vol * np.sqrt(periods_per_year)

    excess = r5 - risk_free_rate / periods_per_year
    sharpe = float(excess.mean() / vol * np.sqrt(periods_per_year)) if vol > 0 else 0.0

    downside = r5[r5 < 0].std()
    sortino = (
        float(excess.mean() / downside * np.sqrt(periods_per_year))
        if downside > 0
        else 0.0
    )

    calmar = -mean_ret * periods_per_year / max_dd if max_dd < 0 else 0.0

    metrics = {
        "n_trades": int(len(trades)),
        "mean_return_5d": mean_ret,
        "win_rate_5d": win_rate,
        "max_drawdown": max_dd,
        "sharpe_5d": sharpe,
        "sortino_5d": sortino,
        "volatility_annual": annual_vol,
        "calmar": calmar,
    }

    if benchmark_returns is not None and not benchmark_returns.empty:
        aligned = r5.reset_index(drop=True).reindex(benchmark_returns.index).dropna()
        bench_aligned = benchmark_returns.reindex(aligned.index)
        if len(aligned) > 1:
            active = aligned - bench_aligned
            metrics["active_return_5d"] = float(active.mean())
            metrics["active_volatility_annual"] = float(active.std() * np.sqrt(periods_per_year))
            metrics["information_ratio"] = (
                float(active.mean() / active.std() * np.sqrt(periods_per_year))
                if active.std() > 0
                else 0.0
            )

    return metrics


_METRIC_KEYS = (
    "mean_return_5d",
    "win_rate_5d",
    "max_drawdown",
    "sharpe_5d",
    "sortino_5d",
    "volatility_annual",
    "calmar",
)
