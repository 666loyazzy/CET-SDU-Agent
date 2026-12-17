"""Speaking-mode audio endpoints: ASR (transcribe) + TTS (synthesize).

The two channels are independent:
- ASR: DashScope public gateway (dashscope.aliyuncs.com), qwen-audio-3.0-asr-flash.
  A 7B+ multimodal audio LLM used for ASR — noticeably more robust to noisy
  browser mic input, short/accented English, and non-native speakers than the
  dedicated streaming ASR paraformer-realtime-v2 (which was tried and reverted
  on 2026-09-22 after users reported quality drop). asr_options in the request
  disables Language ID and locks decoding to the configured language so short
  English clips don't get misidentified as Chinese.
- TTS: MiniMax T2A v2 or Edge TTS. The audio and response headers share
  the provider and voice selected at the start of the request.
"""

from __future__ import annotations

import base64
import logging
from typing import Annotated
from urllib.parse import quote

import httpx
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.config import settings
from backend.speech_synthesis import effective_voice, synthesize_speech

log = logging.getLogger("cet-agent.speech")

router = APIRouter()


class TTSRequest(BaseModel):
    text: str = Field(..., max_length=3000)
    voice: str | None = None
    speed: float | None = Field(default=None, ge=0.5, le=2.0)


def _mime_to_format(mime: str | None) -> str:
    """Map browser MediaRecorder MIME types → DashScope audio format tags."""
    if not mime:
        return "wav"
    m = mime.lower()
    if "webm" in m or "opus" in m:
        return "webm"
    if "mp3" in m or "mpeg" in m:
        return "mp3"
    if "ogg" in m:
        return "ogg"
    if "wav" in m or "wave" in m:
        return "wav"
    return "wav"


def _extract_transcript(data: dict) -> str | None:
    """Pull the transcript text out of DashScope's ASR response.

    qwen-audio-3.0-asr-flash on public dashscope returns:
      {"output": {"output": {"sentence": {"text": "...", "words": [...]}}}}
    Some deployments (older / private gateway) flatten to `output.sentence` or
    use `output.choices[0].message.content`. We handle all three, plus a couple
    of one-off shapes, so a minor upstream change doesn't 502 the endpoint.
    """
    if not isinstance(data, dict):
        return None
    output = data.get("output")
    if not isinstance(output, dict):
        if isinstance(output, str):
            return output.strip()
        return None
    # Unwrap the double-nested `output.output` shape (current public API).
    if isinstance(output.get("output"), dict):
        output = output["output"]

    sentence = output.get("sentence")
    if isinstance(sentence, dict) and isinstance(sentence.get("text"), str):
        return sentence["text"].strip()
    if isinstance(sentence, list):
        parts = [
            s.get("text", "").strip()
            for s in sentence
            if isinstance(s, dict) and s.get("text")
        ]
        joined = " ".join(p for p in parts if p).strip()
        if joined:
            return joined

    # Legacy multimodal-generation choices shape.
    choices = output.get("choices")
    if isinstance(choices, list) and choices:
        msg = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = msg.get("content") if isinstance(msg, dict) else None
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts = [
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in content
            ]
            joined = "".join(parts).strip()
            if joined:
                return joined

    for k in ("sentences", "segments"):
        arr = output.get(k)
        if isinstance(arr, list):
            parts = [s.get("text", "") if isinstance(s, dict) else str(s) for s in arr]
            joined = " ".join(p for p in parts if p).strip()
            if joined:
                return joined

    if isinstance(output.get("text"), str):
        return output["text"].strip()

    return None


@router.post("/speech/asr")
async def asr(audio: Annotated[UploadFile, File()]) -> dict:
    route = settings.service_model("asr")
    if not route.api_key:
        raise HTTPException(status_code=503, detail="请在模型设置中配置语音识别。")

    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="empty audio payload")
    if len(audio_bytes) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="audio too large (>25MB)")

    fmt = _mime_to_format(audio.content_type)
    b64 = base64.b64encode(audio_bytes).decode("ascii")
    data_uri = f"data:audio/{fmt};base64,{b64}"

    parameters: dict = {"format": fmt, "sample_rate": "16000"}
    if settings.asr_language_hints:
        parameters["asr_options"] = {
            "language": settings.asr_language_hints[0],
            "enable_lid": False,
        }

    payload = {
        "model": route.model,
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_audio", "input_audio": {"data": data_uri}}
                    ],
                }
            ]
        },
        "parameters": parameters,
    }
    base_url = route.base_url.rstrip("/")
    url = f"{base_url}/api/v1/services/aigc/multimodal-generation/generation"
    headers = {
        "Authorization": f"Bearer {route.api_key}",
        "Content-Type": "application/json",
        "X-DashScope-SSE": "disable",
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, headers=headers, json=payload)
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, "语音识别服务连接失败，请检查配置后重试。") from None

    if r.status_code != 200:
        body_text = r.text
        # DashScope returns HTTP 400 + code=CLIENT_ERROR when the audio reached
        # the server but the model couldn't detect any transcribable speech
        # (silence, sub-threshold volume, or user released the button too fast).
        # Treat it as a semantic "no speech" outcome, not a plumbing failure —
        # the frontend already has an empty-transcript branch.
        no_speech_markers = ("ASR_RESPONSE_HAVE_NO_WORDS", "NO_WORDS", "no valid audio")
        if r.status_code == 400 and any(m in body_text for m in no_speech_markers):
            try:
                body_json = r.json()
            except ValueError:
                body_json = {}
            return {
                "transcript": "",
                "no_speech": True,
                "request_id": body_json.get("request_id") if isinstance(body_json, dict) else None,
                "audio_bytes": len(audio_bytes),
                "format": fmt,
                "usage": {},
            }
        log.warning("ASR upstream HTTP %s", r.status_code)
        raise HTTPException(502, "语音识别暂时不可用，请检查配置后重试。")
    try:
        data = r.json()
        transcript = _extract_transcript(data)
    except (ValueError, TypeError, AttributeError):
        transcript = None
    if transcript is None:
        raise HTTPException(502, "语音识别返回了无法解析的结果，请稍后重试。")

    usage = data.get("usage") or {}
    return {
        "transcript": transcript,
        "request_id": data.get("request_id"),
        "audio_bytes": len(audio_bytes),
        "format": fmt,
        "usage": usage,
    }


@router.post("/speech/tts")
async def tts(req: TTSRequest) -> Response:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="朗读文本不能为空")
    route = settings.service_model("tts")
    try:
        speed = req.speed if req.speed is not None else route.speech_options().speaking_speed
        audio = await synthesize_speech(req.text, voice=req.voice, speed=speed, route=route)
    except Exception as exc:
        log.warning("speech synthesis failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="语音合成暂时不可用，请稍后重试") from exc
    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={
            "X-TTS-Voice": quote(effective_voice(req.voice, route=route), safe="-_."),
            "X-TTS-Provider": route.protocol,
        },
    )
