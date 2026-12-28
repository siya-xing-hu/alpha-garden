"""Tests for AI configuration management."""

from __future__ import annotations

import importlib.util
import json

import pytest

from alpha_garden.ai.config import AISettings, load_ai_settings, save_ai_settings


def test_default_settings() -> None:
    settings = AISettings()
    assert settings.provider == "anthropic"
    assert settings.model == "claude-opus-4-7"
    assert settings.max_tokens == 4096
    assert settings.effort == "high"
    assert settings.base_url is None


def test_load_from_file(tmp_path) -> None:
    path = tmp_path / "ai.json"
    path.write_text(
        json.dumps(
            {
                "model": "claude-sonnet-4-6",
                "base_url": "https://proxy.example.com/v1",
                "max_tokens": 2048,
            }
        ),
        encoding="utf-8",
    )
    settings = load_ai_settings(path)
    assert settings.model == "claude-sonnet-4-6"
    assert settings.base_url == "https://proxy.example.com/v1"
    assert settings.max_tokens == 2048


def test_env_overrides(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    path = tmp_path / "ai.json"
    path.write_text(
        json.dumps({"model": "claude-sonnet-4-6"}), encoding="utf-8"
    )
    monkeypatch.setenv("ALPHA_GARDEN_AI_MODEL", "custom-model")
    monkeypatch.setenv("ALPHA_GARDEN_AI_BASE_URL", "https://gateway.example.com")
    monkeypatch.setenv("ALPHA_GARDEN_AI_API_KEY", "sk-env")

    settings = load_ai_settings(path)
    assert settings.model == "custom-model"
    assert settings.base_url == "https://gateway.example.com"
    assert settings.api_key == "sk-env"


def test_save_and_reload(tmp_path) -> None:
    path = tmp_path / "ai.json"
    original = AISettings(
        api_key="sk-test",
        model="claude-haiku-4-5",
        base_url="https://proxy.example.com",
        cache_system_prompt=True,
    )
    save_ai_settings(original, path)
    reloaded = load_ai_settings(path)
    assert reloaded == original


def test_to_client_kwargs() -> None:
    settings = AISettings(
        api_key="sk-test",
        model="custom-model",
        base_url="https://proxy.example.com",
        max_tokens=1024,
        effort="medium",
        cache_system_prompt=True,
    )
    kwargs = settings.to_client_kwargs()
    assert kwargs["model"] == "custom-model"
    assert kwargs["base_url"] == "https://proxy.example.com"
    assert kwargs["max_tokens"] == 1024
    assert kwargs["effort"] == "medium"
    assert kwargs["cache_system_prompt"] is True
    assert kwargs["api_key"] == "sk-test"


def test_from_settings_creates_client(monkeypatch: pytest.MonkeyPatch) -> None:
    anthropic_spec = importlib.util.find_spec("anthropic")
    if anthropic_spec is None:
        pytest.skip("anthropic package not installed")

    from alpha_garden.ai.llm_client import AnthropicLLMClient

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    settings = AISettings(
        api_key="sk-test",
        model="claude-sonnet-4-6",
        base_url="https://proxy.example.com",
        max_tokens=2048,
        effort="low",
        cache_system_prompt=True,
    )
    client = AnthropicLLMClient.from_settings(settings)
    assert isinstance(client, AnthropicLLMClient)
    assert client.model == "claude-sonnet-4-6"
    assert client.base_url == "https://proxy.example.com"
    assert client.max_tokens == 2048
