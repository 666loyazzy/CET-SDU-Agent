"""Text-to-speech synthesis for AI-generated listening passages.

Given a passage dict (transcript + questions), plan a sequence of speech
segments per the voice-config rules, use the shared speech service, then
concatenate the MP3 bytes and write to `data/generated_audio/{id}.mp3`.

Voice rules (from the listening preferences captured when synthesis starts):
- The question narrator has an independent voice and speed.
- Passage speed depends on level. An optional second male voice alternates in CET-6.
- Single-speaker: random M/F per passage (stable per id)
- Dual-speaker: `M:` lines → male voice, `W:` lines → female voice

Clips and their transcript manifest are retained for sentence-follow playback.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.config import SpeechOptions, settings
from backend.speech_synthesis import synthesize_speech, tts_available

log = logging.getLogger("cet-agent.listening.tts")

# --- Constants ---
BRIDGE_LINE = "Now listen to the questions."
CONCURRENCY = 2
AUDIO_DIR = settings.data_dir / "generated_audio"

# Match `M: ...`, `W: ...`, `M：...` (fullwidth colon fallback)
_LINE_RE = re.compile(r"^\s*(M|W)\s*[:：]\s*(.*?)\s*$")


@dataclass(frozen=True)
class Segment:
    text: str
    voice: str
    speed: float
    kind: str = "transcript"


def _pick_single(pid: int, male: tuple[str, float], female: tuple[str, float]) -> tuple[str, float]:
    """Stable-random M/F for single-speaker passage. Slight female bias since CET
    single-speaker passages historically use women more often."""
    return male if pid % 3 == 0 else female


def plan_segments(passage: dict[str, Any], options: SpeechOptions | None = None) -> list[Segment]:
    """Turn a passage payload into an ordered list of TTS jobs."""
    pid = int(passage["id"])
    level = passage["level"]
    speakers = passage.get("speakers") or "single"
    options = options or settings.service_model("tts").speech_options()
    speed = options.cet4_speed if level == "cet4" else options.cet6_speed
    alternate = options.cet6_alt_male if level == "cet6" and pid % 2 else None
    male = (alternate or options.listening_male, speed)
    female = (options.listening_female, speed)
    narrator = (options.narrator, options.narrator_speed)

    segments: list[Segment] = []

    transcript = (passage.get("transcript") or "").strip()
    if speakers == "dual":
        for raw in transcript.splitlines():
            line = raw.strip()
            if not line:
                continue
            m = _LINE_RE.match(line)
            if not m:
                # Missing M:/W: prefix in what claims to be a dual — fall back
                # to narrator so the audio still says something.
                segments.append(Segment(line, *narrator))
                continue
            speaker, content = m.group(1), m.group(2).strip()
            if not content:
                continue
            voice = male if speaker == "M" else female
            for sentence in _split_sentences(content):
                segments.append(Segment(sentence, *voice, kind="transcript"))
    else:
        voice = _pick_single(pid, male, female)
        for sentence in _split_sentences(transcript):
            segments.append(Segment(sentence, *voice, kind="transcript"))

    # Bridge between passage and question section (real CET listens have a
    # pre-recorded "Question 1..." kick-off; we borrow that pattern)
    segments.append(Segment(BRIDGE_LINE, *narrator, kind="bridge"))

    for q in passage.get("questions", []):
        opts = q["options"]
        text = (
            f"Question {q['q_no']}. {q['stem']} "
            f"A. {opts['A']} "
            f"B. {opts['B']} "
            f"C. {opts['C']} "
            f"D. {opts['D']}"
        )
        segments.append(Segment(text, *narrator, kind="question"))

    return segments


def _split_sentences(text: str) -> list[str]:
    """Split English transcript into playable clips while retaining punctuation."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


async def synthesize_passage_audio(passage: dict[str, Any]) -> Path:
    """Synthesize + concat all segments, write to `data/generated_audio/{id}.mp3`.

    Concurrency bounded by CONCURRENCY (semaphore) to stay under provider rate
    limits. If any segment fails, the whole synthesis raises — partial audio
    is worse than none.
    """
    # Keep the same provider across segments even if preferences change mid-passage.
    route = settings.service_model("tts")
    if not tts_available(route=route):
        raise RuntimeError("语音合成服务尚未配置")
    segments = plan_segments(passage, route.speech_options())
    if not segments:
        raise RuntimeError("no segments to synthesize")
    log.info("passage %s: %d segments queued", passage["id"], len(segments))

    sem = asyncio.Semaphore(CONCURRENCY)

    async def run(seg: Segment) -> bytes:
        async with sem:
            async def speak() -> bytes:
                return await synthesize_speech(seg.text, voice=seg.voice, speed=seg.speed, route=route)

            # A whole paper uses many requests. Retry only the interrupted
            # Edge segment and never automatically replay paid requests.
            if route.protocol != "edge":
                return await speak()
            from aiohttp import ClientConnectionError, ClientResponseError
            from edge_tts.exceptions import NoAudioReceived, WebSocketError

            for delay in (1, 3, 0):
                try:
                    return await speak()
                except (OSError, ClientConnectionError, NoAudioReceived, WebSocketError, ClientResponseError) as exc:
                    if not delay or (isinstance(exc, ClientResponseError)
                                     and exc.status not in (408, 429, 500, 502, 503, 504)):
                        raise
                    await asyncio.sleep(delay)

    tasks = [asyncio.create_task(run(s)) for s in segments]
    try:
        chunks = await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    out = AUDIO_DIR / f"{passage['id']}.mp3"
    segment_dir = AUDIO_DIR / f"{passage['id']}_segments"
    segment_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, Any]] = []
    for index, (seg, chunk) in enumerate(zip(segments, chunks), start=1):
        filename = f"{index:03d}.mp3"
        (segment_dir / filename).write_bytes(chunk)
        manifest.append({"index": index, "text": seg.text, "kind": seg.kind,
                         "filename": filename, "provider": route.protocol})
    out.write_bytes(b"".join(chunks))
    (AUDIO_DIR / f"{passage['id']}_segments.json").write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8"
    )
    log.info(
        "passage %s: wrote %.1f KB to %s",
        passage["id"],
        out.stat().st_size / 1024,
        out,
    )
    return out
