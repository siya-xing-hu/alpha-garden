"""AI demo: use Claude to explain a strategy and propose new factors.

Configure via environment variables or a config file:
    export ANTHROPIC_API_KEY=...
    # optional: third-party endpoint / custom model
    export ALPHA_GARDEN_AI_BASE_URL=https://proxy.example.com/v1
    export ALPHA_GARDEN_AI_MODEL=claude-opus-4-7

Or create ``.alpha_garden/ai.json`` with the same keys.

Run:
    pip install -e ".[ai]"
    python examples/demo_ai.py
"""

from __future__ import annotations

from datetime import date

from alpha_garden.ai import (
    LLMFeatureGenerator,
    LLMStrategyAnalyzer,
    load_ai_settings,
)
from alpha_garden.backtest import BacktestEngine
from alpha_garden.core.snapshot import StockSnapshot
from alpha_garden.data import InMemoryLoader
from alpha_garden.strategy import load_strategy
from examples.demo_ma_crossover import STRATEGY_DICT, make_mock_frames


def main() -> None:
    settings = load_ai_settings()
    if not settings.api_key:
        print(
            "请先配置 Anthropic API Key：\n"
            "  1. 环境变量：export ANTHROPIC_API_KEY=sk-ant-...\n"
            "  2. 或创建 .alpha_garden/ai.json，写入 {\"api_key\": \"sk-ant-...\"}\n"
            "第三方端点可额外设置 ALPHA_GARDEN_AI_BASE_URL 与 ALPHA_GARDEN_AI_MODEL。"
        )
        return

    frames = make_mock_frames()
    loader = InMemoryLoader(frames)
    strategy = load_strategy(STRATEGY_DICT)

    start = date(2024, 1, 2)
    end = date(2024, 3, 31)
    engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
    result = engine.run(strategy, start, end)

    print("=== 回测绩效 ===")
    for k, v in result.metrics.items():
        print(f"  {k}: {v}")
    print("\nSummary:", result.summary())

    # Collect a few matched snapshots with computed indicator features.
    matched: list[StockSnapshot] = []
    for trade_date in loader.trade_dates(start, end):
        ctx = engine.snapshot_builder.build(trade_date)
        for snap in ctx.snapshots.values():
            if engine.engine.match(strategy, snap):
                matched.append(snap)
                if len(matched) >= 5:
                    break
        if len(matched) >= 5:
            break

    analyzer = LLMStrategyAnalyzer(settings=settings)
    print("\n=== Claude 策略解释 ===")
    explanation = analyzer.explain(
        strategy,
        matched[:5],
        metrics=result.metrics,
        context="这是 mock 数据上的 MA 金叉 + 成交量放大策略。",
    )
    print(explanation)

    generator = LLMFeatureGenerator(settings=settings, max_proposals=3)
    observations = {
        "strategy": strategy.to_dict(),
        "metrics": result.metrics,
        "request": "请提出可以与该策略组合或改进它的新因子。",
    }
    print("\n=== Claude 新因子提议 ===")
    specs = generator.propose_factor(observations)
    for spec in specs:
        print(f"- {spec.name}: {spec.description} (params={spec.params})")


if __name__ == "__main__":
    main()
