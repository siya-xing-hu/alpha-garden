"""Tests for FastAPI endpoints."""

from __future__ import annotations

from datetime import date

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient

from alpha_garden.api import create_app


BASE_STRATEGY = {
    "name": "api_test",
    "version": "1.0.0",
    "condition": {
        "op": "AND",
        "args": [
            {
                "indicator": "ma_crossover",
                "params": {"fast": 5, "slow": 10},
                "cmp": "eq",
                "value": True,
            },
            {
                "indicator": "volume_ratio",
                "params": {"window": 5},
                "cmp": "gt",
                "value": 0.5,
            },
        ],
    },
}


def client():
    app = create_app()
    return TestClient(app)


def test_health() -> None:
    response = client().get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_indicators() -> None:
    response = client().get("/indicators")
    assert response.status_code == 200
    names = response.json()
    assert "ma_crossover" in names
    assert "rsi" in names


def test_create_and_get_strategy() -> None:
    c = client()
    r = c.post("/strategies", json=BASE_STRATEGY)
    assert r.status_code == 200
    s = r.json()
    assert s["name"] == "api_test"

    r2 = c.get(f"/strategies/{s['strategy_id']}")
    assert r2.status_code == 200
    assert r2.json()["name"] == "api_test"


def test_backtest_endpoint() -> None:
    payload = {
        "strategy": BASE_STRATEGY,
        "start": date(2024, 1, 2).isoformat(),
        "end": date(2024, 3, 31).isoformat(),
        "lookback": 30,
        "horizons": [1, 3, 5, 10],
    }
    response = client().post("/backtest", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "metrics" in data
    assert "trades" in data
