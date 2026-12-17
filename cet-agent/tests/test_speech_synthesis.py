import json
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock

import av
import httpx
import pytest

from backend import speech_synthesis as speech
from backend.config import Settings
from backend.listening import tts as listening

MODELS = Path(__file__).resolve().parents[1] / "vocab-frontend" / "public" / "models"


@pytest.mark.parametrize("provider", ["edge", "minimax"])
async def test_partner_voices_keep_separate_tones_and_playable_audio(monkeypatch, provider):
    configure(monkeypatch, tts_provider=provider)
    source = (MODELS / "greetings" / "luna.mp3").read_bytes()
    synth = AsyncMock(return_value=source)
    monkeypatch.setattr(speech, "_synthesize_base", synth)
    results = []
    for name in ("cet-nailong", "cet-taffy", "cet-xiaoyan"):
        audio = await speech.synthesize_speech("Welcome!", voice=name)
        results.append(audio)
        with av.open(BytesIO(audio)) as clip:
            assert clip.streams.audio[0].codec_context.name.startswith("mp3")
            assert sum(frame.samples for frame in clip.decode(audio=0)) > 24000
    assert len(set([source, *results])) == 4
    calls = synth.await_args_list
    assert [call.args[1] for call in calls] == (
        ["en-US-GuyNeural", "en-US-AriaNeural", "en-US-AvaMultilingualNeural"] if provider == "edge"
        else ["English_Resonant_Man", "English_UpbeatWoman", "English_CalmWoman"]
    )
    assert calls[-1].args[2] == pytest.approx(1.09)
    assert calls[-1].kwargs["edge_pitch"] == "+12Hz"
    assert calls[-1].kwargs["minimax_pitch"] == 2
    assert all(call.kwargs["route"].protocol == provider for call in calls)
    assert all(call.kwargs["edge_pitch"] != "+0Hz" for call in calls)
    assert all(call.kwargs["minimax_pitch"] != 0 for call in calls)


def test_laugh_and_motion_share_one_timeline():
    with av.open(str(MODELS / "nailong" / "laugh.mp4")) as media:
        assert len(media.streams.video) == len(media.streams.audio) == 1
        video, audio = media.streams.video[0], media.streams.audio[0]
        assert video.frames == 98
        assert abs(video.duration * video.time_base - audio.duration * audio.time_base) < 0.04
        samples = [frame.to_ndarray() for frame in media.decode(audio=0)]
        assert all(abs(frame).max() < 0.01 for frame in samples[:10] + samples[-9:])
        assert max(abs(frame).max() for frame in samples) > 0.1


def configure(monkeypatch, **changes):
    values = {
        "tts_provider": "auto", "tts_api_key": "", "tts_voice": "English_radiant_girl",
        "tts_edge_voice": "en-US-JennyNeural", "tts_edge_male_voice": "en-US-GuyNeural",
        "tts_model": "speech-test", "tts_base_url": "https://voice.example/v1",
    }
    values.update(changes)
    monkeypatch.setattr(speech, "settings", Settings(_env_file=None, **values))


@pytest.mark.asyncio
async def test_no_secondary_key_uses_edge_without_sending_chat_credentials(monkeypatch):
    configure(monkeypatch)
    seen = []

    class Communicate:
        def __init__(self, text, voice, **kwargs):
            seen.append((text, voice, kwargs))

        async def stream(self):
            yield {"type": "WordBoundary", "text": "Hello"}
            yield {"type": "audio", "data": b"mp3"}

    monkeypatch.setattr("edge_tts.Communicate", Communicate)
    assert speech.tts_available()
    assert await speech.synthesize_speech("Hello", voice="English_Resonant_Man", speed=1.25) == b"mp3"
    assert seen[0][1] == "en-US-GuyNeural"
    assert seen[0][2]["rate"] == "+25%"


@pytest.mark.asyncio
async def test_explicit_minimax_uses_only_speech_key(monkeypatch):
    configure(monkeypatch, tts_api_key="voice-test-secret")
    seen = []

    async def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"base_resp": {"status_code": 0}, "data": {"audio": b"mp3".hex()}})

    client_class = httpx.AsyncClient
    monkeypatch.setattr(speech.httpx, "AsyncClient", lambda **kwargs: client_class(transport=httpx.MockTransport(handler)))
    assert await speech.synthesize_speech("Hello") == b"mp3"
    assert seen[0].headers["Authorization"] == "Bearer voice-test-secret"


@pytest.mark.asyncio
async def test_listening_saves_only_complete_audio_with_ordered_segments(monkeypatch, tmp_path):
    monkeypatch.setattr(listening, "AUDIO_DIR", tmp_path)
    settings = Settings(_env_file=None, tts_provider="edge")
    monkeypatch.setattr(listening, "settings", settings)
    synth = AsyncMock(side_effect=lambda text, **kwargs: text.encode())
    monkeypatch.setattr(listening, "synthesize_speech", synth)
    passage = {"id": 991, "level": "cet4", "speakers": "dual", "transcript": "M: Hello.\nW: Welcome.", "questions": []}
    result = await listening.synthesize_passage_audio(passage)
    manifest = json.loads((tmp_path / "991_segments.json").read_text())
    assert [item["text"] for item in manifest] == ["Hello.", "Welcome.", listening.BRIDGE_LINE]
    assert {item["provider"] for item in manifest} == {"edge"}
    assert len({id(call.kwargs["route"]) for call in synth.await_args_list}) == 1
    assert result.read_bytes() == b"Hello.Welcome.Now listen to the questions."
    synth.side_effect = RuntimeError("network unavailable")
    passage["id"] = 992
    with pytest.raises(RuntimeError):
        await listening.synthesize_passage_audio(passage)
    assert not (tmp_path / "992.mp3").exists()


@pytest.mark.asyncio
async def test_edge_retries_only_transient_segments(monkeypatch, tmp_path):
    configure(monkeypatch, tts_provider="edge")
    monkeypatch.setattr(listening, "settings", speech.settings)
    monkeypatch.setattr(listening, "AUDIO_DIR", tmp_path)
    monkeypatch.setattr(listening, "plan_segments", lambda *_: [
        listening.Segment("Test", "en-US-JennyNeural", 1.0, "transcript")
    ])
    speak = AsyncMock(side_effect=[ConnectionResetError(), b"mp3"])
    monkeypatch.setattr(listening, "synthesize_speech", speak)
    monkeypatch.setattr(listening.asyncio, "sleep", AsyncMock())
    audio = await listening.synthesize_passage_audio({"id": 5})
    assert audio.read_bytes() == b"mp3" and speak.await_count == 2
    speak.side_effect = ValueError("invalid voice")
    with pytest.raises(ValueError):
        await listening.synthesize_passage_audio({"id": 6})
    assert speak.await_count == 3 and not (tmp_path / "6.mp3").exists()
