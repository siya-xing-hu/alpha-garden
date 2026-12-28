"""AI configuration management.

Settings can come from:
1. Defaults in ``AISettings``.
2. A JSON config file (default: ``.alpha_garden/ai.json`` in the project root).
3. Environment variables (highest priority):
   - ``ALPHA_GARDEN_AI_CONFIG`` — override config file path
   - ``ALPHA_GARDEN_AI_API_KEY``
   - ``ALPHA_GARDEN_AI_BASE_URL``
   - ``ALPHA_GARDEN_AI_MODEL``

The config file is plain JSON and may contain the API key, so treat it like a
secret in production.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


DEFAULT_CONFIG_PATH = Path(".alpha_garden/ai.json")


class AISettings(BaseModel):
    """User-tunable AI settings."""

    provider: str = Field(
        default="anthropic",
        description="LLM provider; only 'anthropic' is built-in today.",
    )
    api_key: str = Field(
        default="",
        description="API key for the chosen provider.",
    )
    base_url: str | None = Field(
        default=None,
        description="Custom base URL for third-party/proxy endpoints.",
    )
    model: str = Field(
        default="claude-opus-4-7",
        description="Model identifier; can be any model the endpoint supports.",
    )
    max_tokens: int = Field(default=4096, ge=1)
    effort: str = Field(default="high")
    cache_system_prompt: bool = Field(default=False)

    def to_client_kwargs(self) -> dict[str, Any]:
        """Return kwargs suitable for ``AnthropicLLMClient``.

        Omits empty fields so the wrapper applies its own defaults where needed.
        """
        return {
            "api_key": self.api_key,
            "model": self.model,
            "max_tokens": self.max_tokens,
            "effort": self.effort,
            "cache_system_prompt": self.cache_system_prompt,
            "base_url": self.base_url,
        }


def _default_path() -> Path:
    return Path(os.environ.get("ALPHA_GARDEN_AI_CONFIG", DEFAULT_CONFIG_PATH))


def load_ai_settings(path: str | Path | None = None) -> AISettings:
    """Load settings from file and environment variables."""
    config_path = Path(path) if path else _default_path()
    data: dict[str, Any] = {}
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

    env_overrides: dict[str, Any] = {}
    if os.environ.get("ALPHA_GARDEN_AI_API_KEY"):
        env_overrides["api_key"] = os.environ["ALPHA_GARDEN_AI_API_KEY"]
    if os.environ.get("ALPHA_GARDEN_AI_BASE_URL"):
        env_overrides["base_url"] = os.environ["ALPHA_GARDEN_AI_BASE_URL"]
    if os.environ.get("ALPHA_GARDEN_AI_MODEL"):
        env_overrides["model"] = os.environ["ALPHA_GARDEN_AI_MODEL"]

    return AISettings(**{**data, **env_overrides})


def save_ai_settings(settings: AISettings, path: str | Path | None = None) -> None:
    """Persist settings to JSON file."""
    config_path = Path(path) if path else _default_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with config_path.open("w", encoding="utf-8") as f:
        json.dump(settings.model_dump(), f, ensure_ascii=False, indent=2)
