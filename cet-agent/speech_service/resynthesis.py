# SPDX-License-Identifier: GPL-3.0-or-later
"""Same-speaker pitch/prosody listening experiments; articulation is not replaced."""

import tempfile
import hashlib
from pathlib import Path

import numpy as np
import parselmouth
from parselmouth.praat import call

from .engine import LOCK, AudioError, decode


def synthesis_skill_version():
    path = (
        Path(__file__).resolve().parents[1]
        / "skill"
        / "english-pronunciation-resynthesis"
        / "SKILL.md"
    )
    text = path.read_text(encoding="utf-8")
    if "safe duration ratios" not in text:
        raise AudioError("重合成规范不完整。")
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def time_map(result, reference):
    current = result["selection"]
    target = reference["selection"]
    duration = current["end_s"] - current["start_s"]
    target_duration = target["end_s"] - target["start_s"]
    units = result.get("syllables") or result["words"]
    target_units = reference.get("syllables") or reference["words"]
    if len(units) != len(target_units):
        raise AudioError("本人与参照的片段数量不同，不能进行时长重合成。")
    points = [(0.0, 0.0)]
    for unit, target_unit in zip(units, target_units):
        for boundary in ("start_s", "end_s"):
            x = float(np.clip(unit[boundary] - current["start_s"], 0, duration))
            y = float(np.clip(target_unit[boundary] - target["start_s"], 0, target_duration))
            if (
                x > points[-1][0] + 0.002
                and y > points[-1][1] + 0.002
                and x < duration - 0.002
                and y < target_duration - 0.002
            ):
                points.append((x, y))
    points.append((duration, target_duration))
    knots = np.asarray(points)
    ratios = np.diff(knots[:, 1]) / np.diff(knots[:, 0])
    if not np.all(np.isfinite(knots)) or not np.all((ratios >= 1 / 3) & (ratios <= 3)):
        raise AudioError("局部时长差超过安全伸缩范围，请选完整发音或先用仅音高模式。")
    return knots, ratios, units, target_units


def synthesize(data: bytes, result: dict, mode: str = "pitch") -> bytes:
    synthesis_skill_version()
    if mode not in {"pitch", "prosody"}:
        raise AudioError("不支持的重合成模式。")
    reference = result.get("reference", {}).get("result")
    if not reference or result["quality"]["octave_jumps"]:
        raise AudioError("请先完成有可用参照且无倍频跳变的分析。")
    if not result["words"] or not reference["words"]:
        raise AudioError("词语定位不足，暂不能生成按词语对应的语调调整试听。")
    if [w["text"] for w in result["words"]] != [w["text"] for w in reference["words"]]:
        raise AudioError("本人与参照的定位文本不同。")
    samples = decode(data)
    selected = result["selection"]
    algorithm = result["algorithm"]
    current_times = np.asarray(result["chart"]["time_s"])
    current_f0 = result["chart"]["f0_hz"]
    reference_times = np.asarray(reference["chart"]["time_s"])
    reference_st = reference["chart"]["semitones"]
    mapping = time_map(result, reference) if mode == "prosody" else None
    points = []
    # Only interpolate adjacent voiced reference frames inside matched words.
    for current_word, target_word in zip(result["words"], reference["words"]):
        duration = current_word["end_s"] - current_word["start_s"]
        target_duration = target_word["end_s"] - target_word["start_s"]
        for index in np.flatnonzero(
            (current_times >= current_word["start_s"]) & (current_times <= current_word["end_s"])
        ):
            if current_f0[index] is None:
                continue
            target_time = (
                target_word["start_s"]
                + (current_times[index] - current_word["start_s"]) / duration * target_duration
            )
            if mapping is not None:
                target_time = reference["selection"]["start_s"] + np.interp(
                    current_times[index] - selected["start_s"], mapping[0][:, 0], mapping[0][:, 1]
                )
            right = int(np.searchsorted(reference_times, target_time))
            hz = current_f0[index]
            if (
                0 < right < len(reference_times)
                and reference_st[right - 1] is not None
                and reference_st[right] is not None
            ):
                value = np.interp(
                    target_time,
                    reference_times[right - 1 : right + 1],
                    reference_st[right - 1 : right + 1],
                )
                hz = float(
                    np.clip(
                        result["features"]["median_f0_hz"] * 2 ** (value / 12),
                        algorithm["pitch_floor"],
                        algorithm["pitch_ceiling"],
                    )
                )
            points.append((float(current_times[index] - selected["start_s"]), hz))
    if len(points) < 6:
        raise AudioError("有效对照点不足，无法生成语调调整试听。")
    with LOCK, tempfile.TemporaryDirectory(prefix="cet-pitch-demo-") as folder:
        sound = parselmouth.Sound(samples, 16000).extract_part(
            selected["start_s"], selected["end_s"], preserve_times=False
        )
        manipulation = call(
            sound, "To Manipulation", 0.01, algorithm["pitch_floor"], algorithm["pitch_ceiling"]
        )
        tier = call(manipulation, "Extract pitch tier")
        call(tier, "Remove points between", sound.xmin, sound.xmax)
        for time_s, hz in sorted(dict(points).items()):
            call(tier, "Add point", time_s, hz)
        call([tier, manipulation], "Replace pitch tier")
        if mapping is not None:
            duration_tier = call(manipulation, "Extract duration tier")
            call(duration_tier, "Remove points between", sound.xmin, sound.xmax)
            knots, ratios, units, target_units = mapping
            for i, ratio in enumerate(ratios):
                left, right = knots[i, 0], knots[i + 1, 0]
                epsilon = min(0.0001, (right - left) / 10)
                call(duration_tier, "Add point", float(left + epsilon), float(ratio))
                call(duration_tier, "Add point", float(right - epsilon), float(ratio))
            call([duration_tier, manipulation], "Replace duration tier")
        altered = call(manipulation, "Get resynthesis (overlap-add)")
        if (
            mapping is not None
            and len(units) >= 2
            and all("energy_dbfs" in u for u in units + target_units)
        ):
            a = np.asarray([u["energy_dbfs"] for u in units])
            b = np.asarray([u["energy_dbfs"] for u in target_units])
            gains = np.clip((b - np.median(b)) - (a - np.median(a)), -6, 6)
            centers = np.asarray(
                [
                    (u["start_s"] + u["end_s"]) / 2 - reference["selection"]["start_s"]
                    for u in target_units
                ]
            )
            samples_out = altered.values[0].copy()
            output_times = np.arange(len(samples_out)) / altered.sampling_frequency
            samples_out *= 10 ** (np.interp(output_times, centers, gains) / 20)
            peak = float(np.max(np.abs(samples_out)))
            if peak > 0.98:
                samples_out *= 0.98 / peak
            altered = parselmouth.Sound(samples_out, altered.sampling_frequency)
        if not np.all(np.isfinite(altered.values)) or not 0.2 <= altered.duration <= 30.1:
            raise AudioError("重合成输出未通过有限值或时长校验。")
        destination = Path(folder) / "pitch-demo.wav"
        altered.save(str(destination), parselmouth.SoundFileFormat.WAV)
        return destination.read_bytes()
