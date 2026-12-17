"""Rebuild the visible measures and their exact evidence from the same fact list."""

from collections import defaultdict
from datetime import timedelta

from backend.progress.trail import digest, utc
from backend.progress.translation import MODES, add_translation
from backend.vocab.ebbinghaus import study_date, study_start

SKILLS = {
    "information_location": "信息定位",
    "detail": "细节理解",
    "paraphrase": "同义替换",
    "inference": "逻辑推断",
    "main_idea": "主旨理解",
    "paragraph_gist": "段落大意",
    "collocation": "词语搭配",
    "part_of_speech": "词性辨认",
    "context_logic": "上下文逻辑",
    "word_form": "词形变化",
    "banked_cloze": "选词填空",
    "paragraph_matching": "段落匹配",
    "careful_reading": "仔细阅读",
    "news": "短篇新闻",
    "conversation": "长对话",
    "long_conversation": "长对话",
    "passage": "听力篇章",
    "lecture": "讲座",
    "recording": "讲座听力",
    "author_attitude": "作者态度",
    "vocabulary_in_context": "语境词义",
    "example_function": "例证作用",
    "cause_effect": "因果关系",
    "author_purpose": "写作意图",
}
SIGNALS = {
    "evidence_helped": "提示原文位置后答对，可先练独立定位",
    "retry_helped": "再次作答后答对，建议用新题核对",
    "unresolved": "提示后仍未答对，可先拆句再核对选项",
    "reported_vocabulary": "作答时报告有不熟悉的词，可先回忆词义",
    "replay_helped": "重听后答对，可尝试短段盲听",
    "audio_text_gap": "文字辅助后答对，建议盲听后再核对文字",
    "vocabulary": "听力诊断中报告了陌生词，可尝试短语练习",
    "comprehension": "看文字后仍有疑问，可先做句法理解训练",
    "language": "作文出现语言修改建议，请核对原文后再做句子升级",
    "task": "作文出现内容或组织建议，可尝试构建提纲",
    "pair": "选对原文依据但未匹配同义表达，适合练同义替换",
    "locate": "在选择证据句时遇到困难，可以分步练习定位",
    "spelling": "无提示拼写中有未答对的词，可以安排跨日回忆",
}


def in_period(facts, now, days):
    start = study_start(now, days)
    return [f for f in facts if start <= utc(f["at"]) <= now]


def practice_summary(facts, now, days=7):
    active = [
        f
        for f in in_period(facts, now, days)
        if f.get("action") not in ("view", "hint", "mark", "dismiss", "start", "checkpoint")
        and f["kind"] != "retest"
    ]
    # Clip overlapping observed intervals rather than adding tabs or AI waiting time.
    spans = sorted(
        (utc(f["at"]) - timedelta(milliseconds=f["duration_ms"]), utc(f["at"]))
        for f in active
        if 0 < (f.get("duration_ms") or 0) <= 6 * 3600000
    )
    end = study_start(now, days)
    seconds = 0
    for start, stop in spans:
        seconds += max(0, (stop - max(start, end)).total_seconds())
        end = max(stop, end)
    vocab_days = {study_date(utc(x["at"])) for x in active if x["module"] == "vocab"}
    return {
        "active_days": len({study_date(utc(f["at"])) for f in active}),
        "practice_count": len(
            {
                f.get("session_id") or f["id"]
                for f in active
                if not (
                    f["module"] in ("typing", "dictation")
                    and f.get("action") == "step"
                    and study_date(utc(f["at"])) in vocab_days
                )
            }
        ),
        "active_minutes": round(seconds / 60) if seconds else None,
    }


def enough_objective_evidence(total, materials):
    return total >= 10 and materials >= 3


def _question_stats(rows, tag):
    right = total = 0
    identities = set()
    for f in rows:
        if f["kind"] != "first":
            continue
        record = f.get("skill_counts", {}).get(tag, {}) if tag else f
        if not record.get("total"):
            continue
        right += record["correct"]
        total += record["total"]
        identities.update(record["material_ids"])
    materials = len(identities)
    sufficient = enough_objective_evidence(total, materials)
    return right, total, materials, sufficient


def build_metrics(facts, days, now):
    current = in_period(facts, now, days)
    previous = in_period(facts, study_start(now, days) - timedelta(microseconds=1), days)
    metrics, evidence = [], {}

    def add(
        key,
        mod,
        label,
        rows,
        detail,
        suggestion,
        *,
        scope="",
        value=None,
        total=None,
        correct=None,
        materials=None,
        status=None,
        delta=None,
    ):
        evidence[key] = rows
        if total is None:
            total = len(rows)
        metrics.append(
            {
                "id": key,
                "module": mod,
                "label": label,
                "status": status or ("practice" if total else "unknown"),
                "value": value or (f"{total} 条" if total else "—"),
                "correct": correct,
                "total": total,
                "materials": materials if materials is not None else len(rows),
                "rate": correct / total if total and correct is not None else None,
                "delta_pp": delta,
                "detail": detail,
                "suggestion": suggestion,
                "scope": f"近 {days} 个学习日" + (" · " + scope if scope else ""),
            }
        )

    for module, label in [("reading", "阅读"), ("listening", "听力")]:
        pool = [f for f in current if f["module"] == module]
        comparison = [f for f in previous if f["module"] == module]
        groups = sorted(
            {
                (f.get("source") or "unknown", f.get("scene") or "practice")
                for f in pool
                if f.get("action") is None
            },
            key=lambda pair: (pair[0] != "exam", pair[0], pair[1] != "practice"),
        )
        if not groups:
            add(
                module,
                module,
                label,
                pool,
                "没有可比较的首次独立作答。",
                "选一份新材料，独立完成后再查看解析。",
                status="unknown",
                value="待了解",
                total=0,
            )
        for source, scene in groups:

            def same(f, source=source, scene=scene):
                return (f.get("source") or "unknown") == source and (
                    f.get("scene") or "practice"
                ) == scene

            all_rows = [f for f in pool if same(f)]
            baseline = [f for f in comparison if same(f)]
            scope = {"exam": "真题", "ai": "AI 题"}.get(source, "来源待核实") + (
                " · 模考" if scene == "mock" else " · 专项"
            )
            # Overall, individual question types and skill tags each have their own denominator.
            indices = [("all", label, all_rows, baseline, None)]
            for group in sorted({f.get("activity", "") or "" for f in all_rows} & SKILLS.keys()):
                indices.append(
                    (
                        "type-" + group,
                        label + " · " + SKILLS[group],
                        [f for f in all_rows if f.get("activity") == group],
                        [f for f in baseline if f.get("activity") == group],
                        None,
                    )
                )
            for tag in sorted(
                {k for f in all_rows for k in (f.get("skill_counts") or {})} & SKILLS.keys()
            ):
                indices.append(
                    (
                        "tag-" + tag,
                        label + " · " + SKILLS[tag],
                        [f for f in all_rows if tag in (f.get("skill_counts") or {})],
                        [f for f in baseline if tag in (f.get("skill_counts") or {})],
                        tag,
                    )
                )
            for sub, name, rows, prior, tag in indices:
                c, t, n, enough = _question_stats(rows, tag)
                pc, pt, _, pe = _question_stats(prior, tag)
                change = (
                    round(100 * (c / t - pc / pt), 1) if enough and pe and sub != "all" else None
                )
                detail = (
                    f"有效首答 {c}/{t}，来自 {n} 份材料。"
                    if t
                    else "仅有辅助、重复或条件不足的记录。"
                )
                if tag:
                    detail += "题目标签可能重叠，不能跨项相加。"
                if module == "listening":
                    detail += "未看原文不代表只听一遍。"
                add(
                    f"{module}:{source}:{scene}:{sub}",
                    module,
                    name,
                    rows,
                    detail,
                    "多做不同材料，暂不判断强弱。"
                    if not enough
                    else (
                        "核对步骤，换新题验证。" if c / t < 0.7 else "保持练习，用未见材料复测。"
                    ),
                    scope=scope,
                    value=f"{c}/{t}" if t else "待了解",
                    correct=c if t else None,
                    total=t,
                    materials=n,
                    status="observed" if enough else "limited" if t else "unknown",
                    delta=change,
                )

    def rows_for(*modules):
        return [f for f in current if f["module"] in modules]

    vocab = rows_for("vocab", "wordbook", "assessment")
    viewed = {f["data"].get("material_id") for f in vocab if f.get("action") == "view"}
    marks = sum(f.get("action") == "mark" for f in vocab)
    reviews = sum(f.get("total", 0) for f in vocab if f["module"] == "vocab")
    tests = sum(f["kind"] == "assessment" for f in vocab)
    add(
        "vocabulary",
        "vocab",
        "词汇 · 接触与复习",
        vocab,
        f"浏览 {len(viewed)} 词，手动调整 {marks} 次，复习反馈 {reviews} 次，完成词义快测 {tests} 次。以上均不代表拼写掌握。",
        "用无提示回忆核对是否记牢。",
        value=f"{reviews} 次复习" if reviews else "待复习",
    )
    delayed = [f for f in vocab if f.get("delayed")]
    n = sum(f["delayed"] for f in delayed)
    k = sum(f["retained"] for f in delayed)
    add(
        "retention",
        "vocab",
        "词汇 · 跨日保持",
        delayed,
        "已复习过的词，在后续每个学习日只计首次回忆反馈。",
        "隔日换成无提示拼写再核对。",
        total=n,
        correct=k if n else None,
        value=f"{k}/{n}" if n else "待复习",
        scope="自报反馈",
    )
    for skill, label in [("spelling", "拼写"), ("meaning", "词义")]:
        records = [
            f
            for f in rows_for("typing", "dictation")
            if skill in f.get("skills", [])
            and f.get("action") == "step"
            and f.get("data", {}).get("step") == "recall"
        ]
        tests = [
            f for f in records if f["data"].get("assisted") is False and "correct" in f["data"]
        ]
        by_day = {}
        for f in reversed(tests):
            key = (str(f["data"].get("material_id")), study_date(utc(f["at"])))
            by_day.setdefault(key, f)
        hits = sum(f["data"]["correct"] for f in by_day.values())
        add(
            skill,
            "vocab",
            "词汇 · " + label,
            records,
            "同词同日取首次无提示回忆，提示练习单列。",
            "隔日复习同一组词。",
            total=len(by_day),
            correct=hits if by_day else None,
            value=f"{hits}/{len(by_day)}" if by_day else "待测",
            scope="训练反馈",
            materials=len({k[0] for k in by_day}),
        )
    for step, name in STEPS_FOR_COACH.items():
        records = [
            f for f in rows_for("coach") if f["data"].get("step") == step and "correct" in f["data"]
        ]
        if records:
            hits = sum(f["data"]["correct"] for f in records)
            helped = sum(f["data"].get("assisted") is True for f in records)
            add(
                "coach-" + step,
                "reading",
                "带练 · " + name,
                records,
                f"首次确认这一步时有 {helped} 次使用辅助。与真题正确率分开统计。",
                "在不同文章中检验这一步。",
                scope="分步练习",
                value=f"{hits}/{len(records)}",
                correct=hits,
            )
    for module, name, extra in [
        ("writing", "作文 · 独立评审", "同题同文去重，评审建议需结合原文核对。"),
        ("pronunciation", "发音 · 单词跟读", "仅展示允许记忆的单词评分，不代表整体口语水平。"),
    ]:
        records = rows_for(module)
        marks = [f for f in records if f["kind"] == "assessment" and f.get("score") is not None]
        add(
            module,
            module,
            name,
            records,
            extra,
            "下一次换一份材料独立完成。",
            value=f"最近 {marks[0]['score']:g}/{marks[0]['possible']}" if marks else "待测",
            total=len(marks),
            materials=len(marks),
            status="practice" if marks else "unknown",
        )
    add(
        "speaking",
        "speaking",
        "口语 · 表达",
        rows_for("speaking", "shadowing"),
        "对话和跟读仅计参与，轮数不能换算口语成绩。",
        "选择一个话题做完整表达。",
    )
    translation = add_translation(
        add, [f for f in rows_for("translation") if f.get("data", {}).get("mode") in MODES]
    )
    metrics[-1]["translation"]=translation
    add(
        "exam",
        "exam",
        "考试 · 整卷完成",
        rows_for("exam"),
        "未答、答错与未评分分别记录，整卷题不重复计次。",
        "对比完成时间和未答情况。",
    )
    return metrics, evidence


STEPS_FOR_COACH = {
    "focus": "关键词",
    "locate": "定位",
    "pair": "同义改写",
    "evidence": "证据句",
    "answer": "选项",
}


def memory_candidates(facts, dismissed):
    """Only templated observations, one contribution per material. Never copy user prose."""
    by_signal = defaultdict(dict)
    coaching = defaultdict(dict)
    # Keep the first independent spelling response for each day. A later
    # unassisted success on a different day retires that word from suggestions.
    spelling = {}
    for f in reversed(facts):
        d = f.get("data", {})
        if (
            f["module"] in ("dictation", "typing")
            and f.get("action") == "step"
            and d.get("step") == "recall"
            and d.get("skill") == "spelling"
            and d.get("assisted") is False
            and "correct" in d
            and d.get("material_id") is not None
        ):
            key = (str(d["material_id"]), study_date(utc(f["at"])))
            spelling.setdefault(key, f)
    for (word, _), row in spelling.items():
        if row["data"]["correct"]:
            by_signal[("vocab", "spelling")].pop(word, None)
        else:
            by_signal[("vocab", "spelling")][word] = row
    for f in facts:
        m = f["module"]
        d = f.get("data", {})
        identity = str(f.get("material_ids") or f.get("topic_key") or d.get("material_id", f["id"]))
        if m == "coach" and "correct" in d:
            coaching[(identity, d.get("activity_id"))][d.get("step")] = f
        if f["kind"] not in ("first", "assessment", "unknown"):
            continue
        for signal in f.get("signals") or []:
            if signal in SIGNALS:
                by_signal[(m, signal)].setdefault(identity, f)
    for (identity, _), steps in coaching.items():
        if "evidence" not in steps:
            continue
        if not steps["evidence"]["data"]["correct"]:
            by_signal[("reading", "locate")].setdefault(identity, steps["evidence"])
        elif "pair" in steps and not steps["pair"]["data"]["correct"]:
            by_signal[("reading", "pair")].setdefault(identity, steps["pair"])
    result = []
    for (m, signal), items in by_signal.items():
        ordered = sorted(items.values(), key=lambda f: utc(f["at"]), reverse=True)
        # A dismissal covers existing material. New observations must stand on their own.
        key = digest(m, signal)
        rows = [r for r in ordered if key not in dismissed or utc(r["at"]) > dismissed[key]]
        if not rows:
            continue
        result.append(
            {
                "id": key,
                "module": m,
                "signal": signal,
                "text": SIGNALS[signal],
                "source": f"{len(rows)} 份记录 · " + ("待验证" if len(rows) < 2 else "多次出现"),
                "at": rows[0]["at"],
                "count": len(rows),
                "evidence_ids": [r["id"] for r in rows],
            }
        )
    return sorted(result, key=lambda x: (x["count"], utc(x["at"])), reverse=True)
