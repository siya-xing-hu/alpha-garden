"""Reusable Anthropic Claude client for the alpha-garden AI modules.

This wrapper intentionally stays thin: it only centralizes model defaults
(adaptive thinking + high effort), structured JSON output via Pydantic, prompt
caching, and error handling so that feature generators and strategy analyzers
don't duplicate Claude-specific boilerplate.
"""

from __future__ import annotations

import os
from typing import Any, TypeVar

try:
    import anthropic
except ImportError:  # pragma: no cover - optional ai extra
    anthropic = None  # type: ignore[assignment]

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Raised when an LLM call fails after SDK-level retries."""


class AnthropicLLMClient:
    """Thin wrapper around ``anthropic.Anthropic``.

    Defaults mirror the project's recommended Claude settings:
    - ``claude-opus-4-7`` for complex generation/explanation tasks
    - adaptive thinking
    - ``effort="high"`` (use ``xhigh`` or ``max`` when correctness is critical)

    Parameters
    ----------
    api_key:
        Anthropic API key. If ``None``, falls back to ``ANTHROPIC_API_KEY``.
    model:
        Model string passed to ``messages.create`` / ``messages.parse``.
        Can be any model the endpoint supports, e.g. a third-party proxy model.
    max_tokens:
        Per-response token budget.
    effort:
        ``output_config.effort`` value (low / medium / high / max / xhigh).
    cache_system_prompt:
        If ``True``, mark the system prompt with ``cache_control`` so repeated
        calls with the same instructions benefit from prompt caching.
    base_url:
        Custom base URL for third-party Anthropic-compatible endpoints.
    extra_headers:
        Additional headers sent with every request (useful for proxies / gateways).
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "claude-opus-4-7",
        max_tokens: int = 4096,
        effort: str = "high",
        cache_system_prompt: bool = False,
        base_url: str | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        if anthropic is None:
            raise RuntimeError(
                "The 'anthropic' package is not installed. "
                "Install it with: pip install -e '.[ai]'"
            )
        resolved_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not resolved_key:
            raise RuntimeError(
                "An Anthropic API key is required. Set the ANTHROPIC_API_KEY "
                "environment variable or pass api_key=..."
            )
        self.client = anthropic.Anthropic(
            api_key=resolved_key,
            base_url=base_url,
            default_headers=extra_headers,
        )
        self.model = model
        self.max_tokens = max_tokens
        self.effort = effort
        self.cache_system_prompt = cache_system_prompt
        self.base_url = base_url
        self.extra_headers = extra_headers
        self._thinking: dict[str, str] = {"type": "adaptive"}
        self._output_config: dict[str, Any] = {"effort": effort}

    @classmethod
    def from_settings(cls, settings: "AISettings") -> "AnthropicLLMClient":
        """Create a client from ``alpha_garden.ai.config.AISettings``."""
        from alpha_garden.ai.config import AISettings

        if not isinstance(settings, AISettings):
            raise TypeError("settings must be an AISettings instance")
        return cls(**settings.to_client_kwargs())

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        output_format: type[T] | None = None,
    ) -> str | T:
        """Call Claude and return either plain text or a validated Pydantic object.

        Parameters
        ----------
        prompt:
            User message content.
        system:
            Optional system prompt. Cached when ``cache_system_prompt=True``.
        output_format:
            A Pydantic ``BaseModel`` class. When supplied, ``messages.parse`` is
            used and the validated object is returned.

        Raises
        ------
        LLMError
            On any Anthropic API or unexpected failure.
        """
        system_kw: Any
        if system and self.cache_system_prompt:
            system_kw = [
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
                }
            ]
        else:
            system_kw = system

        messages = [{"role": "user", "content": prompt}]

        try:
            if output_format is not None:
                response = self.client.messages.parse(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    system=system_kw,
                    messages=messages,
                    output_format=output_format,
                    thinking=self._thinking,
                    output_config=self._output_config,
                )
                return response.parsed_output

            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_kw,
                messages=messages,
                thinking=self._thinking,
                output_config=self._output_config,
            )
            return "".join(
                block.text for block in response.content if block.type == "text"
            )
        except anthropic.APIError as exc:  # type: ignore[union-attr]
            raise LLMError(f"Claude API error: {exc}") from exc
        except Exception as exc:
            raise LLMError(f"Unexpected LLM error: {exc}") from exc
