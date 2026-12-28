"""LLM-backed strategy analyzer.

Explains why a strategy matched (or failed to match) on a set of snapshots
by sending the strategy DSL and snapshot context to Claude.
"""

from __future__ import annotations

import json
from typing import Any

from alpha_garden.ai.config import AISettings
from alpha_garden.ai.llm_client import AnthropicLLMClient
from alpha_garden.ai.strategy_analyzer import StrategyAnalyzer
from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.strategy.schema import Strategy


class LLMStrategyAnalyzer(StrategyAnalyzer):
    """Explain strategy behavior in natural language with Claude.

    ``**kwargs`` can include:
    - ``context``: free-form user question or additional background
    - ``metrics``: a dict of backtest metrics to include in the prompt
    """

    DEFAULT_SYSTEM = (
        "You are a quantitative strategy analyst. Explain the provided "
        "strategy in plain language, describe why each matched snapshot "
        "satisfied the strategy's conditions, and highlight any risks or "
        "edge cases. Be concise but specific."
    )

    def __init__(
        self,
        client: AnthropicLLMClient | None = None,
        settings: AISettings | None = None,
        system_prompt: str | None = None,
    ) -> None:
        if client is not None:
            self.client = client
        elif settings is not None:
            self.client = AnthropicLLMClient.from_settings(settings)
        else:
            self.client = AnthropicLLMClient()
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM

    def explain(
        self,
        strategy: Strategy,
        matched_snapshots: list[StockSnapshot],
        **kwargs: Any,
    ) -> str:
        context = kwargs.get("context", "")
        metrics = kwargs.get("metrics")
        prompt = self._build_prompt(strategy, matched_snapshots, metrics, context)
        return str(self.client.generate(prompt, system=self.system_prompt))

    def _build_prompt(
        self,
        strategy: Strategy,
        snapshots: list[StockSnapshot],
        metrics: dict[str, Any] | None,
        context: str,
    ) -> str:
        strategy_text = json.dumps(
            strategy.to_dict(), ensure_ascii=False, indent=2
        )

        if snapshots:
            snapshot_lines = []
            for snap in snapshots:
                feats = {
                    k: (round(v, 6) if isinstance(v, float) else v)
                    for k, v in snap.features.items()
                }
                snapshot_lines.append(
                    f"- {snap.symbol} @ {snap.date}: "
                    f"open={snap.open:.4f}, high={snap.high:.4f}, "
                    f"low={snap.low:.4f}, close={snap.close:.4f}, "
                    f"volume={snap.volume:.0f}, features={feats}"
                )
            snapshot_text = "\n".join(snapshot_lines)
        else:
            snapshot_text = "(no matched snapshots provided)"

        metrics_text = ""
        if metrics:
            metrics_text = (
                "\nBacktest metrics:\n"
                + json.dumps(metrics, ensure_ascii=False, indent=2, default=str)
                + "\n"
            )

        context_text = f"\nAdditional context:\n{context}\n" if context else ""

        return (
            "Strategy DSL:\n"
            f"{strategy_text}\n"
            f"{metrics_text}"
            "\nMatched snapshots:\n"
            f"{snapshot_text}"
            f"{context_text}\n"
            "Explain what this strategy is doing, why the matched snapshots "
            "triggered it, and what an investor should watch out for."
        )
