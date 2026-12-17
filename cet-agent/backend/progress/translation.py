"""Translation evidence. Link a provider result to one existing submission, never a second activity."""

import json
from collections import Counter, defaultdict

from sqlalchemy import update

from backend.db.models import LearningEvent

MODES = {"term": "热词积累", "sentence": "逐句训练", "passage": "段落实战", "tree": "全文思维树"}
DIMENSIONS = {
    "meaning": ("信息", 6),
    "vocabulary": ("用词", 3),
    "grammar": ("语法", 3),
    "flow": ("衔接", 3),
}
PRACTICE = {
    "漏译": ("sentence", "逐句核对主语、数量和时间，避免漏掉信息。"),
    "误译": ("sentence", "先写出每句的核心意思，再核对逻辑关系。"),
    "语法": ("sentence", "先找主谓，再检查时态和从句连接。"),
    "用词": ("term", "先回忆热词，再放回例句核对搭配。"),
}


async def attach_grade(session, browser, req, feedback, fingerprint):
    from backend.api.profile import get_settings

    if not (await get_settings(session))["settings"]["tracking"]:
        return False
    event = await session.get(LearningEvent, (browser, "e:" + req.event_id))
    if (
        not event
        or event.module != "translation"
        or event.level != req.level
        or event.action not in ("complete", "review")
    ):
        return False
    original = event.data_json
    data = json.loads(original)
    if data.get("mode") != req.mode or not data.get("material_id"):
        return False
    grade = {
        "key": fingerprint,
        "issues": sorted({c.kind for c in feedback.changes if c.kind in PRACTICE}),
    }
    if req.mode == "passage":
        grade["scores"] = {name: getattr(feedback, name) for name in DIMENSIONS}
    if "grade" in data:
        return data["grade"] == grade
    # Compare-and-set so a delayed response cannot restore cleared records or replace a grade.
    result = await session.execute(
        update(LearningEvent)
        .where(
            LearningEvent.owner_id == browser,
            LearningEvent.event_id == event.event_id,
            LearningEvent.data_json == original,
        )
        .values(data_json=json.dumps({**data, "grade": grade}, ensure_ascii=False, sort_keys=True))
    )
    await session.commit()
    return bool(result.rowcount)


def identify_repeats(rows):
    """Process newest-first storage in chronological order, before applying the date window."""
    seen = set()
    for row in reversed(rows):
        d = row["data"]
        if (
            row["module"] != "translation"
            or d.get("mode") not in MODES
            or (row["action"] not in ("complete", "review") and not (d.get("mode") == "tree" and row["action"] == "hint"))
        ):
            continue
        if d["mode"] == "tree" and d.get("material_id") is not None:
            seen.add(("passage", str(d["material_id"]), 0))
            continue
        keys = set()
        if d.get("material_id") is not None:
            keys.add((d["mode"], str(d["material_id"]), d.get("index", 0)))
        if d.get("grade"):
            keys.add((d["mode"], d["grade"]["key"]))
        if keys & seen and row["action"] == "complete":
            d["seen_before"] = True
        seen.update(keys)


def describe(fact):
    d = fact["data"]
    mode = d["mode"]
    if mode == "tree":
        stats = d.get("tree") or {}
        total = sum(stats.get("routes", []))
        own = stats.get("own", 0)
        detail = "查看表达思路"
        if fact["action"] == "complete":
            detail = f"完成 {total} 句 · 自译 {own} 句 · 参考 {max(0, total-own)} 句"
        elif "issues" in stats:
            detail = f"语法复核 · 自译句提示 {stats['issues']} 处"
        elif "improved" in stats:
            detail = f"两稿对照 · 自译句中 {stats['improved']} 句有改善"
        fact.update(kind="assisted", title="翻译 · 全文思维树", detail=detail,
                    independent=False, path="/translation?train=tree",
                    reason="分档表达与修改仅计辅助训练，不计入独立首答或模考。")
        return
    hint = fact["action"] == "hint"
    repeated = fact["action"] == "review" or d.get("seen_before")
    independent = bool(
        fact["action"] == "complete"
        and d.get("assisted") is False
        and not repeated
        and d.get("material_id")
    )
    condition = (
        "查看提示或参考"
        if hint
        else "重练"
        if repeated
        else "独立首答"
        if independent
        else "辅助练习"
        if d.get("assisted")
        else "条件未知"
    )
    if repeated and not hint and fact["kind"] != "assisted":
        fact["kind"] = "repeat"
    fact.update(
        title="翻译 · " + MODES[mode],
        detail=condition,
        independent=independent,
        reason="专项训练，不计入模考成绩。",
    )
    grade = d.get("grade")
    if not grade:
        if not hint:
            fact["detail"] += " · 未记录批改"
        return
    if independent:
        fact["kind"] = "assessment"
    else:
        fact["reason"] = "仅供对照，未纳入独立首答统计。"
    if grade.get("scores"):
        scores = grade["scores"]
        score = sum(scores.values())
        fact.update(score=score, possible=15)
        fact["detail"] += f" · AI 模拟 {score}/15 · " + "、".join(
            f"{label} {scores[k]}/{cap}" for k, (label, cap) in DIMENSIONS.items()
        )
    fact["detail"] += " · " + (
        "、".join(grade["issues"]) if grade["issues"] else "AI 未标出明确问题"
    )


def summarize(rows):
    practice = [f for f in rows if f["data"]["mode"] == "tree"]
    finished = [f["data"]["tree"] for f in practice
                if f["action"] == "complete" and f["data"].get("tree")]
    reviews = [f["data"]["tree"] for f in practice
               if f["action"] == "review" and f["data"].get("tree")]
    tree = dict(
        finished=len(finished),
        own=sum(t["own"] for t in finished),
        hints=sum(t["hints"] for t in finished),
        routes=[sum(t["routes"][i] for t in finished) for i in range(3)],
        checks=sum("issues" in t for t in reviews),
        issues=sum(t.get("issues", 0) for t in reviews),
        comparisons=sum("improved" in t for t in reviews),
        improved=sum(t.get("improved", 0) for t in reviews),
    )
    submissions = [f for f in rows if f["data"]["mode"] != "tree"
                   and f.get("action") in ("complete", "review")]
    first = [f for f in submissions if f.get("independent")]
    graded = [f for f in first if f["data"].get("grade")]
    counts = []
    for mode, label in MODES.items():
        if mode == "tree":
            continue

        def number(pool, mode=mode):
            return sum(f["data"]["mode"] == mode for f in pool)

        counts.append(
            dict(
                mode=mode,
                label=label,
                submitted=number(submissions),
                independent=number(first),
                assessed=number(graded),
            )
        )
    cohorts = defaultdict(list)
    issues = Counter()
    topics = defaultdict(set)
    for f in graded:
        d = f["data"]
        g = d["grade"]
        if g.get("scores"):
            cohorts[(f["source"], d.get("duration_ms") is not None)].append(g["scores"])
        for kind in g["issues"]:
            issues[kind] += 1
            topics[kind].add(d["material_id"])
    groups = []
    for (source, timed), marks in cohorts.items():
        origin = {"library": "内置", "ai": "AI 出题", "exam": "真题"}.get(source, "其他")
        groups.append(
            dict(
                label=origin + (" · 限时" if timed else " · 自由"),
                samples=len(marks),
                mean=round(sum(sum(row.values()) for row in marks) / len(marks), 1),
                dimensions=[
                    dict(
                        label=label,
                        mean=round(sum(row[key] for row in marks) / len(marks), 1),
                        max=cap,
                    )
                    for key, (label, cap) in DIMENSIONS.items()
                ],
            )
        )
    flags = [dict(label=k, count=n, topics=len(topics[k])) for k, n in issues.most_common()]
    repeat = next((f["label"] for f in flags if f["topics"] >= 2), None)
    mode, advice = PRACTICE.get(
        repeat, ("passage", "换一个未练过的专题，独立完成段落后请求 AI 批改。")
    )
    return dict(
        tree=tree,
        counts=counts,
        groups=groups,
        issues=flags,
        focus=repeat,
        mode=mode,
        advice=advice,
        independent=len(first),
        assessed=len(graded),
        submitted=len(submissions),
        materials=len({f["data"]["material_id"] for f in graded}),
    )


def add_translation(add, rows):
    info = summarize(rows)
    n = info["assessed"]
    groups = info["groups"]
    detail = (
        f"提交 {info['submitted']} 次，独立首答 {info['independent']} 次，其中 {n} 次有 AI 批改。"
    )
    tree = info["tree"]
    if tree["finished"]:
        detail += f"另完成 {tree['finished']} 篇思维树辅助练习。"
        if not info["focus"]:
            info["advice"] = "换一篇未看过提示的段落，独立验证能否迁移学过的表达。"
    if groups:
        detail += " ".join(
            f"{g['label']} {g['samples']} 篇，均分 {g['mean']:g}/15。" for g in groups
        )
    if info["focus"]:
        detail += "多个专题提示可能存在" + info["focus"] + "问题。"
    if not n:
        detail += "没有独立批改样本，暂不评价强弱。"
    value = (
        f"{groups[0]['mean']:g}/15"
        if len(groups) == 1
        else f"{sum(g['samples'] for g in groups)} 篇"
        if groups
        else f"{n} 次批改"
        if n
        else "待测"
    )
    add(
        "translation",
        "translation",
        "翻译 · 信息与表达",
        rows,
        detail,
        info["advice"],
        value=value,
        total=n,
        materials=info["materials"],
        scope="段落模拟均分" if groups else "专项练习",
        status="limited"
        if n and not any(g["samples"] >= 3 for g in groups)
        else "observed"
        if n
        else "practice"
        if info["submitted"] or tree["finished"]
        else "unknown",
    )
    return info
