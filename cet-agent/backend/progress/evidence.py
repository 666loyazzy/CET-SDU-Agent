"""Read-only adapters for the local learner. No answer keys or source text cross this boundary.

Identity is established over all dated history *before* applying the reporting
window. Only authoritative submissions can create a scored observation.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import (
    Book,
    GeneratedListeningPassage,
    GeneratedListeningQuestion,
    LearningEvent,
    ListeningAttempt,
    ListeningCoach,
    ListeningPassage,
    ListeningQuestion,
    PracticeSession,
    ReadingAttempt,
    ReadingDiagnosis,
    ReadingExercise,
    ReadingQuestion,
    ReviewEvent,
    TimedExamSession,
    Word,
    WritingDiagnosis,
)
from backend.reading.schemas import ABILITY_TAGS, TYPE_LABELS
from backend.vocab.ebbinghaus import study_date, study_start

VERSION = "evidence-v2"
CAUSES = {
    "reading": {
        "reported_vocabulary": "报告了不熟悉的词",
        "evidence_helped": "证据提示后答对",
        "retry_helped": "再次作答后答对",
        "unresolved": "提示后仍未答对",
    },
    "listening": {
        "replay_helped": "再次听后答对",
        "audio_text_gap": "文字辅助后答对",
        "vocabulary": "报告了不熟悉的词",
        "comprehension": "文字辅助后仍未答对",
    },
    "writing": {"language": "语言问题待核对", "task": "内容与组织问题待核对"},
}
LABELS = {
    **TYPE_LABELS,
    "news": "新闻听力",
    "conversation": "长对话",
    "passage": "听力篇章",
    "lecture": "讲座听力",
    "recording": "讲座听力",
    "long_conversation": "长对话",
}
REASONS = {
    "repeat": "此前已接触同题，仅记复习",
    "unknown": "辅助条件或原题身份未知，不计独立首答",
    "assisted": "提交前已看提示、答案或原文，仅记训练",
    "activity": "没有可评分的作答，仅记参与",
    "first": "首次提交且可评分",
}


def utc(at: datetime) -> datetime:
    # SQLite returns naive timestamps for the project's UTC DateTime columns.
    return at.replace(tzinfo=UTC) if at.tzinfo is None else at.astimezone(UTC)


def decode(raw: str | None) -> dict:
    try:
        data = json.loads(raw or "{}")
        return data if isinstance(data, dict) else {}
    except (TypeError, ValueError):
        return {}


def _objects(value):
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _level(value):
    return str(value).lower().replace("-", "")


def _source(value):
    # The examination builder marks previously hidden generated reading as "mock".
    return "ai" if value == "mock" else value if value in ("ai", "exam") else "unknown"


def _fact(module, key, level, at, title, detail, *, kind="activity", **fields):
    return dict(
        id=f"{module}:{key}",
        module=module,
        level=level,
        at=utc(at).isoformat(),
        title=title,
        detail=detail,
        kind=kind,
        **fields,
    )


def _signal(module, raw):
    data = decode(raw)
    cause = data.get("cause")
    if (
        data.get("revealed") is True
        and isinstance(cause, str)
        and cause in CAUSES[module]
        and data.get("stage") in ("completed", "training", "transfer", "done")
    ):
        return [cause]
    return []


def _reading_id(q):
    # Careful reading renumbers questions after combining two passages.
    # The original exercise ID and original question number survive in the ID.
    match = re.fullmatch(r"(?:careful|r)-(\d+)-(\d+)", str(q.get("id")))
    return (int(match[1]), int(match[2])) if match else (None, None)


def _listening_id(q):
    match = re.fullmatch(r"l-(\d+)-(\d+)", str(q.get("id")))
    return (int(match[1]), int(match[2])) if match else (None, None)


def _parts(content, module):
    data = content.get(module)
    if not isinstance(data, dict):
        return []
    return _objects(data.get("sections" if module == "reading" else "passages"))


async def _hints(session, owner_id, level, now):
    hints = {}
    if not owner_id:
        return hints
    stmt = (
        select(LearningEvent.module, LearningEvent.data_json, LearningEvent.created_at)
        .where(
            LearningEvent.owner_id == owner_id,
            LearningEvent.level == level,
            LearningEvent.action == "hint",
            LearningEvent.module.in_(("reading", "listening")),
            LearningEvent.created_at <= now,
        )
        .order_by(LearningEvent.created_at)
    )
    for module, raw, at in await session.execute(stmt):
        data = decode(raw)
        material = str(data.get("material_id"))
        if data.get("step") != "revealed" and re.fullmatch(r"[0-9]{1,18}", material):
            hints.setdefault((module, _source(data.get("source")), int(material)), utc(at))
    return hints


def _condition(module, payload, result):
    if module == "reading":
        aid = result.get("assistance", payload.get("assistance"))
        if aid in ("hint", "answer"):
            return "assisted"
        return "first" if aid == "none" else "unknown"
    viewed = result.get("script_viewed", payload.get("script_viewed"))
    if viewed is True:
        return "assisted"
    return "first" if viewed is False else "unknown"


def _assess(batch, seen, hints):
    """Count distinct scored questions, keeping only the eligible part of mixed attempts."""
    module, source = batch["module"], batch["source"]
    at = datetime.fromisoformat(batch["at"])
    allowed = batch.pop("condition")
    pending = batch.pop("pending", False)
    ids, materials, correct = [], set(), 0
    excluded = Counter()
    skills = defaultdict(lambda: {"correct": 0, "total": 0, "material_ids": set()})
    for q in batch.pop("questions"):
        mid, number = q["mid"], q["original"]
        if type(mid) is not int or type(number) is not int or source == "unknown":
            excluded["unknown"] += 1
            continue
        key = f"{batch['level']}:{module}:{source}:{mid}:{number}"
        previous = key in seen
        seen.add(
            key
        )  # An assisted, ungraded or skipped exposure cannot become a fresh question later.
        hint = hints.get((module, source, mid))
        if pending:
            # Even aggregate correctness could reveal a hidden answer in a one-item exercise.
            excluded["pending"] += 1
        elif previous:
            excluded["repeat"] += 1
        elif allowed == "assisted" or (hint is not None and hint < at):
            excluded["assisted"] += 1
        elif allowed == "unknown":
            excluded["unknown"] += 1
        elif q.get("unanswered"):
            excluded["unanswered"] += 1
        elif not isinstance(q.get("is_correct"), bool):
            excluded["ungraded"] += 1
        else:
            hit = int(q["is_correct"])
            ids.append(key)
            material = f"{module}:{source}:{mid}:{q['part']}"
            materials.add(material)
            correct += hit
            for tag in q["tags"]:
                skills[tag]["correct"] += hit
                skills[tag]["total"] += 1
                skills[tag]["material_ids"].add(material)
    for record in skills.values():
        record["material_ids"] = sorted(record["material_ids"])
    kind = (
        "first"
        if ids
        else next((k for k in ("assisted", "unknown", "repeat") if excluded[k]), "activity")
    )
    reason = REASONS[kind]
    if pending:
        kind, reason = "activity", "诊断尚未揭晓，暂不展示作答成绩"
    if kind == "first":
        reason += "，未看稿（不限制重播）" if module == "listening" else "，未使用提示"
        if excluded:
            reason += f"，另有 {sum(excluded.values())} 题不计"
    batch.update(
        kind=kind,
        total=len(ids),
        correct=correct,
        item_ids=ids,
        material_ids=sorted(materials),
        materials=len(materials),
        skills=sorted(skills),
        skill_counts=dict(skills),
        excluded_counts=dict(excluded),
        reason=reason,
        detail=f"独立首答 {correct}/{len(ids)} 题" if ids else reason,
    )
    return batch


def _tags(tags):
    return (
        sorted({t for t in tags if isinstance(t, str) and t in ABILITY_TAGS})
        if isinstance(tags, list)
        else []
    )


def _practice(row, module, result, diagnosis, level, source, activity):
    payload = decode(row.payload_json)
    reading = module == "reading"
    mid = row.exercise_id if reading else row.passage_id
    duration = row.duration_ms if reading else payload.get("duration_ms")
    path = (
        f"/reading?exercise={mid}&attempt={row.id}"
        if reading
        else f"/listening?source={source}&passage={mid}&attempt={row.id}"
    )
    questions = []
    for q in _objects(result.get("questions")):
        no = q.get("q_no")
        part = q.get("passage_index") or result.get("passage_index") or payload.get("passage_index")
        if not part and activity == "careful_reading" and isinstance(no, int):
            part = 1 if no <= 50 else 2
        # is_correct is the server's grade. An explicit missing key is never a miss.
        graded = None if "answer" in q and not q["answer"] else q.get("is_correct")
        questions.append(
            {
                "mid": mid,
                "original": no,
                "part": part if activity == "careful_reading" else 0,
                "tags": _tags(q.get("ability_tags")),
                "is_correct": graded,
                "unanswered": "user_answer" in q and not q["user_answer"],
            }
        )
    batch = _fact(
        module,
        row.id,
        level,
        row.created_at,
        LABELS.get(activity, "阅读练习" if reading else "听力练习"),
        "",
        questions=questions,
        activity=activity,
        scene="practice",
        source=source,
        material_id=mid,
        attempt_id=row.id,
        path=path,
        condition=_condition(module, payload, result),
        pending=diagnosis is not None and decode(diagnosis).get("revealed") is not True,
        signals=_signal(module, diagnosis),
    )
    if type(duration) is int and 0 < duration <= (7_200_000 if reading else 86_400_000):
        batch["duration_ms"] = duration
    if not reading and type(payload.get("replay_count")) is int:
        batch["replay_count"] = payload["replay_count"]
    return batch


def _mock(exam, level, exercises):
    content, responses = decode(exam.content_json), decode(exam.response_json)
    session_id = f"exam:{exam.id}"
    unanswered = total = 0
    for module in ("reading", "listening"):
        answers = responses.get(module)
        if not isinstance(answers, dict):
            answers = {}
        for i, section in enumerate(_parts(content, module)):
            groups = defaultdict(list)
            for q in _objects(section.get("questions")):
                total += 1
                if module == "reading":
                    mid, no = _reading_id(q)
                    source, activity = exercises.get(
                        mid, ("unknown", section.get("type", "unknown"))
                    )
                    if content.get("paper") and section.get("source") == "exam":
                        source = "exam"
                    part = (1 if no <= 50 else 2) if no and activity == "careful_reading" else 0
                else:
                    mid, no = _listening_id(q)
                    # Timed listening has always generated passages in the AI table.
                    source = _source(section.get("source", "ai"))
                    activity, part = section.get("section", "unknown"), 0
                answer = answers.get(str(q.get("q_no")))
                missing = not str(answer or "").strip()
                unanswered += int(missing)
                key = q.get("answer")
                hit = str(answer).upper() == key.upper() if isinstance(key, str) and key else None
                groups[(source, mid, part, activity)].append(
                    {
                        "mid": mid,
                        "original": no,
                        "part": part,
                        "tags": _tags(q.get("ability_tags")),
                        "unanswered": missing,
                        "is_correct": hit,
                    }
                )
            for j, ((source, mid, _, activity), questions) in enumerate(groups.items()):
                key = f"{session_id}:{i}:{j}"
                spent = responses.get("_spent_ms") or {}
                duration = sum(spent.get(str(q["original"]), 0) for q in questions) if (
                    module == "reading" and content.get("paper") and isinstance(spent, dict)
                ) else 0
                yield _fact(
                    module,
                    key,
                    level,
                    exam.completed_at,
                    "模考 · " + LABELS.get(activity, "阅读" if module == "reading" else "听力"),
                    "",
                    session_id=session_id,
                    attempt_id=key,
                    **({"duration_ms": duration} if duration else {}),
                    scene="mock",
                    source=source,
                    material_id=mid,
                    activity=activity,
                    condition="first",
                    questions=questions,
                    signals=[],
                    path="/exam",
                )
    sections = [f"客观题 {total} 题，未答 {unanswered} 题"]
    if responses.get("translation"):
        sections.append("翻译已提交，未评分")
    if responses.get("writing"):
        sections.append("作文已提交，未评分")
    yield _fact(
        "exam",
        exam.id,
        level,
        exam.completed_at,
        "完成限时模考",
        "，".join(sections),
        scene="mock",
        session_id=session_id,
        unanswered=unanswered,
        question_count=total,
        participated=bool(
            total > unanswered or responses.get("writing") or responses.get("translation")
        ),
        writing_submitted=bool(responses.get("writing")),
        translation_submitted=bool(responses.get("translation")),
        reason="整卷记录用于观察完成情况，分项按原题去重",
        path="/exam",
    )


async def _objective(session, level, since, now, owner_id, user_id):
    hints = await _hints(session, owner_id, level, now)
    metadata = select(
        ReadingExercise.id, ReadingExercise.source, ReadingExercise.exercise_type
    ).where(ReadingExercise.level == level)
    exercises = {
        mid: (_source(source), kind) for mid, source, kind in await session.execute(metadata)
    }
    batches, facts = [], []
    for module, model, diagnosis in (
        ("reading", ReadingAttempt, ReadingDiagnosis),
        ("listening", ListeningAttempt, ListeningCoach),
    ):
        stmt = (
            select(model, diagnosis.data_json)
            .outerjoin(diagnosis, diagnosis.attempt_id == model.id)
            .where(model.created_at <= now)
        )
        if module == "reading":
            stmt = stmt.where(model.user_id == user_id)
        elif user_id != 1:
            continue  # Legacy listening has only local ownership.
        for row, data in await session.execute(stmt):
            result = decode(row.result_json)
            if module == "reading":
                if row.exercise_id not in exercises and _level(result.get("level")) != level:
                    continue
                if result.get("level") and _level(result["level"]) != level:
                    continue
                source, kind = exercises.get(
                    row.exercise_id,
                    (_source(result.get("source")), result.get("exercise_type", "unknown")),
                )
            else:
                if _level(result.get("level")) != level:
                    continue
                source, kind = _source(row.source), result.get("section", "unknown")
            if not isinstance(kind, str) or kind not in LABELS:
                kind = "unknown"
            batches.append(_practice(row, module, result, data, level, source, kind))

    exams = select(TimedExamSession).where(
        TimedExamSession.user_id == user_id,
        TimedExamSession.level == level,
        TimedExamSession.status == "completed",
        TimedExamSession.completed_at <= now,
    )
    for exam in await session.scalars(exams):
        for fact in _mock(exam, level, exercises):
            if fact["module"] != "exam":
                batches.append(fact)
            elif utc(exam.completed_at) >= since:
                facts.append(fact)

    seen = set()
    for batch in sorted(batches, key=lambda f: (f["at"], f["id"])):
        result = _assess(batch, seen, hints)
        if datetime.fromisoformat(result["at"]) >= since:
            facts.append(result)
    return facts


async def _essays(session, level, since, now):
    stmt = (
        select(WritingDiagnosis)
        .where(
            WritingDiagnosis.level == ("CET-4" if level == "cet4" else "CET-6"),
            WritingDiagnosis.created_at <= now,
        )
        .order_by(WritingDiagnosis.created_at.desc(), WritingDiagnosis.id.desc())
    )
    selected = {}
    first_topics, first_texts = {}, {}
    for row in await session.scalars(stmt):
        data = decode(row.snapshot_json)
        essay = data.get("essay")
        result = data.get("result") if isinstance(data.get("result"), dict) else {}
        if not isinstance(essay, str) or not essay.strip() or result.get("route") == "invalid":
            continue
        identity = tuple(
            " ".join(str(value).casefold().split()) for value in (data.get("topic") or "", essay)
        )
        # Rows arrive newest first. Re-grading an old essay does not produce a fresh draft.
        first_topics[identity[0]] = row.id
        first_texts[identity[1]] = row.id
        score = result.get("score")
        graded = type(score) in (int, float) and 0 <= score <= 15
        if identity in selected and ("score" in selected[identity] or not graded):
            continue
        groups = data.get("groups") if isinstance(data.get("groups"), dict) else {}
        signals = [
            key
            for key in CAUSES["writing"]
            if any(
                isinstance(item.get("quote"), str)
                and item["quote"].strip()
                and item["quote"] in essay
                for item in _objects(groups.get(key))
            )
        ]
        fact = _fact(
            "writing",
            row.id,
            level,
            row.created_at,
            "作文实战评审",
            f"评审 {score:g}/15 分" if graded else "已评审，评分不可用",
            kind="assessment" if graded else "activity",
            source="ai",
            signals=signals,
            attempt_id=row.id,
            reason="同题同文保留最新有效评审，评审用时不计学习时长",
            path="/writing?mode=review",
        )
        if graded:
            fact.update(score=score, possible=15)
        if identity[0]:
            fact["topic_key"] = sha256(identity[0].encode()).hexdigest()[:24]
        selected[identity] = fact
    for (topic, text), fact in selected.items():
        fact["new_draft"] = bool(
            topic and first_topics[topic] == first_texts[text] == fact["attempt_id"]
        )
    return [fact for fact in selected.values() if datetime.fromisoformat(fact["at"]) >= since]


async def _vocabulary(session, level, since, now, user_id, summary):
    stmt = (
        select(ReviewEvent.at, ReviewEvent.word_id, ReviewEvent.remembered)
        .join(Word, ReviewEvent.word_id == Word.id)
        .join(Book, Word.book_id == Book.id)
        .where(
            ReviewEvent.user_id == user_id,
            Book.code == level,
            ReviewEvent.at <= now,
            ReviewEvent.remembered.in_([0, 1]),
        )
        .order_by(ReviewEvent.at, ReviewEvent.id)
    )
    daily, last_day = {}, {}
    for at, word_id, remembered in await session.execute(stmt):
        at = utc(at)
        day = study_date(at)
        previous = last_day.get(word_id)
        last_day[word_id] = day
        if at < since:
            continue
        row = daily.setdefault(
            day, {"reviews": 0, "remembered": 0, "latest": {}, "delayed": 0, "retained": 0}
        )
        row["at"] = at
        row["reviews"] += 1
        row["remembered"] += remembered
        row["latest"][word_id] = remembered
        # Only the first review per word on a later study day measures delayed feedback.
        if previous is not None and previous < day:
            row["delayed"] += 1
            row["retained"] += remembered
    facts = []
    if summary is not None:
        summary.update(
            words=len({word for row in daily.values() for word in row["latest"]}),
            reviews=sum(row["reviews"] for row in daily.values()),
            remembered=sum(row["remembered"] for row in daily.values()),
        )
    for day, row in daily.items():
        words, reviews = len(row["latest"]), row["reviews"]
        detail = f"{words} 个词，反馈记得 {row['remembered']}/{reviews} 次"
        if row["delayed"]:
            detail += f"，跨日首次反馈记得 {row['retained']}/{row['delayed']} 词"
        facts.append(
            _fact(
                "vocab",
                f"{level}:{day}",
                level,
                row["at"],
                "词汇复习",
                detail,
                total=reviews,
                correct=row["remembered"],
                words=words,
                path="/typing",
                delayed=row["delayed"],
                retained=row["retained"],
                reason="记录回忆反馈，不能推断无提示拼写或词汇量",
            )
        )
    return facts


async def collect_facts(
    session: AsyncSession,
    level: str,
    days: int = 60,
    *,
    now=None,
    owner_id=None,
    user_id: int = 1,
    vocabulary_summary=None,
) -> list[dict]:
    """Return sorted, deduplicated business records. days=0 requests all dated history."""
    now = utc(now or datetime.now(UTC))
    since = study_start(now, days) if days else datetime.min.replace(tzinfo=UTC)
    facts = await _objective(session, level, since, now, owner_id, user_id)
    facts.extend(await _vocabulary(session, level, since, now, user_id, vocabulary_summary))
    if user_id == 1:
        facts.extend(await _essays(session, level, since, now))
    # Reading, listening and writing sessions mirror the immutable source records.
    # Do not infer a second attempt from their summaries, even after a source deletion.
    stmt = select(PracticeSession).where(
        PracticeSession.user_id == user_id,
        PracticeSession.module == "speaking",
        PracticeSession.ended_at.between(since, now),
    )
    for row in await session.scalars(stmt):
        data = decode(row.meta_json)
        if _level(data.get("level")) != level:
            continue
        turns = data.get("turns")
        detail = f"对话 {turns} 轮" if type(turns) is int and turns > 0 else "已结束口语练习"
        facts.append(
            _fact(
                "speaking",
                row.id,
                level,
                row.ended_at,
                "口语练习",
                detail,
                participated=type(turns) is int and turns > 0,
                reason="对话轮数仅记参与，缺少独立表达评分",
                path="/speaking",
            )
        )
    return sorted(facts, key=lambda row: (row["at"], row["id"]), reverse=True)


async def fresh_material(
    session: AsyncSession, level: str, module: str, kind=None, *, owner_id=None, source=None
):
    """Suggest a visible whole exercise with no prior submission, hint or mock exposure."""
    from backend.listening.generate import supported_sections

    if module not in ("reading", "listening") or source not in (None, "exam", "ai"):
        return {"material_id": None}
    required_source = source
    seen = set(await _hints(session, owner_id, level, datetime.now(UTC)))
    reading = module == "reading"
    if reading:
        stmt = select(ReadingAttempt.exercise_id).where(ReadingAttempt.user_id == 1)
        seen.update(("reading", "any", mid) for mid in await session.scalars(stmt))
    else:
        stmt = select(ListeningAttempt.source, ListeningAttempt.passage_id)
        seen.update(("listening", src, mid) for src, mid in await session.execute(stmt))
    mocks = select(TimedExamSession.content_json).where(
        TimedExamSession.user_id == 1,
        TimedExamSession.level == level,
        TimedExamSession.status.in_(("completed", "running")),
    )
    for raw in await session.scalars(mocks):
        for part in _parts(decode(raw), module):
            for q in _objects(part.get("questions")):
                mid, _ = _reading_id(q) if reading else _listening_id(q)
                seen.add((module, "any" if reading else part.get("source", "ai"), mid))

    def unused(source, mid):
        return not any((module, src, mid) in seen for src in (source, "any", "unknown"))

    if reading:
        stmt = (
            select(ReadingExercise.id, ReadingExercise.source, ReadingExercise.exercise_type)
            .where(
                ReadingExercise.level == level,
                ReadingExercise.source.in_(("exam", "ai")),
                ReadingExercise.pool_hidden.is_(False),
                ReadingExercise.questions.any(ReadingQuestion.answer != ""),
            )
            .order_by(
                ReadingExercise.source.desc(), ReadingExercise.created_at.desc(), ReadingExercise.id
            )
        )
        if kind:
            stmt = stmt.where(ReadingExercise.exercise_type == kind)
        if required_source:
            stmt = stmt.where(ReadingExercise.source == required_source)
        for mid, origin, activity in await session.execute(stmt):
            if unused(origin, mid):
                return {"source": origin, "material_id": mid, "activity": activity}
    else:
        for origin, model, question in (
            ("exam", ListeningPassage, ListeningQuestion),
            ("ai", GeneratedListeningPassage, GeneratedListeningQuestion),
        ):
            if required_source and origin != required_source:
                continue
            stmt = (
                select(
                    model.id,
                    model.section,
                    model.audio_path,
                    model.questions.any(question.answer != ""),
                )
                .where(model.level == level)
                .order_by(model.created_at.desc(), model.id)
            )
            if origin == "ai":
                stmt = stmt.where(
                    model.pool_hidden.is_(False), model.section.in_(supported_sections(level))
                ).limit(200)
            for mid, activity, audio, graded in await session.execute(stmt):
                if (
                    graded
                    and (not kind or kind == activity)
                    and unused(origin, mid)
                    and audio
                    and Path(audio).is_file()
                ):
                    return {"source": origin, "material_id": mid, "activity": activity}
    return {"material_id": None}
