# alpha-garden

一个**策略进化型量化研究系统**的 MVP 骨架。

这不是交易软件，而是一个可持续演化的“因子 + 策略 + 回测 + AI 分析”实验平台。目标是：你可以不断加指标、不断加策略、不断跑回测，最终演化出高收益策略。

## 核心能力

- **插件化技术指标**：新指标只需要一个文件 + 一个装饰器，无需改动引擎。
- **版本化策略 DSL**：策略是纯数据（JSON/dict），可序列化、可变异、可对比。
- **解耦回测引擎**：回测与策略/指标完全解耦，任何策略都可以被复用测试。
- **进化与 AI 扩展接口**：已预留策略变异、筛选、因子生成、策略解释等扩展点。

## 项目结构

```
alpha-garden/
├── alpha_garden/
│   ├── core/          # 快照类型、策略引擎、插件注册表
│   ├── indicators/    # 可插拔指标（MA crossover、volume ratio、turnover rate、RSI、MACD、Bollinger、ATR）
│   ├── strategy/      # 版本化策略 DSL + 条件求值器
│   ├── backtest/      # 与策略解耦的回测引擎
│   ├── data/          # 数据加载、清洗、快照生成
│   ├── evolution/     # 策略变异 / 筛选 / 策略库（接口）
│   ├── ai/            # 新因子生成 / 策略解释（接口）
│   └── api/           # FastAPI REST 接口
├── examples/          # 可运行的示例 demo
├── tests/             # 测试
├── Dockerfile         # Docker 启动
└── docker-compose.yml # 一键启动
```

## 快速启动

### 方式一：conda（推荐）

要求已安装 [Miniconda](https://docs.conda.io/en/latest/miniconda.html) 或 [Anaconda](https://www.anaconda.com/)。

```bash
# 1. 创建并激活 conda 环境
conda env create -f environment.yml
conda activate alpha-garden

# 2. 运行 MA crossover + volume filter 的示例
python examples/demo_ma_crossover.py

# 3. 启动前端
streamlit run frontend/streamlit_app.py

# 4. 运行测试
pytest tests/
```

环境更新（依赖变更后）：

```bash
conda env update -f environment.yml --prune
```

### 方式二：本地 Python 虚拟环境

要求 Python 3.10+。

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 2. 安装依赖
pip install -e ".[dev,api,frontend]"

# 3. 运行 MA crossover + volume filter 的示例
python examples/demo_ma_crossover.py

# 4. 启动前端
streamlit run frontend/streamlit_app.py

# 5. 运行测试
pytest tests/
```

### 方式三：Docker

```bash
# 构建镜像
docker build -t alpha-garden .

# 运行 demo
docker run --rm alpha-garden

# 运行测试
docker run --rm alpha-garden pytest

# 进入容器交互环境
docker run --rm -it alpha-garden bash
```

### 方式四：docker-compose

```bash
# 后端 demo
docker-compose up --build alpha-garden

# 前端（Streamlit）
docker-compose up --build frontend
```

打开浏览器访问 http://localhost:8501。

## 依赖安装模式

`pyproject.toml` 将依赖分为核心包与可选包，可按需安装：

| 模式 | 命令 | 说明 |
|------|------|------|
| 核心 | `pip install -e .` | 仅指标、策略、回测核心 |
| 前端 | `pip install -e ".[frontend]"` | 含 Streamlit UI |
| API | `pip install -e ".[api]"` | 含 FastAPI 服务 |
| 数据 | `pip install -e ".[data]"` | 含 DuckDB、AKShare、yfinance |
| AI | `pip install -e ".[ai]"` | 含 Anthropic Claude 驱动 |
| 开发 | `pip install -e ".[dev]"` | 含 pytest、httpx |
| 完整 | `pip install -e ".[dev,api,frontend,data,ai]"` | conda 环境默认 |

conda 环境 `environment.yml` 默认安装完整模式；本地虚拟环境可按上表自行选择。

## 前端界面

已提供基于 Streamlit 的 Web UI：

```bash
pip install -e ".[frontend]"
streamlit run frontend/streamlit_app.py
```

功能：
- **策略**：可视化编辑策略 DSL JSON
- **回测**：选择日期范围、运行回测、查看收益曲线与命中记录
- **进化**：配置参数后自动运行多代进化，查看每代冠军与最终策略
- **已注册指标**：查看系统当前加载的所有指标

## API 接口

启动 FastAPI：

```bash
pip install -e ".[api]"
uvicorn alpha_garden.api.app:create_app --reload
```

可用接口：

- `GET /health` — 健康检查
- `GET /indicators` — 列出已注册指标
- `GET /indicators/{name}/schema` — 指标参数
- `POST /strategies` — 创建/注册策略
- `GET /strategies` — 策略列表
- `GET /strategies/{id}` — 策略详情
- `POST /backtest` — 运行回测
- `POST /evolution/run` — 运行进化实验

示例：

```bash
curl -X POST http://localhost:8000/backtest \
  -H "Content-Type: application/json" \
  -d '{
    "strategy": {
      "name": "rsi_oversold",
      "version": "1.0.0",
      "condition": {
        "op": "AND",
        "args": [
          {"indicator": "rsi", "params": {"window": 14}, "cmp": "lt", "value": 30},
          {"indicator": "volume_ratio", "params": {"window": 5}, "cmp": "gt", "value": 1.0}
        ]
      }
    },
    "start": "2024-01-02",
    "end": "2024-03-31"
  }'
```

## 真实数据加载

支持 CSV / Parquet 两种格式：

### 单文件 per symbol

```
data/csv/
├── AAPL.csv
├── MSFT.csv
└── TSLA.csv
```

```python
from alpha_garden.data import CSVDataLoader
loader = CSVDataLoader("data/csv")
```

### 合并文件

CSV 包含 `symbol` 列：

```python
loader = CSVDataLoader("data/all.csv")
```

Parquet 同理：

```python
from alpha_garden.data import ParquetDataLoader
loader = ParquetDataLoader("data/parquet")
```

## 最小示例

`examples/demo_ma_crossover.py` 展示了完整流程：

1. 生成 mock 日线 OHLCV 数据
2. 加载策略 DSL：MA5 上穿 MA10，且成交量放大到 1 倍以上
3. 在 80 天数据上逐日扫描，命中股票
4. 计算 1/3/5/10 日远期收益与胜率/回撤

示例输出：

```
=== Matched trades ===
      date symbol  entry_close  return_1d  return_3d  return_5d  return_10d
2024-01-13     S4    99.246014  -0.001430  -0.039417  -0.073997   -0.079986
...

Summary: trades=5 mean_5d=0.0034 win_5d=75.00% max_dd=0.0000
```

## 扩展项目

### 添加新指标

在 `alpha_garden/indicators/` 下新增一个文件，继承 `IndicatorBase`，用 `@register("your_name")` 装饰：

```python
from alpha_garden.indicators.base import IndicatorBase, register
from alpha_garden.core.snapshot import StockSnapshot

@register("rsi14")
class RSI14(IndicatorBase):
    @property
    def name(self) -> str:
        return "rsi14"

    def __init__(self, window: int = 14):
        super().__init__(params={"window": window})

    def compute(self, snapshot: StockSnapshot) -> float:
        ...
```

无需修改引擎，`import alpha_garden.indicators` 时自动注册。

### 添加新策略

写一份 JSON 或 dict：

```json
{
  "name": "rsi_oversold",
  "version": "1.0.0",
  "condition": {
    "op": "AND",
    "args": [
      {"indicator": "rsi14", "params": {"window": 14}, "cmp": "lt", "value": 30},
      {"indicator": "volume_ratio", "params": {"window": 5}, "cmp": "gt", "value": 1.5}
    ]
  }
}
```

用 `load_strategy(dict)` 加载后丢给 `BacktestEngine` 即可。

## 进化示例

`examples/demo_evolution.py` 从基础策略出发，自动搜索更优参数：

```bash
python examples/demo_evolution.py
```

它会跑 4 代进化，每代对 MA 窗口和成交量阈值做随机扰动，用 5 日收益 + 胜率 + 回撤作为 fitness，最终输出冠军策略的参数。

示例输出片段：

```
=== 每代冠军 ===
Gen 1: ma_cross_vol_filter-mut7  fitness=0.2543  trades=14  mean_5d=0.0116  win_5d=84.62%
Gen 2: ma_cross_vol_filter-mut7-mut11  fitness=0.2931  trades=17  mean_5d=0.0145  win_5d=92.86%
...
```

核心 API：

```python
from alpha_garden.evolution import (
    EvolutionEngine,
    RandomParamMutator,
    FitnessSelector,
    ParamBounds,
)

evo = EvolutionEngine(
    backtest_engine=backtest_engine,
    mutator=RandomParamMutator(n_offspring=12, seed=42),
    selector=FitnessSelector(min_trades=3),
    n_generations=4,
    population_size=5,
)
result = evo.run(base_strategy)
```

## 真实数据接入

已内置 AKShare（A股）和 yfinance（美股/全球）适配器：

```bash
pip install -e ".[data]"
python examples/demo_real_data.py
```

示例：下载 A 股数据并回测

```python
from datetime import date, timedelta
from alpha_garden.data.adapters.akshare import AKShareAdapter
from alpha_garden.data.downloader import download_to_csv
from alpha_garden.data import CSVDataLoader
from alpha_garden.backtest import BacktestEngine
from alpha_garden.strategy import load_strategy

adapter = AKShareAdapter()
symbols = ["000001", "000002", "600519"]
end = date.today() - timedelta(days=1)
start = end - timedelta(days=180)

download_to_csv(adapter, symbols, start, end, out_dir="data/real")
loader = CSVDataLoader("data/real")
strategy = load_strategy({...})
result = BacktestEngine(loader).run(strategy, start, end)
```

自定义适配器：继承 `alpha_garden.data.adapters.base.DataAdapter`，实现 `fetch_daily` 即可。

## 高级功能

`examples/demo_advanced.py` 展示交易成本、参数网格搜索、并行回测和 DuckDB 持久化：

```bash
python examples/demo_advanced.py
```

### 交易成本

```python
from alpha_garden.backtest import BacktestEngine, default_costs

engine = BacktestEngine(
    loader,
    cost_fn=default_costs(commission=0.0003, slippage=0.001, tax=0.001),
)
```

### 参数网格搜索

```python
from alpha_garden.strategy import ParameterGrid

grid = ParameterGrid(
    base_strategy,
    grid={
        ("volume_ratio", "window"): [3, 5, 10],
        ("volume_ratio", "value"): [0.8, 1.0, 1.5],
    },
)
results = grid.search(backtest_engine, start, end, metric="sharpe_5d")
```

### 并行回测

```python
from alpha_garden.backtest import ParallelBacktestRunner

runner = ParallelBacktestRunner(loader, n_workers=4)
results = runner.run(strategies, start, end)
```

### DuckDB 持久化

```python
from alpha_garden.data import DuckDBStore

with DuckDBStore("alpha_garden.db") as store:
    store.save_strategy(strategy)
    store.save_backtest(strategy_id, start, end, metrics, trades)
    print(store.list_strategies())
```

### 扩展绩效指标

回测结果现在包含：

- `mean_return_5d` / `win_rate_5d` / `max_drawdown`
- `sharpe_5d` / `sortino_5d` / `calmar`
- `volatility_annual`
- 基准对比：`active_return_5d` / `information_ratio`（传入 `benchmark_returns` 时）

## AI 功能（Claude 驱动）

已接入 Anthropic Claude，用于：
- **新因子生成**：根据现有指标、回测绩效或用户描述，自动提出新的技术指标。
- **策略解释**：把策略 DSL 和命中快照交给 Claude，生成人类可读的解释。

安装 AI 依赖并设置 API Key：

```bash
pip install -e ".[ai]"
export ANTHROPIC_API_KEY=sk-ant-...
```

支持三种配置方式（优先级从高到低）：

1. **环境变量**：`ANTHROPIC_API_KEY`、`ALPHA_GARDEN_AI_MODEL`、`ALPHA_GARDEN_AI_BASE_URL`
2. **配置文件**：项目根目录 `.alpha_garden/ai.json`
3. **Streamlit 前端**：「AI 设置」页面可直接填写并保存

配置文件示例（适合第三方代理或自定义模型）：

```json
{
  "api_key": "sk-ant-...",
  "model": "claude-opus-4-7",
  "base_url": "https://your-proxy.example.com/v1",
  "max_tokens": 4096,
  "effort": "high",
  "cache_system_prompt": false
}
```

运行 AI demo：

```bash
python examples/demo_ai.py
```

示例输出会先打印回测绩效，随后显示：

```
=== Claude 策略解释 ===
该策略由 MA 金叉与成交量放大两个条件组成。命中当天...

=== Claude 新因子提议 ===
- cci_20: 20 日商品通道指数，补充 RSI 未覆盖的均值回归场景 (params={'window': 20})
```

核心 API：

```python
from alpha_garden.ai import (
    AISettings,
    LLMFeatureGenerator,
    LLMStrategyAnalyzer,
    load_ai_settings,
)
from alpha_garden.strategy import load_strategy

settings = load_ai_settings()  # 或 AISettings(api_key=..., model=..., base_url=...)

# 解释策略
analyzer = LLMStrategyAnalyzer(settings=settings)
explanation = analyzer.explain(strategy, matched_snapshots, metrics=metrics)

# 生成新因子
generator = LLMFeatureGenerator(settings=settings, max_proposals=3)
specs = generator.propose_factor({
    "strategy": strategy.to_dict(),
    "metrics": metrics,
    "request": "请提出可以与该策略组合的新因子",
})
```

前端在「AI 设置」「AI 解释」「AI 因子」三个页面可直接配置并使用 AI 能力。

默认使用 `claude-opus-4-7`、adaptive thinking 与结构化 JSON 输出；错误会被包装为 `alpha_garden.ai.LLMError`。

## 后续路线

1. **指标工厂**：接入 `ai/feature_generator.py` 自动生成新因子。
2. **策略解释**：通过 `ai/strategy_analyzer.py` 解释策略命中原因。
3. **组合策略进化**：支持多策略组合、交叉、参数联合优化。
4. **真实数据源**：接入 TuShare / AKShare / yfinance 等实时/历史数据 API。
5. **生产化**：数据库替换 SQLite/DuckDB、Redis 缓存、异步任务队列。

## 许可

MIT
