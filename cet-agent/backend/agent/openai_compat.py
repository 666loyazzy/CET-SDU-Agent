"""Request controls for OpenAI Chat Completions model families.

The project also talks to OpenAI-compatible third-party providers, so model
specific parameters must only be changed for the official OpenAI endpoint.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit


def endpoint_host(base_url: str) -> str:
    return (urlsplit(base_url).hostname or "").lower()


def is_gpt_5_6(model: str, base_url: str) -> bool:
    """Return whether this is an official OpenAI GPT-5.6 family request."""

    normalized_model = (model or "").strip().lower()
    return (
        endpoint_host(base_url) == "api.openai.com"
        and (
            normalized_model == "gpt-5.6"
            or normalized_model.startswith("gpt-5.6-")
        )
    )


def chat_completion_controls(
    *,
    model: str,
    base_url: str,
    max_tokens: int,
    temperature: float | None = None,
    json_mode: bool = False,
) -> dict[str, Any]:
    """Build token/reasoning parameters accepted by the selected model.

    GPT-5.6 rejects the legacy ``max_tokens`` field and non-default
    ``temperature`` while reasoning is enabled. Low reasoning keeps the
    learner-facing generation paths responsive and cost-conscious.
    """

    if is_gpt_5_6(model, base_url):
        controls: dict[str, Any] = {
            "max_completion_tokens": max_tokens,
            "reasoning_effort": "low",
        }
    else:
        controls = {"max_tokens": max_tokens}
        if temperature is not None:
            controls["temperature"] = temperature
    if endpoint_host(base_url) == "api.deepseek.com" and model.startswith("deepseek-"):
        controls["extra_body"] = {"thinking": {"type": "disabled"}}
    if json_mode:
        controls["response_format"] = {"type": "json_object"}
    return controls
