"""Synthetic signal checks verify algorithms/contracts, never human pronunciation accuracy."""

import copy
import hashlib
import io
import json
import wave
from pathlib import Path

import numpy as np
import pytest

from backend.word_pronunciation_harness import fallback_advice, validate_advice
from speech_service import engine
from speech_service import word_engine as worker

WORD = {
    "en": "access",
    "ipa": "ˈæksɛs",
    "phones": ["AE1", "K", "S", "EH0", "S"],
    "zh": "入口",
    "reference_id": "synthetic-access",
}


def signal(length=1.0, pitch=140, shift=0, gain=1.0):
    t = np.arange(round(16000 * length)) / 16000
    phase = 2 * np.pi * (pitch * t + 2 * np.sin(2 * np.pi * t / length))
    harmonics = sum(np.sin((h + shift) * phase) / (1 + h * 0.4) for h in range(1, 14))
    envelope = np.sin(np.pi * np.minimum(t / length, 1)) ** 0.25
    envelope *= 0.65 + 0.25 * np.cos(4 * np.pi * t / length)
    return np.clip(0.12 * gain * harmonics * envelope, -0.98, 0.98)


def wav(samples):
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(np.clip(samples * 32767, -32768, 32767).astype("<i2").tobytes())
    return data.getvalue()


@pytest.fixture
def aligned(monkeypatch):
    def locate(samples, exercise, offset):
        duration = len(samples) / 16000
        phones = exercise["pronunciation"].split()
        boundaries = np.linspace(offset + 0.02, offset + duration - 0.02, len(phones) + 1)
        return [
            {
                "text": exercise["text"],
                "start_s": float(boundaries[0]),
                "end_s": float(boundaries[-1]),
                "phones": [
                    {"phone": p, "start_s": float(boundaries[i]), "end_s": float(boundaries[i + 1])}
                    for i, p in enumerate(phones)
                ],
            }
        ]

    monkeypatch.setattr(engine, "align", locate)
    return locate


def test_identical_signal_reference_preserves_measured_data_and_stage_events(aligned):
    data = wav(signal())
    events = []
    word = {**WORD, "reference_sha256": hashlib.sha256(data).hexdigest()}
    result = worker.analyze_word(data, data, word, on_trace=events.append)
    assert result["score"]["status"] == "scored"
    assert result["score"]["total"] == 100
    assert result["score"]["label"] == "单词跟读分"
    assert result["score"]["calibrated_human_grade"] is False
    assert result["expected"]["phones"] == WORD["phones"]
    assert len(result["phonemes"]) == len(WORD["phones"])
    assert all(p["duration_ratio"] == 1 and p["spectral_distance"] == 0 for p in result["phonemes"])
    assert result["alignment"]["content_verified"] is False
    assert any(event[-1]["status"] == "running" for event in events)
    assert all(e["status"] == "completed" for e in result["trace"])
    assert len(result["trace"]) == 10
    assert all(len(e["skill_version"]) == 64 for e in result["trace"])
    assert len(result["chart"]["time_s"]) == len(result["chart"]["f0_hz"])
    assert result["quality"]["valid_frames"] > 10
    assert sum(c["weight"] for c in result["score"]["components"]) == pytest.approx(1)
    result["trace"][0]["status"] = "mutated"
    assert events[-1][0]["status"] == "completed"


@pytest.mark.parametrize("kind", ["silent", "clipped", "tone", "noise"])
def test_unusable_signals_retain_actual_chart_without_total(aligned, kind):
    t = np.arange(16000) / 16000
    samples = {
        "silent": np.zeros(16000),
        "clipped": np.sign(np.sin(2 * np.pi * 140 * t)),
        "tone": 0.3 * np.sin(2 * np.pi * 220 * t),
        "noise": np.random.default_rng(5).normal(0, 0.1, 16000),
    }[kind]
    result = worker.analyze_word(wav(samples), wav(signal()), WORD)
    assert result["score"]["total"] is None
    assert not result["quality"]["usable"]
    assert result["findings"][0]["code"] == "recording_quality"
    assert result["phonemes"] == []
    assert result["trace"][7]["status"] == "skipped"
    assert result["chart"]["waveform"]
    if kind == "silent":
        assert all(hz is None for hz in result["chart"]["f0_hz"])
        assert all(row[1:] == [0, 0] for row in result["chart"]["waveform"])


def test_bad_or_missing_reference_cannot_receive_total(aligned):
    data = wav(signal())
    for reference in (b"", wav(np.zeros(16000))):
        result = worker.analyze_word(data, reference, WORD)
        assert result["score"]["total"] is None
        assert result["findings"][0]["code"] == "reference"
        assert result["chart"]["f0_hz"]


def test_alignment_failure_cannot_become_a_content_or_phone_verdict(monkeypatch):
    monkeypatch.setattr(engine, "align", lambda *args: [])
    data = wav(signal())
    result = worker.analyze_word(data, data, WORD)
    assert result["score"]["total"] is None
    assert result["findings"][0]["code"] == "alignment"
    assert result["alignment"]["content_verified"] is False
    assert result["phonemes"] == []


def test_missing_or_reversed_phone_intervals_are_not_repaired(monkeypatch, aligned):
    def bad(*args):
        located = aligned(*args)
        located[0]["phones"][1]["end_s"] = -1
        return located

    monkeypatch.setattr(engine, "align", bad)
    data = wav(signal())
    assert worker.analyze_word(data, data, WORD)["score"]["total"] is None


def test_high_acoustic_mismatch_requests_word_check_without_substitution_diagnosis(
    monkeypatch, aligned
):
    monkeypatch.setattr(worker, "dtw_distance", lambda a, b: 1.9)
    data = wav(signal())
    result = worker.analyze_word(data, data, WORD)
    assert result["score"]["total"] is None
    assert result["quality"]["content_status"] == "mismatch_concern"
    assert result["findings"][0]["code"] == "acoustic_similarity"
    assert "确认当前单词" in result["score"]["reason"]
    assert result["alignment"]["content_verified"] is False
    assert all("substitution" not in p and "accuracy" not in p for p in result["phonemes"])


def test_spectral_and_duration_changes_lower_components(aligned):
    data, changed = wav(signal()), wav(signal(length=1.25, shift=1))
    result = worker.analyze_word(changed, data, WORD)
    components = {c["code"]: c for c in result["score"]["components"]}
    assert components["duration"]["value"] < 100
    assert components["acoustic_similarity"]["value"] < 100
    assert any(p["spectral_distance"] > 0 for p in result["phonemes"])


def test_mfcc_gain_normalization_and_real_spectral_difference():
    a = worker.mfcc(signal())
    assert worker.dtw_distance(a, a) == pytest.approx(0)
    assert worker.dtw_distance(a, worker.mfcc(signal(gain=0.5))) < 0.01
    assert worker.dtw_distance(a, worker.mfcc(signal(shift=2))) > 0.1


def test_dtw_unequal_short_segments_always_have_a_monotone_path():
    assert worker.dtw_distance(np.zeros((2, 13)), np.zeros((25, 13))) == 0
    assert worker.dtw_distance(np.zeros((25, 13)), np.zeros((2, 13))) == 0


def test_unvoiced_pitch_gaps_are_not_interpolated():
    side = {"chart": {"time_s": [0, 0.01, 0.02, 0.03, 0.04], "semitones": [1, 1, None, 3, 3]}}
    curve = worker._pitch_on_interval(side, 0, 0.04, count=9)
    assert np.isnan(curve[3:6]).all()


def test_single_vowel_and_missing_pitch_exclude_unavailable_dimensions(monkeypatch, aligned):
    original = worker._extract

    def without_pitch(samples, quality):
        side = original(samples, quality)
        side["chart"]["f0_hz"] = [None] * len(side["chart"]["time_s"])
        side["chart"]["semitones"] = [None] * len(side["chart"]["time_s"])
        side["quality"]["valid_frames"] = 0
        return side

    data = wav(signal())
    word = {**WORD, "en": "cat", "phones": ["K", "AE1", "T"]}
    full = worker.analyze_word(data, data, word)
    monkeypatch.setattr(worker, "_extract", without_pitch)
    result = worker.analyze_word(data, data, word)
    assert {c["code"] for c in result["score"]["components"]} == {"duration", "acoustic_similarity"}
    assert result["score"]["status"] == "scored"
    assert sum(c["weight"] for c in result["score"]["components"]) == pytest.approx(1)
    assert full["comparison_key"] != result["comparison_key"]
    assert not result["resynthesis"]["available"]


def test_reference_hash_and_decode_failure_stop_later_stages(aligned):
    data = wav(signal())
    events = []
    with pytest.raises(engine.AudioError, match="摘要不一致"):
        worker.analyze_word(data, data, {**WORD, "reference_sha256": "0" * 64}, events.append)
    assert events[-1][-1]["status"] == "failed"
    assert events[-1][-1]["id"] == "reference.decode"
    assert len(events[-1]) == 4
    events.clear()
    with pytest.raises(engine.AudioError):
        worker.analyze_word(b"invalid", data, WORD, events.append)
    assert [e["id"] for e in events[-1]] == ["word.validate", "audio.decode"]


def test_comparison_keys_bind_reference_stress_and_protocol(monkeypatch, aligned):
    data = wav(signal())
    original = worker.analyze_word(data, data, WORD)
    for word in (
        {**WORD, "reference_id": "other"},
        {**WORD, "phones": ["AE0", "K", "S", "EH1", "S"]},
    ):
        assert worker.analyze_word(data, data, word)["comparison_key"] != original["comparison_key"]
    assert (
        worker.analyze_word(data, wav(signal(gain=0.9)), WORD)["comparison_key"]
        != original["comparison_key"]
    )
    monkeypatch.setitem(worker.ALGORITHM, "version", "future-test")
    assert worker.analyze_word(data, data, WORD)["comparison_key"] != original["comparison_key"]


def test_owned_voice_adapter_rejects_other_recordings_and_returns_real_wav(aligned):
    data = wav(signal())
    result = worker.analyze_word(data, data, WORD)
    output = worker.resynthesize_word(data, result, "pitch")
    assert output.startswith(b"RIFF")
    samples = engine.decode(output)
    assert np.isfinite(samples).all()
    assert (
        abs(len(samples) / 16000 - (result["selection"]["end_s"] - result["selection"]["start_s"]))
        < 0.05
    )
    with pytest.raises(engine.AudioError, match="不一致"):
        worker.resynthesize_word(wav(signal(pitch=160)), result)
    unavailable = copy.deepcopy(result)
    unavailable["score"]["status"] = "unavailable"
    with pytest.raises(engine.AudioError):
        worker.resynthesize_word(data, unavailable)


@pytest.mark.parametrize("phones", [["AE", "K"], ["AE1", "INVALID"], ["K", "S"], ["AE4"]])
def test_bad_phone_metadata_rejected_before_decode(phones):
    with pytest.raises(engine.AudioError):
        worker.analyze_word(b"unused", b"unused", {**WORD, "phones": phones})


def asset_word(name):
    root = Path(__file__).resolve().parents[1] / "speech_service" / "word_assets"
    if not (root / "catalog.json").is_file():
        pytest.skip("Fixed Zira references are not installed")
    items = json.loads((root / "catalog.json").read_text(encoding="utf-8"))["items"]
    item = next(word for word in items if word["en"] == name)
    path = root / "references" / f"{item['reference_id']}.flac"
    if not path.is_file():
        pytest.skip("Fixed Zira reference is not installed")
    return item, path.read_bytes()


@pytest.mark.parametrize("name", ["challenge", "learn", "apple", "education", "through"])
def test_fixed_zira_reference_self_alignment_and_both_resynthesis_modes(name):
    item, data = asset_word(name)
    result = worker.analyze_word(data, data, item)
    assert result["score"]["status"] == "scored"
    assert result["score"]["total"] == 100
    assert len(result["phonemes"]) == len(item["phones"])
    assert any(f["id"] == "word:consolidation" for f in result["findings"])
    advice = fallback_advice(result)
    assert advice.focus == "consolidation"
    assert validate_advice(advice.model_dump_json(), result) == advice
    assert "固定合成示范" in result["score"]["method"]
    assert result["score"]["calibrated_human_grade"] is False
    assert "同词、同参照、同版本" in result["score"]["method"]
    assert result["resynthesis"]["available"]
    for mode in ("pitch", "prosody"):
        output = worker.resynthesize_word(data, result, mode)
        assert output.startswith(b"RIFF")
        assert np.isfinite(engine.decode(output)).all()


@pytest.mark.parametrize(
    "spoken,target",
    [
        ("education", "apple"),
        ("apple", "through"),
        ("learn", "challenge"),
        ("through", "learn"),
        ("challenge", "learn"),
        ("apple", "education"),
    ],
)
def test_different_zira_words_trigger_mismatch_or_incomplete_alignment(spoken, target):
    _, data = asset_word(spoken)
    item, reference = asset_word(target)
    result = worker.analyze_word(data, reference, item)
    assert result["score"]["total"] is None
    assert result["findings"][0]["code"] in {"alignment", "acoustic_similarity"}
    assert result["alignment"]["content_verified"] is False
    assert not result["resynthesis"]["available"]
