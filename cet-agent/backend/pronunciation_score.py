"""Versioned reference-prosody grades. No text-model or phoneme-accuracy scores."""

from __future__ import annotations

import hashlib
import math
from statistics import mean, median

from backend.speaking_visuals import bins, finite
from speech_service.catalog import BY_ID

VERSION = "reference-prosody-1.1"
WEIGHTS = {
    "word_stress": {
        "target": 0.30,
        "contour": 0.15,
        "direction": 0.05,
        "energy": 0.25,
        "timing": 0.25,
    },
    "sentence_stress": {
        "target": 0.25,
        "contour": 0.25,
        "direction": 0.05,
        "energy": 0.25,
        "timing": 0.20,
    },
    "intonation": {
        "target": 0.25,
        "contour": 0.45,
        "direction": 0.20,
        "energy": 0.02,
        "timing": 0.08,
    },
    "rhythm": {"target": 0.25, "contour": 0.10, "direction": 0.05, "energy": 0.15, "timing": 0.45},
}
LABELS = {
    "target": "专项目标",
    "contour": "音高轮廓",
    "direction": "升降走势",
    "energy": "相对轻重",
    "timing": "时长与节奏",
}


def evaluate(result: dict) -> dict:
    exercise = BY_ID.get(result.get("exercise_id"), {})
    kind = exercise.get("kind", "intonation")
    reference = result.get("reference", {}).get("result")
    score = {
        "version": VERSION,
        "label": "韵律训练参考分",
        "total": None,
        "scale_max": 100,
        "status": "unavailable",
        "reason": "请选择同题、同参数的标准跟读示范或个人参照。",
        "reference_label": result.get("reference", {}).get("label", "无参照"),
        "components": [],
        "weights": WEIGHTS[kind],
        "comparison_key": hashlib.sha256(
            (str(result.get("comparison_key", "")) + VERSION).encode()
        ).hexdigest()[:20],
        "scope": "当前专项规则与参照韵律的工程参考分；不是 CET/IELTS 成绩或音素准确率。",
        "unassessed": ["音素准确率", "漏读与完整度"],
        "method": "各分项按公开工程规则计算；按本题权重汇总可用分项，不由大模型打分。",
    }
    if not reference:
        return score
    if not result.get("words") or not reference.get("words"):
        score["reason"] = "词语定位不足，保留图表但暂不评分。"
        return score
    if result.get("algorithm") != reference.get("algorithm") or result.get(
        "exercise_id"
    ) != reference.get("exercise_id"):
        score["reason"] = "参照题目或提取参数不同，请统一条件。"
        return score
    for data in (result, reference):
        quality = data.get("quality", {})
        if quality.get("octave_jumps") or quality.get("clipped_fraction", 0) > 0.01:
            score["reason"] = "音高跳变或录音削波影响可靠性，调整录音或音高范围后复测。"
            return score
    if any(metric.get("state") == "uncertain" for metric in result.get("metrics", [])):
        score["reason"] = "本题关键测量不足，专项判断暂缓，不能据此给出总分。"
        return score
    current_bins, target_bins = bins(result), bins(reference)
    pairs = [(a, b) for a, b in zip(current_bins, target_bins) if a is not None and b is not None]
    values = {key: None for key in LABELS}
    details = {}
    state_scores = {"matched": 100.0, "close": 75.0, "adjust": 35.0}
    states = [m.get("state") for m in result.get("metrics", [])]
    if states and all(state in state_scores for state in states):
        values["target"] = mean(state_scores[state] for state in states)
        details["target"] = (
            "专项规则：符合目标为 100，接近为 75，建议调整为 35；未知则不计分。这是工程反馈映射，未校准为人工发音准确率。"
        )
    if len(pairs) >= 6:
        error = mean(abs(a - b) for a, b in pairs)
        values["contour"] = 100 * math.exp(-error / 3)
        details["contour"] = (
            f"双方共有 {len(pairs)} 个时间格，平均绝对差 {error:.2f} 半音；100×exp(−差值/3)。"
        )
    sections = []
    for i in range(5):
        section = [
            (a, b)
            for a, b in zip(current_bins[i * 12 : (i + 1) * 12], target_bins[i * 12 : (i + 1) * 12])
            if a is not None and b is not None
        ]
        sections.append(
            (median(a for a, _ in section), median(b for _, b in section))
            if len(section) >= 2
            else None
        )
    directions = []
    for before, after in zip(sections, sections[1:]):
        if before is None or after is None:
            continue
        observed, expected = after[0] - before[0], after[1] - before[1]
        directions.append(
            max(0, 1 - abs(observed) / 2)
            if abs(expected) < 0.5
            else min(1, max(0, observed * math.copysign(1, expected) / abs(expected)))
        )
    if directions:
        values["direction"] = 100 * mean(directions)
        details["direction"] = "按五段有效音高的相邻变化比较升降；目标近似平坦时惩罚不必要的起伏。"
    current_units = result.get("syllables", []) if kind == "word_stress" else result["words"]
    target_units = reference.get("syllables", []) if kind == "word_stress" else reference["words"]
    if len(current_units) == len(target_units) and len(current_units) >= 2:
        energy_a = [u.get("energy_dbfs") for u in current_units]
        energy_b = [u.get("energy_dbfs") for u in target_units]
        if all(finite(v) for v in energy_a + energy_b):
            center_a, center_b = median(energy_a), median(energy_b)
            error = mean(abs((a - center_a) - (b - center_b)) for a, b in zip(energy_a, energy_b))
            values["energy"] = 100 * math.exp(-error / 6)
            details["energy"] = (
                f"去除整体录音增益后，元音核或词语的相对 RMS 差 {error:.2f} dB；100×exp(−差值/6)。"
            )
        durations = []
        for a, b in zip(current_units, target_units):
            durations.append(
                abs(
                    math.log(
                        max(a["end_s"] - a["start_s"], 0.01) / max(b["end_s"] - b["start_s"], 0.01)
                    )
                )
            )
        if kind == "rhythm":
            for units_a, units_b in zip(
                zip(current_units, current_units[1:]), zip(target_units, target_units[1:])
            ):
                gap_a = max(0, units_a[1]["start_s"] - units_a[0]["end_s"])
                gap_b = max(0, units_b[1]["start_s"] - units_b[0]["end_s"])
                durations.append(abs(math.log((gap_a + 0.04) / (gap_b + 0.04))))
        values["timing"] = 100 * math.exp(-mean(durations))
        details["timing"] = (
            "比较元音核/词语的真实时长比；节奏题另外比较相邻词间隔。100×exp(−平均绝对对数时长比)。"
        )
    available = {key: value for key, value in values.items() if value is not None}
    coverage = sum(WEIGHTS[kind][key] for key in available)
    required = ("target", "contour") if kind == "intonation" else ("target", "energy", "timing")
    for key, value in values.items():
        score["components"].append(
            {
                "code": key,
                "label": LABELS[key],
                "value": round(value, 1) if value is not None else None,
                "weight": WEIGHTS[kind][key],
                "detail": details.get(key, "共同有效数据不足，未计算此项。"),
            }
        )
    if coverage < 0.5 or any(key not in available for key in required):
        score["reason"] = "关键分项或可用权重不足；缺失项保持空白，不补成零分或满分。"
        return score
    score.update(
        total=round(
            sum(WEIGHTS[kind][key] * value for key, value in available.items()) / coverage, 1
        ),
        status="scored",
        reason="",
    )
    return score
