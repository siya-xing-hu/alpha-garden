"""OHLCV cleaning hooks.

Pure functions over DataFrames so they can be chained by the loader or
applied at snapshot-build time. Currently: drop rows with NaN in the
core columns and forward-fill close. Extend freely.
"""

from __future__ import annotations

import pandas as pd

_REQUIRED_COLS = ("open", "high", "low", "close", "volume")


def clean_ohlcv(
    df: pd.DataFrame,
    drop_nan: bool = True,
    ffill_close: bool = True,
) -> pd.DataFrame:
    missing = [c for c in _REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"OHLCV frame missing columns: {missing}")
    out = df.copy()
    if ffill_close:
        out["close"] = out["close"].ffill()
    if drop_nan:
        out = out.dropna(subset=list(_REQUIRED_COLS))
    return out
