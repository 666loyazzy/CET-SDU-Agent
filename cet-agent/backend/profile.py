"""Backwards-compatible views of the same evidence used for recommendations."""

from collections import defaultdict
from datetime import UTC, datetime

from backend.progress.evidence import CAUSES, VERSION, collect_facts, utc
from backend.progress.insights import enough_objective_evidence
from backend.vocab.ebbinghaus import study_start


async def build_profile(session, level, days, *, now=None, owner_id=None):
    now = utc(now or datetime.now(UTC))
    vocabulary = {}
    facts = await collect_facts(
        session, level, days, now=now, owner_id=owner_id, vocabulary_summary=vocabulary
    )
    counts = {
        module: {"first": 0, "repeated": 0, "assisted": 0, "unknown_condition": 0}
        for module in ("reading", "listening")
    }
    observations = defaultdict(list)
    buckets = {}
    writing_count = 0

    def add(fact, key, label, score):
        module, source, scene = fact["module"], fact["source"], fact["scene"]
        bucket = buckets.setdefault(
            (module, key, source, scene),
            {
                "module": module,
                "key": key,
                "label": label,
                "source": source,
                "scene": scene,
                "correct": 0,
                "total": 0,
                "attempts": set(),
                "evidence_ids": set(),
                "materials": set(),
            },
        )
        bucket["correct"] += score["correct"]
        bucket["total"] += score["total"]
        bucket["attempts"].add(fact.get("session_id", fact["id"]))
        bucket["evidence_ids"].add(fact["attempt_id"])
        bucket["materials"].update(score["material_ids"])

    for fact in facts:
        module, kind = fact["module"], fact["kind"]
        if module == "writing":
            writing_count += 1
        if module in counts:
            alias = {"repeat": "repeated", "unknown": "unknown_condition", "activity": "ungraded"}
            counter = alias.get(kind, kind)
            counts[module][counter] = counts[module].get(counter, 0) + 1
            if kind == "first":
                add(fact, "overall", "阅读" if module == "reading" else "听力", fact)
                add(fact, "type:" + fact["activity"], fact["activity"], fact)
                for tag, score in fact["skill_counts"].items():
                    add(fact, "tag:" + tag, tag, score)
        if kind in ("first", "assessment") or module == "writing":
            for signal in fact.get("signals", []):
                observations[module, signal].append(fact["attempt_id"])

    performances = []
    for _, bucket in sorted(buckets.items()):
        materials = len(bucket["materials"])
        bucket.update(
            attempts=len(bucket["attempts"]),
            evidence_ids=sorted(bucket["evidence_ids"]),
            materials=materials,
            accuracy=round(bucket["correct"] / bucket["total"], 4),
            status="observed" if enough_objective_evidence(bucket["total"],materials) else "limited",
        )
        performances.append(bucket)
    notes = []
    for (module, key), ids in sorted(observations.items()):
        writing = module == "writing"
        notes.append(
            {
                "module": module,
                "label": CAUSES[module][key],
                "count": len(ids),
                "evidence_ids": sorted(ids),
                "kind": "review_candidate" if writing else "diagnosis",
                "note": "作文评审建议待核对，不计为确定错误。"
                if writing
                else "单次诊断线索，包含重复作答影响，不代表确定错因或长期薄弱项。",
            }
        )
    return {
        "version": 2,
        "policy_version": VERSION,
        "level": level,
        "days": days,
        "as_of": now.isoformat(),
        "since": study_start(now, days).isoformat(),
        "attempt_counts": counts,
        "performances": performances,
        "observations": notes,
        "writing_count": writing_count,
        "vocabulary": vocabulary,
        "note": "仅计可评分且符合条件的新题首答。听力未看稿不等于只播放一次。真题与生成题、专项与模考分开，"
        "少于3份材料或10题标为证据有限。口语轮数、手动认识不计能力。",
    }
