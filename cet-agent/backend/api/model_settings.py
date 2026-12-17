"""Loopback-only settings for model routes. Responses contain no credentials."""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import asdict
from ipaddress import ip_address
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from backend.agent.openai_compat import chat_completion_controls
from backend.config import SpeechOptions, TextModel, settings
from backend.model_store import ModelStore
from backend.speech_synthesis import synthesize_speech

store = ModelStore(settings)
# SDK clients require a nonempty string even for a local server without authentication.
LOCAL_TOKEN = "cet-local-no-auth"

TEXT_PROTOCOLS = ["openai", "anthropic"]
CHANNELS = {
    "main": (
        "主文本模型",
        "阅读与听力出题、方法提取和通用辅导。其他文本任务默认共用，建议选择支持流式输出和 JSON 的模型。",
        TEXT_PROTOCOLS,
    ),
    "chat": (
        "首页对话",
        "首页问答、翻译对话和方法带练。可单独使用 Anthropic Messages。",
        TEXT_PROTOCOLS,
    ),
    "writing": ("作文评审", "实战评审、生成题目和语料升级，需支持结构化输出。", TEXT_PROTOCOLS),
    "speaking": ("口语对话", "口语教练与对话回复。麦克风输入还需要语音识别。", TEXT_PROTOCOLS),
    "pronunciation": (
        "发音讲解",
        "根据声学结果生成辅导建议。本地声学评分不依赖此模型。",
        TEXT_PROTOCOLS,
    ),
    "judge": ("语义判题", "默写近义答案判定及听力标签，需支持 JSON。", TEXT_PROTOCOLS),
    "memory": (
        "学习记忆",
        "从已授权的练习提取记忆，需要工具调用能力。配置模型不会开启记忆授权。",
        TEXT_PROTOCOLS,
    ),
    "asr": ("语音识别", "将口语录音转成文本，使用 DashScope 多模态识别接口。", ["dashscope"]),
    "tts": (
        "语音合成",
        "口语和听力共用合成服务，音色与语速分别配置。Edge 在线合成无需密钥。",
        ["edge", "minimax"],
    ),
    "embedding": (
        "向量检索",
        "用于语义相似度检索。向量维度须匹配当前索引，更换模型后需要重建对应向量。",
        ["embeddings"],
    ),
}


def _local(host: str | None) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host or "").is_loopback
    except ValueError:
        return False


def local_page(request: Request):
    # A custom header excludes cross-site forms. Check both the connection
    # and Host, including GET, so a DNS alias cannot administer this service.
    origin = request.headers.get("origin")
    if (
        request.client is None
        or not _local(request.client.host)
        or not _local(request.url.hostname)
        or request.headers.get("x-cet-settings") != "1"
        or request.headers.get("sec-fetch-site", "same-origin") not in {"same-origin", "none"}
        or (origin is not None and origin.rstrip("/") != str(request.base_url).rstrip("/"))
    ):
        raise HTTPException(403, "请在本机使用 127.0.0.1 或 localhost 打开设置。")


router = APIRouter(
    prefix="/settings/models", tags=["model-settings"], dependencies=[Depends(local_page)]
)


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: str = Field(min_length=1, max_length=128)
    protocol: str = Field(max_length=32)
    base_url: str = Field(default="", max_length=1024)
    model: str = Field(default="", max_length=200)
    api_key: SecretStr = SecretStr("")
    voice: str = Field(default="", max_length=128)
    male_voice: str = Field(default="", max_length=128)
    speech: SpeechOptions | None = None


async def _input(request: Request):
    # FastAPI's default validation errors can echo the body (including API keys).
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "请以 JSON 提交配置。")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 16384:
            raise HTTPException(413, "配置内容过长。")
        data.extend(chunk)
    try:
        return Change.model_validate_json(data)
    except ValidationError:
        raise HTTPException(422, "模型配置格式不正确，请检查字段和长度。") from None


def _channel(channel: str):
    if channel not in CHANNELS:
        raise HTTPException(404, "未找到该模型通道。")
    return CHANNELS[channel]


def _current(channel: str) -> TextModel:
    if channel in ("asr", "tts", "embedding"):
        return store.config.service_model(channel)
    return store.config.text_model(channel)


def _source(channel: str, route: TextModel) -> str:
    if channel in store.config._model_routes:
        return "custom"
    if channel not in ("main", "asr", "tts", "embedding") and route == _current("main"):
        return "inherited"
    if route.api_key or (channel == "tts" and store.config.tts_provider != "auto"):
        return "environment"
    return "default"


def _public_url(url: str):
    try:
        parsed = urlsplit(url)
        if (
            parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            return ""
        return url.rstrip("/")
    except ValueError:
        return ""


def _describe(channel: str):
    title, description, protocols = _channel(channel)
    route = _current(channel)

    def public(value: str) -> str:
        # Legacy configuration may have embedded a credential in the endpoint path.
        return "" if route.api_key and route.api_key in value else value

    return {
        "id": channel,
        "title": title,
        "description": description,
        "protocols": protocols,
        "protocol": route.protocol,
        "source": _source(channel, route),
        "configured": route.protocol == "edge"
        or bool(route.api_key and route.base_url and route.model),
        "has_key": bool(route.api_key and route.api_key != LOCAL_TOKEN),
        "model": public(route.model),
        "base_url": public(_public_url(route.base_url)),
        "voice": public(route.voice),
        "male_voice": public(route.male_voice),
        **({"speech": {key: public(value) if isinstance(value, str) else value
                       for key, value in asdict(route.speech_options()).items()}}
           if channel == "tts" else {}),
        "testable": channel not in ("asr", "tts"),
    }


def _check(revision: str | None = None):
    if store.unreadable:
        status = (
            "已暂停模型请求，本地练习仍可使用。"
            if store.config.model_requests_blocked
            else "仍在使用上次成功读取的配置。"
        )
        raise HTTPException(
            503,
            f"无法解密或读取本机模型配置。{status}已保留原文件，请使用原系统账户并检查数据目录的访问权限。",
        )
    if revision is not None and revision != store.revision:
        raise HTTPException(409, "配置已在其他页面更新。请重新打开模型配置后再试。")


@router.get("")
def overview():
    with store.lock:
        _check()
        return {
            "revision": store.revision,
            "embedding_dim": store.config.embedding_dim,
            "channels": [_describe(name) for name in CHANNELS],
        }


def _endpoint(value: str, protocol: str) -> str:
    try:
        parts = urlsplit(value)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise HTTPException(422, "基础 URL 格式不正确。") from None
    if (
        not host
        or port == 0
        or re.search(r"[\s\\?#@\x00-\x1f\x7f]", value)
        or not re.fullmatch(r"[A-Za-z0-9.:-]+", host)
        or not re.fullmatch(r"[/a-zA-Z0-9_.~:-]*", parts.path)
        or ".." in parts.path
        or parts.netloc.endswith(":")
        or (parts.scheme != "https" and not (parts.scheme == "http" and _local(host)))
    ):
        raise HTTPException(
            422,
            "请输入 HTTPS 基础 URL，不要包含账号、密钥、查询参数或片段。本机地址可以使用 HTTP。",
        )
    url = value.rstrip("/")
    suffix = {
        "openai": "/chat/completions",
        "anthropic": "/v1/messages",
        "embeddings": "/embeddings",
        "minimax": "/t2a_v2",
        "dashscope": "/api/v1/services/aigc/multimodal-generation/generation",
    }[protocol]
    if parts.path.rstrip("/").endswith(suffix):
        url = url[: -len(suffix)].rstrip("/")
    if protocol == "anthropic":
        url = url.removesuffix("/v1")
    if url.endswith("/responses"):
        raise HTTPException(422, "该通道需要 Chat Completions 兼容地址，请检查基础 URL。")
    return url


def _candidate(channel: str, change: Change, *, listing: bool = False):
    _, _, protocols = _channel(channel)
    _check(change.revision)
    protocol = change.protocol
    if protocol not in protocols:
        raise HTTPException(422, "所选通道不支持此协议。")
    options = change.speech
    if options and channel != "tts":
        raise HTTPException(422, "只有语音合成通道可以设置音色与语速。")
    voices = [change.voice]
    if options:
        voices.extend([options.listening_female, options.listening_male, options.narrator])
        if options.cet6_alt_male:
            voices.append(options.cet6_alt_male)
    elif protocol == "edge":
        voices.append(change.male_voice)
    token = change.api_key.get_secret_value().strip()
    if token and (not re.fullmatch(r"[\x21-\x7e]{1,4096}", token) or token == LOCAL_TOKEN):
        raise HTTPException(422, "API Key 格式不正确，请只填写密钥本身。")
    if any(
        re.search(r"[\x00-\x1f\x7f]", v) for v in (change.voice, change.male_voice, change.model)
    ):
        raise HTTPException(422, "模型和音色不能含有控制字符。")
    if protocol == "edge":
        if listing:
            raise HTTPException(422, "Edge 无需获取模型，请选择音色。")
        if not all(
            re.fullmatch(r"[\w-]+Neural", value) for value in voices
        ):
            raise HTTPException(422, "请填写完整的 Edge 音色名称，例如 en-US-JennyNeural。")
        male = options.listening_male if options else change.male_voice
        return TextModel("", "", "", "edge", change.voice, male, options)
    if not listing and (not change.model or re.search(r"\s", change.model)):
        raise HTTPException(422, "请获取模型并从列表中选择。")
    if not listing and protocol == "minimax" and not change.voice:
        raise HTTPException(422, "请填写 MiniMax 音色 ID。")
    url = _endpoint(change.base_url, protocol)
    current = _current(channel)
    # Never reuse a credential after a change to any part of the route.
    if not token and (protocol, url) == (current.protocol, current.base_url.rstrip("/")):
        token = current.api_key
    if not token and protocol == "openai" and _local(urlsplit(url).hostname):
        token = LOCAL_TOKEN
    if not token:
        raise HTTPException(422, "请填写 API Key。地址或协议变化后必须重新输入密钥。")
    if token != LOCAL_TOKEN and any(
        token == v or (len(token) >= 8 and token in v)
        for v in (change.model, url, change.male_voice, *voices)
    ):
        raise HTTPException(422, "请勿在模型 ID、地址或音色中填写密钥。")
    return TextModel(
        token, url, change.model, protocol, change.voice if protocol == "minimax" else "",
        speech=options,
    )


def _save(channel, route):
    try:
        store.commit(channel, route)
    except FileExistsError:
        raise HTTPException(409, "模型配置文件已变化，请重新打开设置。") from None
    except OSError:
        raise HTTPException(
            503, "配置保存失败。请检查本机账户和数据目录的写入权限，原配置未改变。"
        ) from None
    return overview()


@router.put("/{channel}")
async def update(channel: str, request: Request):
    change = await _input(request)
    with store.lock:
        return _save(channel, _candidate(channel, change))


@router.delete("/{channel}")
def restore(channel: str, revision: str = ""):
    _channel(channel)
    with store.lock:
        _check(revision)
        return _save(channel, None)


def _headers(route: TextModel):
    if route.protocol == "anthropic":
        return {"x-api-key": route.api_key, "anthropic-version": "2023-06-01"}
    return {"Authorization": "Bearer " + route.api_key}


async def _list_models(route: TextModel) -> list[str]:
    anthropic = route.protocol == "anthropic"
    suffix = {"anthropic": "/v1/models", "dashscope": "/compatible-mode/v1/models"}.get(
        route.protocol, "/models"
    )
    params = {"limit": "100"} if anthropic else {}
    ids = set()
    try:
        async with (
            asyncio.timeout(22),
            httpx.AsyncClient(timeout=15, follow_redirects=False) as client,
        ):
            for _ in range(20):
                async with client.stream(
                    "GET", route.base_url + suffix, headers=_headers(route), params=params
                ) as response:
                    if response.status_code != 200:
                        message = {
                            401: "请检查 API Key。",
                            403: "当前密钥没有读取模型列表的权限。",
                            404: "请检查基础 URL，或确认服务支持获取模型列表。",
                            405: "该服务不支持获取模型列表。",
                            429: "调用过于频繁，请稍后再试。",
                        }.get(response.status_code, "请检查服务地址和接口协议。")
                        raise HTTPException(
                            502, f"获取模型失败（HTTP {response.status_code}）。{message}"
                        )
                    raw = bytearray()
                    async for part in response.aiter_bytes():
                        if len(raw) + len(part) > 4 * 1024 * 1024:
                            raise HTTPException(502, "模型列表过大，请检查所填地址。")
                        raw.extend(part)
                page = json.loads(raw)
                rows = page["data"]
                if not isinstance(rows, list):
                    raise TypeError
                for item in rows:
                    name = item.get("id") if isinstance(item, dict) else item
                    if (
                        isinstance(name, str)
                        and 0 < len(name) <= 200
                        and name.isprintable()
                        and not re.search(r"\s", name)
                        and route.api_key not in name
                    ):
                        ids.add(name)
                if not anthropic or not page.get("has_more"):
                    break
                cursor = page.get("last_id")
                if (
                    not isinstance(cursor, str)
                    or cursor not in ids
                    or cursor == params.get("after_id")
                ):
                    raise ValueError
                params["after_id"] = cursor
            else:
                raise HTTPException(502, "模型列表分页过多，请检查服务地址。")
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "获取模型超时，请稍后重试。") from None
    except (httpx.HTTPError, httpx.InvalidURL):
        raise HTTPException(502, "无法连接模型服务，请检查地址和网络。") from None
    except (ValueError, KeyError, TypeError, RecursionError):
        raise HTTPException(502, "服务未返回有效的模型列表，请检查基础 URL 和协议。") from None
    if not ids:
        raise HTTPException(502, "没有可选模型，请检查密钥权限或所填地址。")
    return sorted(ids)


@router.post("/{channel}/list")
async def list_models(channel: str, request: Request):
    change = await _input(request)
    with store.lock:
        route = _candidate(channel, change, listing=True)
    return {"models": await _list_models(route)}


@router.post("/tts/preview/{role}")
async def preview_tts(role: str, request: Request):
    change = await _input(request)
    with store.lock:
        route = _candidate("tts", change)
    options = route.speech_options()
    samples = {
        "speaking": (route.voice, options.speaking_speed),
        "narrator": (options.narrator, options.narrator_speed),
        "cet4_female": (options.listening_female, options.cet4_speed),
        "cet4_male": (options.listening_male, options.cet4_speed),
        "cet6_female": (options.listening_female, options.cet6_speed),
        "cet6_male": (options.listening_male, options.cet6_speed),
        "cet6_alt": (options.cet6_alt_male, options.cet6_speed),
    }
    if role not in samples or not samples[role][0]:
        raise HTTPException(422, "请选择要试听的音色。")
    voice, speed = samples[role]
    text = "What time does the next train leave?"
    try:
        audio = await synthesize_speech(text, voice=voice, speed=speed, route=route)
    except Exception:
        raise HTTPException(502, "试听失败，请检查服务、音色和网络。") from None
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


async def _probe(route: TextModel, dimension: int):
    """Send a tiny, fixed request. Never include conversation or learner data."""
    headers = _headers(route)
    if route.protocol == "embeddings":
        suffix = "/embeddings"
        body = {"model": route.model, "input": ["CET"]}
    else:
        body = {"model": route.model, "messages": [{"role": "user", "content": "Reply with OK."}]}
        if route.protocol == "anthropic":
            suffix = "/v1/messages"
            body["max_tokens"] = 16
        else:
            suffix = "/chat/completions"
            options = chat_completion_controls(
                model=route.model, base_url=route.base_url, max_tokens=32
            )
            body.update(options.pop("extra_body", {}))
            body.update(options)
    try:
        async with (
            asyncio.timeout(25),
            httpx.AsyncClient(timeout=20, follow_redirects=False) as client,
            client.stream("POST", route.base_url + suffix, headers=headers, json=body) as response,
        ):
            status = response.status_code
            if not 200 <= status < 300:
                message = {
                    400: "请检查模型 ID 和协议。",
                    401: "密钥无效或已过期。",
                    403: "当前密钥无访问权限。",
                    404: "请检查基础 URL 和模型 ID。",
                    429: "配额不足或调用过于频繁。",
                }.get(status, "请检查服务地址与协议。")
                raise HTTPException(502, f"模型服务返回 HTTP {status}。{message}")
            data = bytearray()
            async for chunk in response.aiter_bytes():
                if len(data) + len(chunk) > 1024 * 1024:
                    raise HTTPException(502, "服务响应过大，请检查基础 URL。")
                data.extend(chunk)
        result = json.loads(data)
        if route.protocol == "embeddings":
            vector = result["data"][0]["embedding"]
            if (
                not isinstance(vector, list)
                or not vector
                or not all(type(x) in (int, float) for x in vector)
            ):
                raise ValueError
            if len(vector) != dimension:
                raise HTTPException(
                    422,
                    f"连接正常，但返回 {len(vector)} 维，当前索引要求 {dimension} 维。请使用维度匹配的模型。",
                )
        elif route.protocol == "anthropic":
            if not isinstance(result["content"], list) or not result["content"]:
                raise ValueError
        elif not isinstance(result["choices"][0]["message"], dict):
            raise ValueError
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "模型服务超时，请检查地址并稍后重试。") from None
    except (httpx.HTTPError, httpx.InvalidURL):
        raise HTTPException(502, "无法连接模型服务，请检查地址、网络和证书。") from None
    except (ValueError, KeyError, IndexError, TypeError, RecursionError):
        raise HTTPException(502, "返回结果与所选协议不匹配，请检查基础 URL 和模型 ID。") from None


@router.post("/{channel}/test")
async def test_connection(channel: str, request: Request):
    change = await _input(request)
    with store.lock:
        route = _candidate(channel, change)
        if route.protocol not in ("openai", "anthropic", "embeddings"):
            raise HTTPException(422, "该语音通道需在实际练习中验证。")
        dimension = store.config.embedding_dim
    await _probe(route, dimension)
    return {"message": "连接成功，模型已响应。本次测试未保存配置。"}
