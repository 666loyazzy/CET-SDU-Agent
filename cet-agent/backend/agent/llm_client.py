"""LLM provider abstraction with streaming.

Supports Anthropic and any OpenAI-compatible endpoint (OpenAI, DeepSeek, ...).
Each client exposes an async `stream(messages, system)` that yields text chunks.
"""

from __future__ import annotations

from typing import AsyncIterator, Protocol

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from backend.agent.openai_compat import chat_completion_controls
from backend.config import settings


class ChatMessage(dict):
    """Minimal typed dict for {role, content} messages."""


class LLMClient(Protocol):
    async def stream(
        self,
        messages: list[dict],
        system: str,
    ) -> AsyncIterator[str]:
        ...


class AnthropicClient:
    def __init__(self, api_key: str, model: str, base_url: str | None = None):
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is empty. Set it in .env.")
        self._client = AsyncAnthropic(api_key=api_key, base_url=base_url)
        self._model = model

    async def stream(
        self,
        messages: list[dict],
        system: str,
    ) -> AsyncIterator[str]:
        async with self._client.messages.stream(
            model=self._model,
            max_tokens=4096,
            system=system,
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text


class OpenAICompatClient:
    def __init__(self, api_key: str, base_url: str, model: str):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is empty. Set it in .env.")
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=90, max_retries=0)
        self._model = model

    async def stream(
        self,
        messages: list[dict],
        system: str,
    ) -> AsyncIterator[str]:
        full_messages = [{"role": "system", "content": system}] + messages
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=full_messages,
            stream=True,
            **chat_completion_controls(
                model=self._model,
                base_url=str(self._client.base_url),
                max_tokens=4096,
            ),
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta


def get_home_llm_client() -> LLMClient:
    """Only the home conversation may take the optional chat override."""
    route = settings.text_model("chat")
    if route.protocol == "disabled":
        raise ValueError("模型配置不可用，已暂停模型请求。")
    if route.protocol == "anthropic":
        return AnthropicClient(route.api_key, route.model, route.base_url)
    return OpenAICompatClient(route.api_key, route.base_url, route.model)


def get_llm_client() -> LLMClient:
    route = settings.text_model()
    if route.protocol == "disabled":
        raise ValueError("模型配置不可用，已暂停模型请求。")
    if route.protocol == "anthropic":
        return AnthropicClient(route.api_key, route.model, route.base_url)
    if route.api_key:
        return OpenAICompatClient(route.api_key, route.base_url, route.model)
    provider = settings.llm_provider
    if provider == "anthropic":
        return AnthropicClient(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
            base_url=settings.anthropic_base_url,
        )
    if provider in ("openai", "deepseek"):
        return OpenAICompatClient(
            api_key=route.api_key,
            base_url=route.base_url,
            model=route.model,
        )
    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")
