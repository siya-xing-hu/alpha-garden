"""Feature generator interface.

A feature generator proposes new indicators (or indicator configurations)
based on observed data. Future implementations might use an LLM to suggest
factors from a description of market conditions, or a learning loop that
proposes factors to fill gaps in current strategy performance.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any


@dataclass
class IndicatorSpec:
    name: str
    params: dict[str, Any] = field(default_factory=dict)
    description: str = ""


class FeatureGenerator(abc.ABC):
    @abc.abstractmethod
    def propose_factor(self, observations: Any) -> list[IndicatorSpec]:
        """Propose zero or more new indicator specs given observations."""
