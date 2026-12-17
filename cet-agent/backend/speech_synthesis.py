"""One speech synthesis path for listening exercises and spoken replies."""

from __future__ import annotations

import asyncio

import httpx

from backend.config import TextModel, settings
from backend.partner_voice import PARTNER_VOICES, render_partner_voice


def tts_provider() -> str:
    return settings.service_model("tts").protocol


def tts_available(*, route: TextModel | None = None) -> bool:
    route = route or settings.service_model("tts")
    return route.protocol == "edge" or (route.protocol == "minimax" and bool(route.api_key))


def effective_voice(voice: str | None = None, *, route: TextModel | None = None) -> str:
    route = route or settings.service_model("tts")
    profile = PARTNER_VOICES.get(voice or "")
    if profile:
        return profile.edge if route.protocol == "edge" else profile.minimax
    if not voice or route.protocol == "minimax":
        return voice or route.voice
    if voice.endswith("Neural"):
        return voice
    if voice in {"English_Resonant_Man", "Indonesian_casual_reporter_vv2", "English_Trustworth_Man"}:
        return route.male_voice
    return route.voice


async def synthesize_speech(
    text: str, *, voice: str | None = None, speed: float = 1.0, route: TextModel | None = None
) -> bytes:
    if not text.strip():
        raise ValueError("朗读文本不能为空")
    if not 0.5 <= speed <= 2:
        raise ValueError("语速应在 0.5–2.0 倍之间")
    route = route or settings.service_model("tts")
    chosen_voice = effective_voice(voice, route=route)
    profile = PARTNER_VOICES.get(voice or "")
    if profile:
        speed = max(0.5, min(2.0, speed * profile.rate))
    audio = await _synthesize_base(
        text, chosen_voice, speed, route=route,
        edge_pitch=profile.edge_pitch if profile else "+0Hz",
        minimax_pitch=profile.minimax_pitch if profile else 0,
    )
    if profile:
        return await asyncio.to_thread(render_partner_voice, audio, profile)
    return audio


async def _synthesize_base(
    text: str, chosen_voice: str, speed: float, *, route: TextModel, edge_pitch: str, minimax_pitch: int,
) -> bytes:
    if route.protocol == "edge":
        from edge_tts import Communicate

        rate = f"{round((speed - 1) * 100):+d}%"
        async with asyncio.timeout(60):
            stream = Communicate(
                text, chosen_voice, rate=rate, pitch=edge_pitch, connect_timeout=15, receive_timeout=30,
            )
            audio = b"".join([chunk["data"] async for chunk in stream.stream() if chunk["type"] == "audio"])
        if not audio:
            raise RuntimeError("语音服务未返回音频，请重试")
        return audio

    if route.protocol != "minimax" or not route.api_key:
        raise RuntimeError("MiniMax 语音密钥尚未配置")
    payload = {
        "model": route.model, "text": text, "stream": False,
        "voice_setting": {"voice_id": chosen_voice, "speed": speed, "vol": 1, "pitch": minimax_pitch},
        "audio_setting": {"sample_rate": 32000, "bitrate": 128000, "format": "mp3", "channel": 1},
        "language_boost": "auto", "output_format": "hex",
    }
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{route.base_url.rstrip('/')}/t2a_v2",
            headers={"Authorization": f"Bearer {route.api_key}"}, json=payload,
        )
    if response.status_code != 200:
        raise RuntimeError(f"语音服务请求失败（HTTP {response.status_code}）")
    data = response.json()
    code = (data.get("base_resp") or {}).get("status_code")
    if code != 0:
        raise RuntimeError(f"语音合成失败（MiniMax {code}）")
    audio = bytes.fromhex((data.get("data") or {}).get("audio") or "")
    if not audio:
        raise RuntimeError("语音服务未返回音频，请重试")
    return audio
