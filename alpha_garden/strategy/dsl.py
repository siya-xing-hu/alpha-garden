"""Strategy condition DSL.

A condition is a recursive tree. Internal nodes are boolean combinators
(AND / OR / NOT). Leaf nodes are indicator comparisons:

    {
        "indicator": "ma_crossover",
        "params": {"fast": 5, "slow": 10},
        "cmp": "eq",                 # eq | ne | gt | ge | lt | le
        "value": true
    }

The DSL is intentionally tiny — every new indicator plugs in without
extending this grammar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

Combinator = Literal["AND", "OR", "NOT"]
Comparator = Literal["eq", "ne", "gt", "ge", "lt", "le"]

COMBINATORS: tuple[Combinator, ...] = ("AND", "OR", "NOT")
COMPARATORS: tuple[Comparator, ...] = ("eq", "ne", "gt", "ge", "lt", "le")


@dataclass
class ConditionNode:
    """Either a combinator (op in COMBINATORS) with `args`, or a leaf
    (`indicator` + `params` + `cmp` + `value`)."""

    op: Combinator | None = None
    args: list["ConditionNode"] | None = None
    indicator: str | None = None
    params: dict[str, Any] | None = None
    cmp: Comparator | None = None
    value: Any = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ConditionNode":
        if "op" in data:
            op = data["op"]
            if op not in COMBINATORS:
                raise ValueError(f"Unknown combinator {op!r}")
            args = [cls.from_dict(a) for a in data.get("args", [])]
            if op == "NOT" and len(args) != 1:
                raise ValueError("NOT requires exactly one arg")
            return cls(op=op, args=args)
        # leaf
        if "indicator" not in data or "cmp" not in data:
            raise ValueError(
                "Leaf condition requires 'indicator' and 'cmp'; got "
                f"{sorted(data)}"
            )
        cmp = data["cmp"]
        if cmp not in COMPARATORS:
            raise ValueError(f"Unknown comparator {cmp!r}")
        return cls(
            indicator=data["indicator"],
            params=data.get("params", {}),
            cmp=cmp,
            value=data.get("value"),
        )
