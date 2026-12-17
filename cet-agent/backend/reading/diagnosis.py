"""Evidence-limited reading probes. No model calls or long-term ability claims."""
import json
import re
from datetime import UTC, datetime

from sqlalchemy import select

from backend.db.models import ReadingAttempt, ReadingDiagnosis


def normalize(text):
    return " ".join(text.split())


async def create_diagnosis(session, request, exercise, questions, result):
    if not request.diagnose:
        return
    previous = (await session.scalars(select(ReadingAttempt).where(
        ReadingAttempt.exercise_id == exercise.id,
        ReadingAttempt.user_id == 1,
        ReadingAttempt.id != request.id,
    ))).all()
    current_numbers = set(request.answers)
    if any(current_numbers & {int(n) for n in json.loads(row.payload_json).get("answers", {})}
           for row in previous):
        result["diagnosis_note"] = "此前已提交过这份材料，本次作为巩固练习，不生成新的错因观察。"
        return
    passages = json.loads(exercise.content_json).get("passages", [])
    wrong = {q["q_no"] for q in result["questions"] if not q["is_correct"]}
    for question in questions:
        if question.q_no not in wrong:
            continue
        evidence = normalize(question.evidence or "")
        # Exact unique source evidence is required; never invent a fallback explanation.
        texts = [normalize(p["text"]) for p in passages]
        if request.passage_index is not None:
            texts = [texts[request.passage_index - 1]]
        if len(evidence) < 12 or sum(t.count(evidence) for t in texts) != 1:
            continue
        options = json.loads(question.options_json) if question.options_json else {}
        if exercise.exercise_type == "banked_cloze":
            options = {chr(65 + i): w for i, w in enumerate(
                json.loads(exercise.content_json).get("word_bank", []))}
        elif exercise.exercise_type == "paragraph_matching":
            options = {p["label"].strip("[]").upper(): p["text"] for p in passages}
        if question.answer not in options:
            continue
        data = {
            "stage": "offered", "revealed": False, "trace": [],
            "q_no": question.q_no, "stem": question.stem, "options": options,
            "answer": question.answer, "evidence": evidence, "passages": texts,
            "original_answer": request.answers[question.q_no],
            "cause": None, "observation": "", "unknown_words": [],
        }
        session.add(ReadingDiagnosis(attempt_id=request.id,
                                    data_json=json.dumps(data, ensure_ascii=False)))
        return
    if wrong:
        result["diagnosis_note"] = "错题缺少可唯一核验的原文依据，暂不诊断；可直接查看解析。"


def state(row, data):
    public = {k: data[k] for k in (
        "stage", "revealed", "q_no", "stem", "options", "trace",
        "cause", "observation", "unknown_words", "original_answer",
    )}
    public.update(attempt_id=row.attempt_id, version=row.version)
    public["evidence"] = data["evidence"] if data["stage"] in ("interpret", "completed") else None
    return public


async def public_attempt(session, attempt):
    result = json.loads(attempt.result_json)
    row = await session.get(ReadingDiagnosis, attempt.id)
    data = json.loads(row.data_json) if row else None
    result["diagnosis_available"] = row is not None
    result["revealed"] = data is None or data["revealed"]
    if not result["revealed"]:
        for question in result["questions"]:
            question.update(answer="", explanation_zh="", evidence="", ability_tags=[])
    return result


def record(data, action, **fields):
    data["trace"].append({"action": action, "at": datetime.now(UTC).isoformat(), **fields})


def apply_step(data, request):
    """Raise ValueError for invalid input; caller persists only successful transitions."""
    if request.action == "skip":
        if not data["revealed"]:
            data.update(stage="completed", revealed=True, cause="skipped",
                        observation="已跳过剩余检查，不生成错因结论。")
            record(data, "skip")
        return
    expected = {"offered": "start", "locate": "locate", "interpret": "interpret"}
    if data["revealed"] or expected.get(data["stage"]) != request.action:
        raise ValueError("请按当前步骤完成检查")
    if request.action == "start":
        data["stage"] = "locate"
        return
    if request.action == "locate":
        quote = normalize(request.quote)
        if quote and (len(quote) < 12 or not any(quote in p for p in data["passages"])):
            raise ValueError("请复制原文中至少 12 个字符的句子，或选择暂时找不到")
        matched = bool(quote and data["evidence"] in quote)
        data["located"] = matched
        record(data, "locate", quote=quote, matched=matched)
        data["stage"] = "interpret"
        return
    if request.answer not in data["options"]:
        raise ValueError("请先选择答案")
    words = list(dict.fromkeys(w.strip().lower() for w in request.unknown_words if w.strip()))
    corpus = set(re.findall(r"[a-z]+(?:['’-][a-z]+)*", " ".join(data["passages"]).lower()))
    if any(w not in corpus for w in words):
        raise ValueError("生词请填写原文中的英文单词")
    correct = request.answer == data["answer"]
    record(data, "interpret", answer=request.answer, correct=correct, unknown_words=words)
    if words:
        cause = "reported_vocabulary"
        observation = "你报告了原文中的生词。这支持继续检查词义，但不能证明它是答错的唯一原因。"
    elif not data["located"] and correct:
        cause = "evidence_helped"
        observation = "首次未选中已存依据，给出依据后答对。定位支持可能有帮助，也可能受到重复作答影响。"
    elif correct:
        cause = "retry_helped"
        observation = "能够找到相关依据，结合依据重答后答对；本次尚不能区分句意理解与选项对应问题。"
    else:
        cause = "unresolved"
        observation = "提供原文依据后仍未答对。句意、关系理解或选项对应仍需检查，暂不能确定具体错因。"
    data.update(stage="completed", revealed=True, cause=cause, observation=observation,
                unknown_words=words)
