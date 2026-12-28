"""Indicators package.

Importing this module triggers registration of every shipped indicator.
Future AI-generated indicators just need to be added to this package (or
imported here) and they will register themselves the same way.
"""

from alpha_garden.indicators.base import IndicatorBase, indicator_registry, register
from alpha_garden.indicators import ma_crossover  # noqa: F401
from alpha_garden.indicators import volume_ratio  # noqa: F401
from alpha_garden.indicators import turnover_rate  # noqa: F401
from alpha_garden.indicators import rsi  # noqa: F401
from alpha_garden.indicators import macd  # noqa: F401
from alpha_garden.indicators import bollinger  # noqa: F401
from alpha_garden.indicators import atr  # noqa: F401

__all__ = ["IndicatorBase", "indicator_registry", "register"]
