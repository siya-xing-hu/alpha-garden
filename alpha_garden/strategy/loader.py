"""Strategy loader: dict / JSON → validated `Strategy`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from alpha_garden.strategy.dsl import ConditionNode
from alpha_garden.strategy.schema import Strategy


def load_strategy(data: dict[str, Any] | str | Path) -> Strategy:
    if isinstance(data, (str, Path)):
        text = Path(data).read_text(encoding="utf-8")
        data = json.loads(text)
    if not isinstance(data, dict):
        raise TypeError(f"Cannot load strategy from {type(data)!r}")
    if "condition" not in data:
        raise ValueError("Strategy dict must have a 'condition' field")
    condition = ConditionNode.from_dict(data["condition"])
    return Strategy(
        name=data["name"],
        version=data["version"],
        condition=condition,
        description=data.get("description", ""),
        parent_id=data.get("parent_id"),
        strategy_id=data.get("strategy_id"),
        meta=data.get("meta", {}),
    )
