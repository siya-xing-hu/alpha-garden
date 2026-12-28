"""LLM-backed feature generator.

Proposes new indicator specs by asking Claude to reason about existing
indicators, recent backtest results, market observations, or a user-provided
description. Output is validated against a Pydantic schema and converted back
to the project's ``IndicatorSpec`` objects.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field

from alpha_garden.ai.config import AISettings
from alpha_garden.ai.feature_generator import FeatureGenerator, IndicatorSpec
from alpha_garden.ai.llm_client import AnthropicLLMClient
from alpha_garden.indicators import indicator_registry


class ProposedIndicator(BaseModel):
    """Schema for one LLM-proposed indicator."""

    name: str = Field(
        ...,
        pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$",
        description="Identifier for the new indicator (snake_case).",
    )
    params: dict[str, int | float | bool | str | None] = Field(
        default_factory=dict,
        description="Constructor parameters for the indicator.",
    )
    description: str = Field(
        ...,
        description="What the indicator measures and how it is computed.",
    )
    rationale: str = Field(
        ...,
        description="Why this indicator may help the strategy or fill a gap.",
    )


class ProposedIndicators(BaseModel):
    """Schema returned by ``messages.parse``."""

    indicators: list[ProposedIndicator] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="List of proposed indicators.",
    )


class LLMFeatureGenerator(FeatureGenerator):
    """Generate new indicator ideas with Claude.

    ``observations`` can be any JSON-serializable context: backtest metrics,
    a market-regime description, a target anomaly, or a user request such as
    "propose a mean-reversion filter for A-shares".
    """

    DEFAULT_SYSTEM = (
        "You are a quantitative research assistant. Given the existing "
        "indicators in a strategy platform and a set of observations, propose "
        "new technical indicators. Each proposal must include a valid Python "
        "identifier name, constructor parameters, a one-sentence description, "
        "and a rationale. Avoid proposing indicators that already exist with "
        "the exact same parameters. Prefer indicators that can be computed "
        "from OHLCV history plus optional market_cap."
    )

    def __init__(
        self,
        client: AnthropicLLMClient | None = None,
        settings: AISettings | None = None,
        system_prompt: str | None = None,
        max_proposals: int | None = None,
    ) -> None:
        if client is not None:
            self.client = client
        elif settings is not None:
            self.client = AnthropicLLMClient.from_settings(settings)
        else:
            self.client = AnthropicLLMClient()
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM
        self.max_proposals = max_proposals

    def propose_factor(self, observations: Any) -> list[IndicatorSpec]:
        prompt = self._build_prompt(observations)
        parsed = self.client.generate(
            prompt,
            system=self.system_prompt,
            output_format=ProposedIndicators,
        )
        proposals = parsed.indicators
        if self.max_proposals is not None:
            proposals = proposals[: self.max_proposals]
        return [
            IndicatorSpec(
                name=p.name,
                params=p.params,
                description=p.description,
            )
            for p in proposals
        ]

    def _build_prompt(self, observations: Any) -> str:
        existing: list[str] = []
        for name in indicator_registry.names():
            cls = indicator_registry.get(name)
            instance = cls()
            existing.append(f"- {name}: default params = {instance.params}")

        if isinstance(observations, str):
            obs_text = observations
        else:
            obs_text = json.dumps(
                observations, ensure_ascii=False, indent=2, default=str
            )

        return (
            "Existing registered indicators:\n"
            f"{chr(10).join(existing)}\n\n"
            "Observations / request:\n"
            f"{obs_text}\n\n"
            "Propose between 1 and 10 new indicators that could improve the "
            "strategy or fill a gap in the current indicator library. "
            "Return the result as structured JSON."
        )
