"""Tests for LLM-backed AI modules.

These tests use a fake Claude client so they run without an API key. Network
or real-API tests are skipped by default.
"""

from __future__ import annotations

import importlib.util
from datetime import date
from typing import Any

import pytest

from alpha_garden.ai import (
    AnthropicLLMClient,
    LLMFeatureGenerator,
    LLMStrategyAnalyzer,
)
from alpha_garden.ai.feature_generator import IndicatorSpec
from alpha_garden.ai.llm_client import LLMError
from alpha_garden.ai.llm_feature_generator import ProposedIndicator, ProposedIndicators
from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.strategy import load_strategy


class FakeLLMClient:
    """Stub that returns canned responses for unit tests."""

    def __init__(self, response: Any) -> None:
        self.response = response
        self.last_prompt: str | None = None

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        output_format: Any | None = None,
    ) -> Any:
        self.last_prompt = prompt
        return self.response


STRATEGY_DICT = {
    "name": "rsi_oversold",
    "version": "1.0.0",
    "condition": {
        "op": "AND",
        "args": [
            {"indicator": "rsi", "params": {"window": 14}, "cmp": "lt", "value": 30},
            {"indicator": "volume_ratio", "params": {"window": 5}, "cmp": "gt", "value": 1.0},
        ],
    },
}


def _make_snapshot(symbol: str = "S1") -> StockSnapshot:
    return StockSnapshot(
        symbol=symbol,
        date=date(2024, 1, 10),
        open=100.0,
        high=101.0,
        low=99.0,
        close=100.0,
        volume=1_500_000,
        features={"rsi|window=14": 28.0, "volume_ratio|window=5": 1.3},
    )


def test_llm_feature_generator_returns_specs() -> None:
    fake_response = ProposedIndicators(
        indicators=[
            ProposedIndicator(
                name="cci_20",
                params={"window": 20},
                description="20-day Commodity Channel Index",
                rationale="Captures mean-reversion extremes not covered by RSI.",
            ),
        ]
    )
    gen = LLMFeatureGenerator(client=FakeLLMClient(fake_response))
    specs = gen.propose_factor({"request": "mean reversion filter"})

    assert len(specs) == 1
    assert specs[0] == IndicatorSpec(
        name="cci_20",
        params={"window": 20},
        description="20-day Commodity Channel Index",
    )


def test_llm_feature_generator_respects_max_proposals() -> None:
    fake_response = ProposedIndicators(
        indicators=[
            ProposedIndicator(
                name=f"ind_{i}",
                params={},
                description=f"indicator {i}",
                rationale="rationale",
            )
            for i in range(5)
        ]
    )
    gen = LLMFeatureGenerator(
        client=FakeLLMClient(fake_response), max_proposals=2
    )
    specs = gen.propose_factor({"request": "volume indicators"})

    assert len(specs) == 2
    assert specs[0].name == "ind_0"


def test_llm_strategy_analyzer_explain() -> None:
    explanation = "The strategy matched because RSI was oversold and volume spiked."
    analyzer = LLMStrategyAnalyzer(client=FakeLLMClient(explanation))
    strategy = load_strategy(STRATEGY_DICT)
    snapshots = [_make_snapshot()]

    result = analyzer.explain(strategy, snapshots, metrics={"mean_return_5d": 0.05})

    assert result == explanation


def test_llm_strategy_analyzer_empty_snapshots() -> None:
    explanation = "No snapshots matched."
    analyzer = LLMStrategyAnalyzer(client=FakeLLMClient(explanation))
    strategy = load_strategy(STRATEGY_DICT)

    result = analyzer.explain(strategy, [])

    assert result == explanation


def test_llm_client_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    anthropic_spec = importlib.util.find_spec("anthropic")
    if anthropic_spec is None:
        pytest.skip("anthropic package not installed")

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        AnthropicLLMClient(api_key="")
