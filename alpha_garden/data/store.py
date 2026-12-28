"""DuckDB persistence layer for strategies and backtest results.

Tables:
- strategies: id, name, version, parent_id, dsl_json, created_at
- backtest_results: id, strategy_id, start, end, metrics_json, trades_json, created_at
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


def _json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


@dataclass
class StoredStrategy:
    id: str
    name: str
    version: str
    dsl: dict[str, Any]
    parent_id: str | None = None
    created_at: str | None = None


@dataclass
class StoredBacktest:
    id: int
    strategy_id: str
    start: str
    end: str
    metrics: dict[str, float]
    trades: list[dict[str, Any]]
    created_at: str | None = None


class DuckDBStore:
    """Simple DuckDB-backed store. Falls back to sqlite3 if duckdb is not installed."""

    def __init__(self, path: str | Path = "alpha_garden.db") -> None:
        self.path = str(path)
        self._conn = None
        self._ensure_tables()

    def _connect(self):
        try:
            import duckdb

            return duckdb.connect(self.path)
        except ImportError:
            return sqlite3.connect(self.path)

    @property
    def conn(self):
        if self._conn is None:
            self._conn = self._connect()
        return self._conn

    def _ensure_tables(self) -> None:
        c = self.conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS strategies (
                id TEXT PRIMARY KEY,
                name TEXT,
                version TEXT,
                parent_id TEXT,
                dsl_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        c.execute("CREATE SEQUENCE IF NOT EXISTS backtest_result_seq START 1")
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS backtest_results (
                id INTEGER PRIMARY KEY DEFAULT nextval('backtest_result_seq'),
                strategy_id TEXT,
                start_date TEXT,
                end_date TEXT,
                metrics_json TEXT,
                trades_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.conn.commit()

    def save_strategy(self, strategy) -> None:
        from alpha_garden.strategy.schema import Strategy

        if not isinstance(strategy, Strategy):
            raise TypeError("strategy must be a Strategy instance")
        if strategy.strategy_id is None:
            strategy.strategy_id = f"{strategy.name}-{id(strategy)}"
        c = self.conn.cursor()
        c.execute(
            """
            INSERT OR REPLACE INTO strategies (id, name, version, parent_id, dsl_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                strategy.strategy_id,
                strategy.name,
                strategy.version,
                strategy.parent_id,
                _json(strategy.to_dict()),
            ),
        )
        self.conn.commit()

    def list_strategies(self) -> list[StoredStrategy]:
        c = self.conn.cursor()
        rows = c.execute(
            "SELECT id, name, version, parent_id, dsl_json, created_at FROM strategies ORDER BY created_at DESC"
        ).fetchall()
        return [
            StoredStrategy(
                id=r[0],
                name=r[1],
                version=r[2],
                parent_id=r[3],
                dsl=json.loads(r[4]),
                created_at=r[5],
            )
            for r in rows
        ]

    def get_strategy(self, strategy_id: str) -> StoredStrategy | None:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT id, name, version, parent_id, dsl_json, created_at FROM strategies WHERE id = ?",
            (strategy_id,),
        ).fetchone()
        if row is None:
            return None
        return StoredStrategy(
            id=row[0],
            name=row[1],
            version=row[2],
            parent_id=row[3],
            dsl=json.loads(row[4]),
            created_at=row[5],
        )

    def save_backtest(
        self,
        strategy_id: str,
        start: date,
        end: date,
        metrics: dict[str, float],
        trades: list[dict[str, Any]],
    ) -> int:
        c = self.conn.cursor()
        row = c.execute(
            """
            INSERT INTO backtest_results (strategy_id, start_date, end_date, metrics_json, trades_json)
            VALUES (?, ?, ?, ?, ?)
            RETURNING id
            """,
            (
                strategy_id,
                start.isoformat(),
                end.isoformat(),
                _json(metrics),
                _json(trades),
            ),
        ).fetchone()
        self.conn.commit()
        return row[0] if row else None

    def list_backtests(self, strategy_id: str | None = None) -> list[StoredBacktest]:
        c = self.conn.cursor()
        if strategy_id:
            rows = c.execute(
                "SELECT id, strategy_id, start_date, end_date, metrics_json, trades_json, created_at FROM backtest_results WHERE strategy_id = ? ORDER BY created_at DESC",
                (strategy_id,),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT id, strategy_id, start_date, end_date, metrics_json, trades_json, created_at FROM backtest_results ORDER BY created_at DESC"
            ).fetchall()
        return [
            StoredBacktest(
                id=r[0],
                strategy_id=r[1],
                start=r[2],
                end=r[3],
                metrics=json.loads(r[4]),
                trades=json.loads(r[5]),
                created_at=r[6],
            )
            for r in rows
        ]

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
