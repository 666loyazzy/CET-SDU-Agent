"""Short, evidence-limited coaching loop. No ability diagnosis from a single error."""
import json
import re
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from backend.agent.llm_client import get_llm_client

LABELS = {
    "replay_helped": ("再次听后答对", "本次重听有帮助；仅凭这一次结果无法区分注意、语速或熟悉度的影响。"),
    "audio_text_gap": ("文字辅助后答对", "本次文字条件下理解更好，可进一步检查声音识别或实时信息处理；也可能包含重复作答的影响，尚不能确定错因。"),
    "vocabulary": ("报告了不熟悉的词", "你标出了原文中的生词，这是自述线索，不能证明词汇是本题答错的唯一原因，也不是长期能力结论。"),
    "comprehension": ("文字辅助后仍未答对", "建议练习句意、同义替换和选项辨析；当前证据不足以进一步归因。"),
    "skipped": ("直接查看解析", "已跳过诊断。下面可以做同级别的巩固练习，不记录错因结论。"),
    "assisted": ("本次已有辅助信息", "本次看过原文或此前练过同一材料，不再据此判断听音困难；可以继续巩固和复测。"),
}

class MicroQuestion(BaseModel):
    transcript: str = Field(min_length=15, max_length=1800)
    stem: str = Field(min_length=5, max_length=300)
    options: dict[str, str]
    answer: Literal["A", "B", "C", "D"]
    evidence: str = Field(min_length=5, max_length=1000)
    explanation: str = Field(min_length=5, max_length=1000)

    @model_validator(mode="after")
    def validate_content(self):
        if set(self.options) != set("ABCD") or any(not s.strip() for s in self.options.values()):
            raise ValueError("Four nonempty options required")
        if any(re.search(r"[\u3400-\u9fff]", text) for text in [self.transcript, self.stem, *self.options.values()]):
            raise ValueError("Listening text and options must be English")
        if not re.search(r"[\u3400-\u9fff]", self.explanation):
            raise ValueError("Explanation must be Chinese")
        if self.evidence not in self.transcript:
            raise ValueError("Evidence must be an exact transcript substring")
        if len(set(v.strip().casefold() for v in self.options.values())) != 4:
            raise ValueError("Options must be different")
        return self

class TrainingPack(BaseModel):
    focus: str = Field(min_length=2, max_length=300)
    training: MicroQuestion
    transfer: MicroQuestion

    @model_validator(mode="after")
    def distinct_content(self):
        if normalize(self.training.transcript) == normalize(self.transfer.transcript):
            raise ValueError("Transfer must use a new situation")
        return self

def normalize(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))

async def generate_training(data, level):
    direction = {
        "replay_helped": "Train first-listen extraction of key details with a paraphrased answer.",
        "audio_text_gap": "Train identifying a short spoken phrase and its meaning. Use simple familiar words.",
        "vocabulary": "Train the reported unfamiliar words in context, then reuse them in a different situation.",
        "comprehension": "Train sentence meaning, paraphrase and distinguishing distractors.",
    }.get(data["cause"], "Train the same listening question skill in a new situation.")
    prompt = {"level": level, "direction": direction, "reported_unknown_words": data.get("unknown_words", []),
              "original_question": data["question"], "original_transcript": data["transcript"]}
    system = """You write original CET listening micro-exercises.
Return only JSON: {"focus":"简短中文训练目标","training":{"transcript":"English, 2-4 sentences, 35-90 words",
"stem":"English question","options":{"A":"...","B":"...","C":"...","D":"..."},"answer":"A",
"evidence":"exact substring of transcript","explanation":"中文解释正确答案及干扰项"},
"transfer":{same keys as training}}.
One question per exercise. Both exercises must be newly authored and differ from the original and each other.
The transfer tests the SAME target skill with different people, facts and correct option.
Do not diagnose the learner, invent confidence scores or claim mastery. No speaker labels.
All correct answers must be unambiguously supported by their evidence. Keep numbers/negation consistent."""
    client = get_llm_client()
    last_error = None
    for _ in range(2):
        chunks = []
        async for chunk in client.stream(
            messages=[{"role": "user", "content": json.dumps(prompt, ensure_ascii=False)}],
            system=system,
        ):
            chunks.append(chunk)
        fence = chr(96) * 3
        raw = re.sub(r"^" + fence + r"(?:json)?\s*|\s*" + fence + "$", "", "".join(chunks).strip())
        try:
            pack = TrainingPack.model_validate_json(raw)
            source = normalize(data["transcript"])
            if any(normalize(item.transcript) in source for item in (pack.training, pack.transfer)):
                raise ValueError("Exercise must not repeat original content")
            return pack.model_dump()
        except ValueError as exc:
            last_error = exc
            prompt["retry_reason"] = "Previous content invalid: " + str(exc)[:300]
    raise ValueError("生成内容未通过校验，请重试") from last_error


async def public_attempt(session, attempt):
    from backend.db.models import ListeningCoach
    result = json.loads(attempt.result_json)
    row = await session.get(ListeningCoach, attempt.id)
    data = json.loads(row.data_json) if row else None
    result["revealed"] = data is None or data["revealed"]
    result["coach_available"] = data is not None
    if not result["revealed"]:
        result["analysis"] = None
        for question in result["questions"]:
            question["answer"] = None
    return result


async def make_coach(session, request, passage, questions, result):
    from sqlalchemy import select
    from backend.db.models import ListeningAttempt, ListeningCoach
    wrong = next((q for q in result["questions"] if q["is_correct"] is False), None)
    if wrong is None:
        return
    question = next(q for q in questions if q.q_no == wrong["q_no"])
    # Repeated material may have exposed answers; do not treat it as a fresh diagnosis.
    previous = await session.scalar(select(ListeningAttempt.id).where(
        ListeningAttempt.source == request.source,
        ListeningAttempt.passage_id == request.passage_id,
        ListeningAttempt.id != request.id,
    ).limit(1))
    assisted = request.script_viewed or previous is not None
    data = {
        "stage": "completed" if assisted else "offered",
        "revealed": assisted, "cause": "assisted" if assisted else None,
        "level": passage.level, "transcript": passage.transcript,
        "question": {"q_no": question.q_no, "stem": question.stem,
                     "options": json.loads(question.options_json), "answer": question.answer},
        "audio_url": f"/api/listening/audio/{passage.id}?source={request.source}",
        "audio_start": getattr(passage, "audio_start_sec", None),
        "audio_end": getattr(passage, "audio_end_sec", None),
        "trace": [], "unknown_words": [],
    }
    session.add(ListeningCoach(attempt_id=request.id, data_json=json.dumps(data, ensure_ascii=False)))
