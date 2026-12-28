"""Versioned strategy schema.

A `Strategy` is pure data — it can be serialized to JSON, stored, mutated,
and compared across versions. The `condition` field is a recursive
`ConditionNode` (see `dsl.py`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass
class Strategy:
    name: str
    version: str
    condition: "Any"  # ConditionNode, typed loosely to avoid circular import
    description: str = ""
    parent_id: str | None = None
    strategy_id: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not SEMVER_RE.match(self.version):
            raise ValueError(
                f"version must be semver (X.Y.Z), got {self.version!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "condition": _node_to_dict(self.condition),
            "parent_id": self.parent_id,
            "strategy_id": self.strategy_id,
            "meta": self.meta,
        }


def _node_to_dict(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _node_to_dict(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_node_to_dict(x) for x in node]
    return node
