"""Adapt the text-only subset used by exercises to the selected provider."""

from types import SimpleNamespace

from anthropic import AsyncAnthropic

from backend.config import TextModel


def text_client(route: TextModel, openai_factory, timeout: int = 90):
    if route.protocol == "anthropic":
        return AnthropicTextClient(route, timeout)
    return openai_factory(
        api_key=route.api_key or "missing",
        base_url=route.base_url,
        timeout=timeout,
        max_retries=0,
    )


class AnthropicTextClient:
    """Expose only the completion and delta fields consumed by CET tasks."""

    def __init__(self, route: TextModel, timeout: int):
        self.base_url = route.base_url
        self.client = AsyncAnthropic(
            api_key=route.api_key, base_url=route.base_url, timeout=timeout, max_retries=0
        )
        self.chat = SimpleNamespace(completions=self)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def close(self):
        await self.client.close()

    async def create(self, *, model, messages, stream=False, **options):
        instructions = [m["content"] for m in messages if m["role"] == "system"]
        if options.get("response_format", {}).get("type") == "json_object":
            instructions.append("Return only a valid JSON object, without Markdown fences.")
        request = {
            "model": model,
            "max_tokens": options.get("max_tokens") or options.get("max_completion_tokens") or 4096,
            "messages": [m for m in messages if m["role"] != "system"],
        }
        if instructions:
            request["system"] = "\n\n".join(instructions)
        if stream:
            return self._stream(request)
        result = await self.client.messages.create(**request)
        content = "".join(block.text for block in result.content if block.type == "text")
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    async def _stream(self, request):
        async with self.client.messages.stream(**request) as stream:
            async for part in stream.text_stream:
                yield SimpleNamespace(
                    choices=[SimpleNamespace(delta=SimpleNamespace(content=part))]
                )
