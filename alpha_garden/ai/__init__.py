"""AI package: interfaces and LLM-backed implementations.

The base interfaces keep the engine decoupled; concrete LLM implementations
slot in without touching indicators, strategy, or backtest code.
"""

from alpha_garden.ai.config import AISettings, load_ai_settings, save_ai_settings
from alpha_garden.ai.feature_generator import FeatureGenerator, IndicatorSpec
from alpha_garden.ai.llm_client import AnthropicLLMClient, LLMError
from alpha_garden.ai.llm_feature_generator import LLMFeatureGenerator
from alpha_garden.ai.llm_strategy_analyzer import LLMStrategyAnalyzer
from alpha_garden.ai.strategy_analyzer import StrategyAnalyzer

__all__ = [
    "AISettings",
    "load_ai_settings",
    "save_ai_settings",
    "FeatureGenerator",
    "IndicatorSpec",
    "StrategyAnalyzer",
    "AnthropicLLMClient",
    "LLMError",
    "LLMFeatureGenerator",
    "LLMStrategyAnalyzer",
]
