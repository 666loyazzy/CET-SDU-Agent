# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic reference matching for words; alignment supplies timing, not recognition."""

from __future__ import annotations

import hashlib
import json
import math
import re
from importlib.metadata import version as package_version
from itertools import pairwise

import numpy as np
import parselmouth

from backend.word_pronunciation_harness import WordAnalysisHarness, consolidation_finding

from . import engine

VERSION = "word-reference-1.0"
RATE = 16000
ALGORITHM = {
    "version": VERSION,
    "sample_rate": RATE,
    "step_s": 0.01,
    "pitch_floor": 60,
    "pitch_ceiling": 600,
    "pitch": "raw_autocorrelation",
    "parselmouth": parselmouth.__version__,
    "praat": parselmouth.PRAAT_VERSION,
    "alignment": "pocketsphinx-" + package_version("pocketsphinx"),
    "mfcc": {
        "frame_samples": 400,
        "hop_samples": 160,
        "fft_samples": 512,
        "mel_bands": 26,
        "cepstra": 13,
        "c0": False,
        "preemphasis": 0.97,
        "normalization": "shared-pair-coefficient-standardization-floor-3",
        "dtw_band_fraction": 0.25,
        "max_frames": 400,
    },
    "calibration": "engineering_reference_match",
    "mismatch_gates": {
        "global_distance": 1.35,
        "joint_segment_distance": 0.8,
        "relative_alignment_coverage": 0.8,
        "minimum_coverage": 0.65,
        "extreme_phone_duration_ratio": [0.25, 3.5],
    },
}
PHONE_IPA = dict(
    zip(
        [
            "AA",
            "AE",
            "AH",
            "AO",
            "AW",
            "AY",
            "B",
            "CH",
            "D",
            "DH",
            "EH",
            "ER",
            "EY",
            "F",
            "G",
            "HH",
            "IH",
            "IY",
            "JH",
            "K",
            "L",
            "M",
            "N",
            "NG",
            "OW",
            "OY",
            "P",
            "R",
            "S",
            "SH",
            "T",
            "TH",
            "UH",
            "UW",
            "V",
            "W",
            "Y",
            "Z",
            "ZH",
        ],
        [
            "ɑ",
            "æ",
            "ʌ",
            "ɔ",
            "aʊ",
            "aɪ",
            "b",
            "tʃ",
            "d",
            "ð",
            "ɛ",
            "ɝ",
            "eɪ",
            "f",
            "ɡ",
            "h",
            "ɪ",
            "i",
            "dʒ",
            "k",
            "l",
            "m",
            "n",
            "ŋ",
            "oʊ",
            "ɔɪ",
            "p",
            "ɹ",
            "s",
            "ʃ",
            "t",
            "θ",
            "ʊ",
            "u",
            "v",
            "w",
            "j",
            "z",
            "ʒ",
        ],
    )
)
WEIGHTS = {
    "duration": 0.15,
    "syllable_timing": 0.20,
    "relative_energy": 0.15,
    "pitch_contour": 0.15,
    "acoustic_similarity": 0.35,
}
LABELS = {
    "duration": "整体时长",
    "syllable_timing": "音节节奏",
    "relative_energy": "轻重分配",
    "pitch_contour": "音高走势",
    "acoustic_similarity": "声音轮廓",
}
ACTIONS = {
    "duration": "交替听示范和录音，跟随示范节奏读完整单词。",
    "syllable_timing": "慢速听音节衔接，再按示范节奏连读整个单词。",
    "relative_energy": "对照各音节的轻重变化，用舒适音量连读。",
    "pitch_contour": "在舒适音域内模仿示范的音高走势，再自然连读。",
    "acoustic_similarity": "确认当前单词，交替回听后放慢跟读。",
    "phoneme_segment": "交替播放这一段和对应示范，放慢模仿，再连回整个单词。",
}


def _word(value: dict) -> dict:
    if not isinstance(value, dict):
        raise engine.AudioError("缺少单词信息。")
    en = value.get("en", "")
    phones = value.get("phones")
    if (
        not isinstance(en, str)
        or len(en) > 80
        or not re.fullmatch(r"[A-Za-z]+(?:['-][A-Za-z]+)*", en)
    ):
        raise engine.AudioError("请选择一个英文单词。")
    if not isinstance(phones, list) or not 1 <= len(phones) <= 40:
        raise engine.AudioError("当前单词缺少可用音素。")
    for phone in phones:
        if not isinstance(phone, str) or not re.fullmatch(r"[A-Z]+[012]?", phone):
            raise engine.AudioError("单词音素格式无效。")
        base = re.sub(r"\d", "", phone)
        if base not in PHONE_IPA or (base in engine.VOWELS) != phone[-1].isdigit():
            raise engine.AudioError("元音需要包含 CMU 重音标记。")
    if not any(re.sub(r"\d", "", p) in engine.VOWELS for p in phones):
        raise engine.AudioError("当前单词缺少元音信息。")
    for key in ("ipa", "zh", "reference_id"):
        if not isinstance(value.get(key), str) or len(value[key]) > 4000:
            raise engine.AudioError("单词信息不完整。")
    if not value["reference_id"]:
        raise engine.AudioError("缺少固定示范标识。")
    result = {key: value[key] for key in ("en", "ipa", "phones", "zh", "reference_id")}
    result["en"] = en.lower()
    result["phones"] = list(phones)
    digest = value.get("reference_sha256") or value.get("reference_hash")
    if digest is not None:
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise engine.AudioError("示范音频摘要格式无效。")
        result["reference_sha256"] = digest.lower()
    return result


def _frames(samples, size=400, hop=160):
    values = np.asarray(samples, dtype=float)
    if len(values) < size:
        values = np.pad(values, (0, size - len(values)))
    return np.lib.stride_tricks.sliding_window_view(values, size)[::hop]


def inspect_quality(samples: np.ndarray) -> dict:
    if samples.ndim != 1 or not len(samples) or not np.all(np.isfinite(samples)):
        raise engine.AudioError("录音采样无效。")
    frames = _frames(samples)
    levels = np.sqrt(np.mean(frames**2, axis=1))
    rms = float(np.sqrt(np.mean(samples**2)))
    clipping = float(np.mean(np.abs(samples) >= 0.995))
    active = np.flatnonzero(levels >= max(0.003, float(np.max(levels)) * 0.04))
    first = max(0, int(active[0] * 160 - 320)) if len(active) else 0
    last = min(len(samples), int(active[-1] * 160 + 720)) if len(active) else len(samples)
    power = np.abs(np.fft.rfft(frames * np.hanning(400), n=512)) ** 2
    power[:, :2] = 0
    sums = np.maximum(power.sum(axis=1), 1e-12)
    # Narrowband sine-like signals concentrate almost all power in a small FFT neighborhood.
    neighborhood = np.lib.stride_tricks.sliding_window_view(power, 5, axis=1).sum(axis=2)
    concentration = np.max(neighborhood, axis=1) / sums
    flatness = np.exp(np.mean(np.log(np.maximum(power[:, 2:], 1e-12)), axis=1)) / np.maximum(
        np.mean(power[:, 2:], axis=1), 1e-12
    )
    tone_fraction = float(np.mean(concentration[active] > 0.93)) if len(active) else 0.0
    flat = float(np.median(flatness[active])) if len(active) else 0.0
    issues = []
    if rms < 0.003 or not len(active):
        issues.append("录音接近静音，请确认麦克风后重新跟读。")
    if clipping > 0.01:
        issues.append("录音削波较多，请降低输入音量后重录。")
    if tone_fraction > 0.8:
        issues.append("录音以单一窄带音为主，请录制完整单词。")
    if flat > 0.5:
        issues.append("录音以宽带噪声为主，请在安静环境重新跟读。")
    if last / RATE - first / RATE > 8:
        issues.append("请只录制当前单词，再停止录音。")
    return {
        "usable": not issues,
        "rms_dbfs": round(20 * math.log10(max(rms, 1e-6)), 3),
        "clipped_fraction": round(clipping, 6),
        "tone_fraction": round(tone_fraction, 4),
        "spectral_flatness": round(flat, 4),
        "warnings": issues,
        "active_start_s": first / RATE,
        "active_end_s": last / RATE,
        "content_status": "unverified",
        "valid_frames": 0,
        "total_frames": 0,
        "octave_jumps": 0,
    }


def _extract(samples, quality):
    pitch = parselmouth.Sound(samples, RATE).to_pitch_ac(
        time_step=0.01, pitch_floor=60, pitch_ceiling=600
    )
    times, hz = pitch.xs(), pitch.selected_array["frequency"].copy()
    voiced = hz > 0
    center = float(np.median(hz[voiced])) if voiced.any() else None
    st = np.full(len(hz), np.nan)
    if center:
        st[voiced] = 12 * np.log2(hz[voiced] / center)
    jumps = int(np.sum(voiced[1:] & voiced[:-1] & (np.abs(np.diff(st)) >= 11)))
    quality.update(valid_frames=int(voiced.sum()), total_frames=len(hz), octave_jumps=jumps)

    def energy(first, last):
        section = samples[max(0, int(first * RATE)) : min(len(samples), int(last * RATE))]
        return round(
            20 * math.log10(max(float(np.sqrt(np.mean(section**2))) if len(section) else 0, 1e-6)),
            3,
        )

    width = max(1, math.ceil(len(samples) / 400))
    chart = {
        "time_s": times.round(5).tolist(),
        "f0_hz": [round(float(v), 3) if v > 0 else None for v in hz],
        "semitones": [round(float(v), 4) if np.isfinite(v) else None for v in st],
        "energy_dbfs": [energy(t - 0.0125, t + 0.0125) for t in times],
        "waveform": [
            [
                round(i / RATE, 5),
                round(float(np.min(samples[i : i + width])), 6),
                round(float(np.max(samples[i : i + width])), 6),
            ]
            for i in range(0, len(samples), width)
        ],
    }
    return {
        "duration_s": round(len(samples) / RATE, 5),
        "quality": quality,
        "chart": chart,
        "features": {"median_f0_hz": round(center, 3) if center else None},
        "algorithm": dict(ALGORITHM),
        "words": [],
        "syllables": [],
        "selection": {"start_s": quality["active_start_s"], "end_s": quality["active_end_s"]},
        "alignment": {
            "status": "unavailable",
            "method": "forced_text_timing",
            "content_verified": False,
        },
    }


def _locate(samples, side, word):
    if not side["quality"]["usable"]:
        side["alignment"]["status"] = "blocked"
        return
    selection = side["selection"]
    first, last = selection["start_s"], selection["end_s"]
    expected = [re.sub(r"\d", "", p) for p in word["phones"]]
    exercise = {
        "id": "word" + hashlib.sha256(word["en"].encode()).hexdigest()[:12],
        "text": word["en"].replace("-", "").replace("'", ""),
        "kind": "word_stress",
        "pronunciation": " ".join(expected),
    }
    try:
        located = engine.align(samples[int(first * RATE) : int(last * RATE)], exercise, first)
    except (engine.AlignmentError, RuntimeError, ValueError):
        return
    if len(located) != 1:
        return
    phones = located[0].get("phones", [])
    if [re.sub(r"\d", "", p["phone"]) for p in phones] != expected:
        return
    previous = -1.0
    for phone in phones:
        a, b = phone["start_s"], phone["end_s"]
        if (
            not all(math.isfinite(t) for t in (a, b))
            or b - a < 0.015
            or a < first - 0.011
            or b > last + 0.02
            or a < previous - 0.011
        ):
            return
        previous = b
    located[0]["text"] = word["en"]
    side["words"] = located
    side["alignment"]["status"] = "aligned"
    side["selection"] = {"start_s": first, "end_s": last}
    for index, phone in enumerate(phones):
        section = samples[max(0, int(phone["start_s"] * RATE)) : int(phone["end_s"] * RATE)]
        phone["energy_dbfs"] = round(
            20 * math.log10(max(float(np.sqrt(np.mean(section**2))) if len(section) else 0, 1e-6)),
            3,
        )
        phone["duration_s"] = round(phone["end_s"] - phone["start_s"], 4)
        if expected[index] in engine.VOWELS:
            side["syllables"].append(
                {**phone, "label": word["phones"][index], "stress": int(word["phones"][index][-1])}
            )


def mfcc(samples: np.ndarray) -> np.ndarray:
    """26 mel bands, orthonormal DCT-II c1..c13; no new DSP dependency."""
    emphasized = np.append(samples[0], samples[1:] - 0.97 * samples[:-1])
    frames = _frames(emphasized) * np.hamming(400)
    power = np.abs(np.fft.rfft(frames, n=512)) ** 2 / 512
    hz = np.linspace(0, RATE / 2, power.shape[1])
    mel_edges = np.linspace(2595 * np.log10(1 + 80 / 700), 2595 * np.log10(1 + 7600 / 700), 28)
    edges = 700 * (10 ** (mel_edges / 2595) - 1)
    filters = np.maximum(
        0,
        np.minimum(
            (hz[None, :] - edges[:-2, None]) / (edges[1:-1] - edges[:-2])[:, None],
            (edges[2:, None] - hz[None, :]) / (edges[2:] - edges[1:-1])[:, None],
        ),
    )
    log_mel = np.log(np.maximum(power @ filters.T, 1e-12))
    dct = np.sqrt(2 / 26) * np.cos(
        np.pi / 26 * (np.arange(26)[None, :] + 0.5) * np.arange(1, 14)[:, None]
    )
    return log_mel @ dct.T


def dtw_distance(current: np.ndarray, reference: np.ndarray) -> float:
    """Mean RMS coefficient distance along a bounded, monotone DTW path."""
    if min(len(current), len(reference)) < 2:
        raise ValueError("Insufficient acoustic frames")
    if len(current) > 400:
        current = current[np.linspace(0, len(current) - 1, 400).astype(int)]
    if len(reference) > 400:
        reference = reference[np.linspace(0, len(reference) - 1, 400).astype(int)]
    pooled = np.concatenate((current, reference))
    center, scale = pooled.mean(axis=0), np.maximum(pooled.std(axis=0), 3.0)
    a, b = (current - center) / scale, (reference - center) / scale
    n, m = len(a), len(b)
    costs = np.sqrt(np.mean((a[:, None, :] - b[None, :, :]) ** 2, axis=2))
    accum = np.full((n + 1, m + 1), np.inf)
    lengths = np.zeros((n + 1, m + 1), dtype=int)
    accum[0, 0] = 0
    for i in range(1, n + 1):
        band = max(2, abs(n - m), int(max(n, m) * 0.25))
        for j in range(max(1, i - band), min(m, i + band) + 1):
            choices = [(i - 1, j - 1), (i - 1, j), (i, j - 1)]
            x, y = min(choices, key=lambda point: accum[point])
            accum[i, j] = accum[x, y] + costs[i - 1, j - 1]
            lengths[i, j] = lengths[x, y] + 1
    distance = float(accum[n, m] / max(lengths[n, m], 1))
    if not math.isfinite(distance):
        raise ValueError("No finite acoustic path")
    return distance


def _pitch_on_interval(side, start, end, count=21):
    times = np.asarray(side["chart"]["time_s"])
    values = np.asarray([np.nan if v is None else v for v in side["chart"]["semitones"]])
    target = np.linspace(start, end, count)
    output = np.full(count, np.nan)
    for i in range(len(times) - 1):
        if np.isfinite(values[i : i + 2]).all() and times[i + 1] - times[i] <= 0.015:
            mask = (target >= times[i]) & (target <= times[i + 1])
            output[mask] = np.interp(target[mask], times[i : i + 2], values[i : i + 2])
    return output


def _compare(samples, reference_samples, current, reference, word):
    components, phonemes, findings = [], [], []
    a_word, b_word = current["words"][0], reference["words"][0]

    def add(code, error, scale, detail):
        value = round(float(np.clip(100 * math.exp(-error / scale), 0, 100)), 1)
        components.append(
            {
                "code": code,
                "label": LABELS[code],
                "value": value,
                "weight": WEIGHTS[code],
                "detail": detail,
            }
        )
        findings.append(
            {
                "id": "word:" + code,
                "code": code,
                "label": LABELS[code],
                "evidence": detail,
                "action": ACTIONS[code],
                "start_s": a_word["start_s"],
                "end_s": a_word["end_s"],
                "priority": round(100 - value, 1),
            }
        )

    duration_a = a_word["end_s"] - a_word["start_s"]
    duration_b = b_word["end_s"] - b_word["start_s"]
    ratio = duration_a / duration_b
    add(
        "duration",
        abs(math.log(ratio)),
        0.7,
        f"发音片段 {duration_a:.2f} 秒，示范 {duration_b:.2f} 秒，时长比 {ratio:.2f}。",
    )
    acoustic = []
    a_phones, b_phones = a_word["phones"], b_word["phones"]
    for index, (a, b, expected) in enumerate(zip(a_phones, b_phones, word["phones"])):
        x = samples[max(0, int(a["start_s"] * RATE)) : int(a["end_s"] * RATE)]
        y = reference_samples[max(0, int(b["start_s"] * RATE)) : int(b["end_s"] * RATE)]
        distance = dtw_distance(mfcc(x), mfcc(y)) if min(len(x), len(y)) >= 560 else None
        duration_ratio = a["duration_s"] / b["duration_s"]
        base = re.sub(r"\d", "", expected)
        ipa = "ə" if expected == "AH0" else "ɚ" if expected == "ER0" else PHONE_IPA[base]
        state = (
            "unavailable"
            if distance is None
            else ("adjust" if distance > 0.85 or not 0.65 <= duration_ratio <= 1.55 else "close")
        )
        phonemes.append(
            {
                "phone": expected,
                "ipa": ipa,
                "start_s": a["start_s"],
                "end_s": a["end_s"],
                "reference_start_s": b["start_s"],
                "reference_end_s": b["end_s"],
                "duration_ratio": round(duration_ratio, 4),
                "spectral_distance": round(distance, 4) if distance is not None else None,
                "status": state,
                "action": ACTIONS["phoneme_segment"],
            }
        )
        if distance is not None:
            acoustic.append(distance)
            if state == "adjust":
                findings.append(
                    {
                        "id": f"phone:{index}",
                        "code": "phoneme_segment",
                        "label": f"/{ipa}/ 片段对照",
                        "start_s": a["start_s"],
                        "end_s": a["end_s"],
                        "reference_start_s": b["start_s"],
                        "reference_end_s": b["end_s"],
                        "evidence": f"对应片段的时长比 {duration_ratio:.2f}，频谱距离 {distance:.2f}。",
                        "action": ACTIONS["phoneme_segment"],
                        "priority": round(
                            min(95, 25 + 35 * distance + 20 * abs(math.log(duration_ratio))), 1
                        ),
                    }
                )
    vowels_a, vowels_b = current["syllables"], reference["syllables"]
    if len(vowels_a) >= 2 and len(vowels_a) == len(vowels_b):
        a = np.asarray([p["duration_s"] for p in vowels_a])
        b = np.asarray([p["duration_s"] for p in vowels_b])
        delta = float(np.mean(np.abs(a / a.sum() - b / b.sum())))
        add("syllable_timing", delta, 0.20, f"元音核相对时长的平均差 {delta:.3f}。")
        a = np.asarray([p["energy_dbfs"] for p in vowels_a])
        b = np.asarray([p["energy_dbfs"] for p in vowels_b])
        delta = float(np.mean(np.abs((a - np.median(a)) - (b - np.median(b)))))
        add("relative_energy", delta, 6.0, f"音节相对能量的平均差 {delta:.2f} dB。")
    pitch_errors = []
    if not current["quality"]["octave_jumps"] and not reference["quality"]["octave_jumps"]:
        for a, b in zip(vowels_a, vowels_b):
            x = _pitch_on_interval(current, a["start_s"], a["end_s"])
            y = _pitch_on_interval(reference, b["start_s"], b["end_s"])
            mask = np.isfinite(x) & np.isfinite(y)
            if mask.sum() >= 8:
                pitch_errors.extend(np.abs(x[mask] - y[mask]).tolist())
    if len(pitch_errors) >= 8:
        delta = float(np.mean(pitch_errors))
        add("pitch_contour", delta, 4.0, f"相对音高走势的平均差 {delta:.2f} 半音。")
    x = samples[int(a_word["start_s"] * RATE) : int(a_word["end_s"] * RATE)]
    y = reference_samples[int(b_word["start_s"] * RATE) : int(b_word["end_s"] * RATE)]
    distance = dtw_distance(mfcc(x), mfcc(y))
    add("acoustic_similarity", distance, 1.4, f"归一化 MFCC 对齐距离 {distance:.3f}。")
    coverage_a = duration_a / (current["selection"]["end_s"] - current["selection"]["start_s"])
    coverage_b = duration_b / (reference["selection"]["end_s"] - reference["selection"]["start_s"])
    current["alignment"]["coverage"] = round(coverage_a, 4)
    reference["alignment"]["coverage"] = round(coverage_b, 4)
    severe_compression = sum(not 0.25 <= p["duration_ratio"] <= 3.5 for p in phonemes)
    concern = (
        distance > 1.35
        or not 0.33 <= ratio <= 3
        or coverage_a < min(0.65, 0.8 * coverage_b)
        or severe_compression >= 2
        or (distance > 0.8 and acoustic and float(np.median(acoustic)) > 0.8)
    )
    return components, phonemes, findings, concern


def _chart_validate(side):
    chart = side["chart"]
    times = chart["time_s"]
    if (
        not times
        or any(not math.isfinite(v) for v in times)
        or any(b <= a for a, b in pairwise(times))
    ):
        raise engine.AudioError("图表时间无效。")
    for key in ("f0_hz", "semitones", "energy_dbfs"):
        if len(chart[key]) != len(times) or any(
            v is not None and not math.isfinite(v) for v in chart[key]
        ):
            raise engine.AudioError("图表数据无效。")
    if any(v is not None and v <= 0 for v in chart["f0_hz"]):
        raise engine.AudioError("音高数据无效。")
    if any(
        not all(math.isfinite(v) for v in row) or not -1 <= row[1] <= row[2] <= 1
        for row in chart["waveform"]
    ):
        raise engine.AudioError("波形数据无效。")


def analyze_word(data: bytes, reference_data: bytes, word: dict, on_trace=None) -> dict:
    harness = WordAnalysisHarness(on_trace)
    expected = harness.run("word.validate", lambda: _word(word))
    samples = harness.run("audio.decode", lambda: engine.decode(data))
    quality = harness.run("audio.quality", lambda: inspect_quality(samples))
    reference_digest = hashlib.sha256(reference_data).hexdigest() if reference_data else None

    def reference_decode():
        if expected.get("reference_sha256") and expected["reference_sha256"] != reference_digest:
            raise engine.AudioError("示范音频与单词参照摘要不一致。")
        return engine.decode(reference_data)

    if reference_data:
        reference_samples = harness.run("reference.decode", reference_decode)
        reference_quality = harness.run(
            "reference.quality", lambda: inspect_quality(reference_samples)
        )
    else:
        reference_samples = reference_quality = None
        harness.skip("reference.decode", "示范音频暂不可用")
        harness.skip("reference.quality", "等待示范音频")

    def extract():
        with engine.LOCK:
            current = _extract(samples, quality)
            reference = (
                _extract(reference_samples, reference_quality)
                if reference_samples is not None
                else None
            )
        return current, reference

    current, reference = harness.run("praat.extract", extract)

    def align_both():
        with engine.LOCK:
            _locate(samples, current, expected)
            if reference is not None:
                _locate(reference_samples, reference, expected)

    harness.run("text.align", align_both)
    reason, gate = "", ""
    if not quality["usable"]:
        gate, reason = "recording_quality", " ".join(quality["warnings"])
    elif reference is None or not reference["quality"]["usable"]:
        gate, reason = "reference", "请重新准备当前单词的清晰示范音频。"
    elif (
        current["alignment"]["status"] != "aligned" or reference["alignment"]["status"] != "aligned"
    ):
        gate, reason = "alignment", "片段定位不足，请确认当前单词并完整跟读。"
    components, phonemes, findings, concern = [], [], [], False
    if not gate:
        components, phonemes, findings, concern = harness.run(
            "word.compare",
            lambda: _compare(samples, reference_samples, current, reference, expected),
        )
        if concern:
            quality["content_status"] = "mismatch_concern"
            gate, reason = "acoustic_similarity", "录音与示范差异较大，请确认当前单词后重新跟读。"
            quality["warnings"].append(reason)
    else:
        harness.skip("word.compare", reason)
    if gate:
        findings = [
            {
                "id": "gate:" + gate,
                "code": gate,
                "label": {
                    "recording_quality": "录音检查",
                    "reference": "示范音频",
                    "alignment": "片段定位",
                    "acoustic_similarity": "录音对照",
                }[gate],
                "evidence": reason,
                "action": reason,
                "start_s": 0.0,
                "end_s": current["duration_s"],
                "priority": 100,
            }
        ]

    def score():
        key_input = {
            "word": expected["en"],
            "phones": expected["phones"],
            "reference_id": expected["reference_id"],
            "reference_sha256": reference_digest,
            "algorithm": ALGORITHM,
            "assessment_skill": harness.skill_version,
            "dimensions": [c["code"] for c in components],
        }
        key = hashlib.sha256(json.dumps(key_input, sort_keys=True).encode()).hexdigest()
        weight = sum(c["weight"] for c in components)
        for component in components:
            component["weight"] = component["weight"] / weight
        return {
            "version": VERSION,
            "total": None
            if gate or not components
            else round(sum(c["value"] * c["weight"] for c in components), 1),
            "status": "unavailable" if gate or not components else "scored",
            "label": "单词跟读分",
            "components": components,
            "scale_max": 100,
            "comparison_key": key,
            "reason": reason,
            "kind": "reference_match",
            "calibrated_human_grade": False,
            "method": (
                "单词跟读分衡量本次录音与固定合成示范的声学匹配程度。"
                "整体时长、音节相对时序、相对能量、音高走势与归一化 MFCC/DTW 距离"
                "分别转换为匹配分，再按可用维度重新归一化权重汇总。"
                "音素定位帮助回听对应片段，分数适用于同词、同参照、同版本的复练比较。"
            ),
        }

    result_score = harness.run("word.score", score)
    positive = consolidation_finding(
        {**current, "score": result_score, "phonemes": phonemes, "findings": findings}
    )
    if positive is not None:
        findings.append(positive)

    def validate_charts():
        _chart_validate(current)
        if reference is not None:
            _chart_validate(reference)

    harness.run("chart.validate", validate_charts)
    harness.complete()
    return {
        **current,
        "version": VERSION,
        "word": expected,
        "expected": expected.copy(),
        "audio_sha256": hashlib.sha256(data).hexdigest(),
        "phonemes": phonemes,
        "score": result_score,
        "findings": findings,
        "reference": {
            "id": expected["reference_id"],
            "sha256": reference_digest,
            "label": "固定合成示范",
            "result": reference,
        },
        "comparison_key": result_score["comparison_key"],
        "trace": harness.trace,
        "resynthesis": {
            "label": "原声韵律练习",
            "modes": ["pitch", "prosody"],
            "available": bool(
                result_score["status"] == "scored"
                and quality["valid_frames"] >= 6
                and not quality["octave_jumps"]
                and reference
                and reference["quality"]["valid_frames"] >= 6
                and not reference["quality"]["octave_jumps"]
            ),
        },
    }


def resynthesize_word(data: bytes, result: dict, mode: str = "prosody") -> bytes:
    """WAV from the supplied learner voice, adapted to existing pitch/prosody synthesis."""
    from .resynthesis import synthesize

    if result.get("audio_sha256") != hashlib.sha256(data).hexdigest():
        raise engine.AudioError("录音与分析结果不一致，请重新分析。")
    if (
        not result.get("resynthesis", {}).get("available")
        or result.get("score", {}).get("status") != "scored"
    ):
        raise engine.AudioError("请先完成有效的单词录音对照。")
    return synthesize(data, result, mode)
