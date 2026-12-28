"""alpha-garden Streamlit frontend.

Pages:
- 策略：编辑 / 加载策略 DSL
- 回测：运行回测并展示收益曲线、命中记录、绩效指标
- 进化：多代参数进化，展示冠军策略

Run with: streamlit run frontend/streamlit_app.py
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import streamlit as st

from alpha_garden.ai import (
    AISettings,
    LLMFeatureGenerator,
    LLMStrategyAnalyzer,
    load_ai_settings,
    save_ai_settings,
)
from alpha_garden.backtest import BacktestEngine
from alpha_garden.core.engine import StrategyEngine
from alpha_garden.data import InMemoryLoader
from alpha_garden.evolution import (
    EvolutionEngine,
    FitnessSelector,
    ParamBounds,
    RandomParamMutator,
)
from alpha_garden.indicators import indicator_registry
from alpha_garden.strategy import load_strategy


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def make_mock_frames(n_symbols: int = 5, n_days: int = 80, seed: int = 42):
    rng = np.random.default_rng(seed)
    frames: dict[str, pd.DataFrame] = {}
    start = date(2024, 1, 2)
    dates = [start + timedelta(days=i) for i in range(n_days)]
    idx = pd.DatetimeIndex(pd.to_datetime(dates))

    for i in range(n_symbols):
        rets = rng.normal(loc=0.0008, scale=0.012, size=n_days)
        close = 100 * np.exp(np.cumsum(rets))
        open_ = close * (1 + rng.normal(0, 0.002, size=n_days))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.004, size=n_days)))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.004, size=n_days)))
        base_vol = 1_000_000 * (1 + i * 0.2)
        volume = base_vol * (1 + rng.normal(0, 0.3, size=n_days))
        volume = np.maximum(volume, 1)
        market_cap = close * 10_000_000

        df = pd.DataFrame(
            {
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
                "market_cap": market_cap,
            },
            index=idx,
        )
        frames[f"S{i + 1}"] = df
    return frames


@st.cache_resource
def get_loader():
    return InMemoryLoader(make_mock_frames())


def ensure_ai_settings() -> AISettings:
    if "ai_settings" not in st.session_state:
        st.session_state["ai_settings"] = load_ai_settings()
    return st.session_state["ai_settings"]


def default_strategy_dict():
    return {
        "name": "ma_cross_vol_filter",
        "version": "1.0.0",
        "description": "MA(5) crosses above MA(10) with volume ratio filter",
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
                    "value": 1.0,
                },
            ],
        },
    }


def plot_equity_curve(trades: pd.DataFrame):
    if trades.empty or "return_5d" not in trades.columns:
        st.info("没有可绘制的收益数据。")
        return
    equity = (1 + trades["return_5d"].fillna(0)).cumprod()
    st.line_chart(equity, height=300)


# -----------------------------------------------------------------------------
# Sidebar
# -----------------------------------------------------------------------------

st.sidebar.title("alpha-garden")
page = st.sidebar.radio(
    "选择页面",
    ["策略", "回测", "进化", "已注册指标", "AI 设置", "AI 解释", "AI 因子"],
)

# -----------------------------------------------------------------------------
# Page: Strategy
# -----------------------------------------------------------------------------

if page == "策略":
    st.header("策略 DSL 编辑器")

    strategy_text = st.text_area(
        "策略 JSON",
        value=json.dumps(default_strategy_dict(), indent=2, ensure_ascii=False),
        height=400,
    )

    if st.button("加载 / 校验"):
        try:
            data = json.loads(strategy_text)
            strategy = load_strategy(data)
            st.session_state["strategy"] = strategy
            st.success(f"策略加载成功：{strategy.name} v{strategy.version}")
        except Exception as e:
            st.error(f"加载失败：{e}")

# -----------------------------------------------------------------------------
# Page: Backtest
# -----------------------------------------------------------------------------

elif page == "回测":
    st.header("回测")

    strategy = st.session_state.get("strategy")
    if strategy is None:
        strategy = load_strategy(default_strategy_dict())
        st.session_state["strategy"] = strategy

    st.write(f"当前策略：**{strategy.name}** v{strategy.version}")

    col1, col2 = st.columns(2)
    with col1:
        start = st.date_input("开始日期", value=date(2024, 1, 2))
    with col2:
        end = st.date_input("结束日期", value=date(2024, 3, 31))

    lookback = st.slider("lookback 天数", 10, 100, 30)
    horizons = st.multiselect(
        "远期收益周期",
        options=[1, 3, 5, 10, 20],
        default=[1, 3, 5, 10],
    )

    if st.button("运行回测"):
        loader = get_loader()
        engine = BacktestEngine(
            loader,
            lookback=lookback,
            horizons=tuple(sorted(horizons)),
        )
        with st.spinner("回测运行中..."):
            result = engine.run(strategy, start, end)

        st.subheader("绩效指标")
        m = result.metrics
        cols = st.columns(4)
        cols[0].metric("交易数", int(m.get("n_trades", 0)))
        cols[1].metric("5日平均收益", f"{m.get('mean_return_5d', 0):.4f}")
        cols[2].metric("5日胜率", f"{m.get('win_rate_5d', 0):.2%}")
        cols[3].metric("最大回撤", f"{m.get('max_drawdown', 0):.4f}")

        st.subheader("收益曲线（5日）")
        plot_equity_curve(result.trades)

        st.subheader("命中记录")
        if result.trades.empty:
            st.info("该策略在选定区间内没有命中股票。")
        else:
            st.dataframe(result.trades, use_container_width=True)

# -----------------------------------------------------------------------------
# Page: Evolution
# -----------------------------------------------------------------------------

elif page == "进化":
    st.header("策略进化实验")

    strategy = st.session_state.get("strategy")
    if strategy is None:
        strategy = load_strategy(default_strategy_dict())
        st.session_state["strategy"] = strategy

    st.write(f"基础策略：**{strategy.name}** v{strategy.version}")

    col1, col2, col3 = st.columns(3)
    with col1:
        n_generations = st.number_input("代数", min_value=1, max_value=20, value=4)
    with col2:
        population_size = st.number_input("种群大小", min_value=2, max_value=20, value=5)
    with col3:
        n_offspring = st.number_input("每代变异数", min_value=2, max_value=30, value=12)

    col4, col5 = st.columns(2)
    with col4:
        start = st.date_input("开始日期", value=date(2024, 1, 2), key="evo_start")
    with col5:
        end = st.date_input("结束日期", value=date(2024, 3, 31), key="evo_end")

    min_trades = st.slider("最小交易数", 1, 20, 3)

    if st.button("开始进化"):
        loader = get_loader()
        bt_engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
        mutator = RandomParamMutator(
            n_offspring=n_offspring,
            seed=42,
            bounds={
                ("volume_ratio", "window"): ParamBounds(min=3, max=15, step=1),
                ("volume_ratio", "value"): ParamBounds(min=0.5, max=3.0),
                ("ma_crossover", "fast"): ParamBounds(min=2, max=15, step=1),
                ("ma_crossover", "slow"): ParamBounds(min=5, max=30, step=1),
            },
        )
        selector = FitnessSelector(min_trades=min_trades)
        evo = EvolutionEngine(
            backtest_engine=bt_engine,
            mutator=mutator,
            selector=selector,
            n_generations=n_generations,
            population_size=population_size,
            start_date=start,
            end_date=end,
        )

        with st.spinner("进化运行中..."):
            result = evo.run(strategy)

        st.subheader("每代冠军")
        rows = []
        for gen, champion, score in result.champions():
            if champion is None:
                continue
            bt = result.generations[gen - 1].results[champion.strategy_id]
            rows.append(
                {
                    "代数": gen,
                    "策略名": champion.name,
                    "fitness": round(score, 4),
                    "交易数": bt.metrics["n_trades"],
                    "5日收益": round(bt.metrics["mean_return_5d"], 4),
                    "5日胜率": f"{bt.metrics['win_rate_5d']:.2%}",
                }
            )
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        else:
            st.info("没有产生有效冠军。")

        final = result.generations[-1].champion
        if final:
            st.subheader("最终冠军策略 DSL")
            st.json(final.to_dict())

# -----------------------------------------------------------------------------
# Page: Indicators
# -----------------------------------------------------------------------------

elif page == "已注册指标":
    st.header("已注册指标")
    st.write("系统启动时自动导入 `alpha_garden.indicators` 并注册以下指标：")
    names = indicator_registry.names()
    for name in names:
        cls = indicator_registry.get(name)
        st.markdown(f"- **{name}** — {cls.__module__}.{cls.__name__}")

# -----------------------------------------------------------------------------
# Page: AI Settings
# -----------------------------------------------------------------------------

elif page == "AI 设置":
    st.header("AI 设置")
    st.write("配置 LLM 提供商、模型与 API Key。配置保存在项目目录 ``.alpha_garden/ai.json``。")

    settings = ensure_ai_settings()

    provider = st.text_input("Provider", value=settings.provider, disabled=True)
    api_key = st.text_input(
        "API Key",
        value=settings.api_key,
        type="password",
        help="Anthropic 或兼容端点的 API Key",
    )
    base_url = st.text_input(
        "Base URL（可选）",
        value=settings.base_url or "",
        help="第三方代理 / 网关地址，留空使用官方 Anthropic 端点",
    )
    model = st.text_input(
        "Model",
        value=settings.model,
        help="模型 ID，例如 claude-opus-4-7 或第三方提供的模型",
    )
    col1, col2 = st.columns(2)
    with col1:
        max_tokens = st.number_input(
            "Max Tokens", min_value=256, max_value=65536, value=settings.max_tokens
        )
    with col2:
        effort = st.selectbox(
            "Effort",
            options=["low", "medium", "high", "max", "xhigh"],
            index=["low", "medium", "high", "max", "xhigh"].index(settings.effort)
            if settings.effort in ["low", "medium", "high", "max", "xhigh"]
            else 2,
        )
    cache_system_prompt = st.checkbox(
        "缓存 system prompt", value=settings.cache_system_prompt
    )

    if st.button("保存配置"):
        new_settings = AISettings(
            provider=provider,
            api_key=api_key,
            base_url=base_url or None,
            model=model,
            max_tokens=int(max_tokens),
            effort=effort,
            cache_system_prompt=cache_system_prompt,
        )
        save_ai_settings(new_settings)
        st.session_state["ai_settings"] = new_settings
        st.success("AI 配置已保存")

# -----------------------------------------------------------------------------
# Page: AI Explain
# -----------------------------------------------------------------------------

elif page == "AI 解释":
    st.header("AI 策略解释")

    settings = ensure_ai_settings()
    if not settings.api_key:
        st.warning("请先在「AI 设置」页面填写 API Key。")
        st.stop()

    strategy = st.session_state.get("strategy")
    if strategy is None:
        strategy = load_strategy(default_strategy_dict())
        st.session_state["strategy"] = strategy

    st.write(f"当前策略：**{strategy.name}** v{strategy.version}")

    col1, col2 = st.columns(2)
    with col1:
        start = st.date_input("开始日期", value=date(2024, 1, 2), key="ai_start")
    with col2:
        end = st.date_input("结束日期", value=date(2024, 3, 31), key="ai_end")

    max_snapshots = st.slider("解释命中记录数", 1, 20, 5)
    context = st.text_area(
        "额外上下文（可选）",
        value="",
        placeholder="例如：这是 A 股 mock 数据上的动量策略",
    )

    if st.button("运行回测并解释"):
        loader = get_loader()
        engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
        with st.spinner("运行回测..."):
            result = engine.run(strategy, start, end)

        matched = []
        for trade_date in loader.trade_dates(start, end):
            ctx = engine.snapshot_builder.build(trade_date)
            for snap in ctx.snapshots.values():
                if engine.engine.match(strategy, snap):
                    matched.append(snap)
                    if len(matched) >= max_snapshots:
                        break
            if len(matched) >= max_snapshots:
                break

        st.subheader("绩效指标")
        st.json(result.metrics)

        st.subheader("AI 解释")
        with st.spinner("Claude 思考中..."):
            try:
                analyzer = LLMStrategyAnalyzer(settings=settings)
                explanation = analyzer.explain(
                    strategy,
                    matched,
                    metrics=result.metrics,
                    context=context,
                )
                st.markdown(explanation)
            except Exception as e:
                st.error(f"AI 解释失败：{e}")

# -----------------------------------------------------------------------------
# Page: AI Factors
# -----------------------------------------------------------------------------

elif page == "AI 因子":
    st.header("AI 因子生成")

    settings = ensure_ai_settings()
    if not settings.api_key:
        st.warning("请先在「AI 设置」页面填写 API Key。")
        st.stop()

    strategy = st.session_state.get("strategy")
    if strategy is None:
        strategy = load_strategy(default_strategy_dict())
        st.session_state["strategy"] = strategy

    request = st.text_area(
        "生成请求",
        value="请提出可以与该策略组合或改进它的新因子。",
        height=100,
    )
    max_proposals = st.slider("最大提案数", 1, 10, 3)

    if st.button("生成因子"):
        loader = get_loader()
        engine = BacktestEngine(loader, lookback=30, horizons=(1, 3, 5, 10))
        start = date(2024, 1, 2)
        end = date(2024, 3, 31)
        with st.spinner("运行回测获取上下文..."):
            result = engine.run(strategy, start, end)

        observations = {
            "strategy": strategy.to_dict(),
            "metrics": result.metrics,
            "request": request,
        }

        st.subheader("AI 提议的因子")
        with st.spinner("Claude 思考中..."):
            try:
                generator = LLMFeatureGenerator(
                    settings=settings, max_proposals=max_proposals
                )
                specs = generator.propose_factor(observations)
                for spec in specs:
                    st.markdown(
                        f"- **{spec.name}** (params={spec.params}): {spec.description}"
                    )
            except Exception as e:
                st.error(f"AI 因子生成失败：{e}")
