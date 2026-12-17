from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Callable

from backend.agent.llm_client import get_llm_client
from backend.diagnosis.schemas import (
    CAUSE_LABELS,
    AgentOpinion,
    CauseCandidate,
    WrongAnswerContext,
)

ROLE_TITLES = {
    "evidence": "证据与选项分析 Agent",
    "skill": "能力点分析 Agent",
    "behavior": "作答行为分析 Agent",
    "coach": "训练建议 Agent",
}

ROLE_TASKS = {
    "evidence": (
        "只分析原文证据、正确选项和用户所选项之间的差别。指出具体误读、偷换范围、"
        "因果倒置或同义转述；不要推测注意力、记忆或长期能力。"
    ),
    "skill": (
        "根据题型、能力标签和本题推理链判断本次最可能卡住的知识或技能环节。"
        "这是单题层面的候选原因，不得把它说成稳定的人格或能力缺陷。"
    ),
    "behavior": (
        "只使用提供的耗时、播放、暂停、重播、原文查看和诊断探测记录。"
        "事实与推测必须分开；数据不足时使用 insufficient_evidence。"
    ),
    "coach": (
        "综合题目证据和已知行为，给出2到3条可以马上执行的微训练。"
        "训练必须针对本题错误点，并给出一次迁移验证；不要提出泛泛的多刷题。"
    ),
}

_FENCE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.I | re.M)


def _compact_context(context: WrongAnswerContext, role: str) -> dict:
    common = {
        "module": context.module,
        "level": context.level,
        "exercise_type": context.exercise_type,
        "q_no": context.q_no,
        "question": context.question,
        "options": context.options,
        "user_answer": context.user_answer,
        "selected_text": context.selected_text,
        "correct_answer": context.correct_answer,
        "correct_text": context.correct_text,
        "stored_evidence": context.stored_evidence,
        "stored_explanation": context.stored_explanation,
        "ability_tags": context.ability_tags,
    }
    if role in {"evidence", "skill"}:
        common["source_text"] = context.source_text
    if role == "behavior":
        return {
            "module": context.module,
            "exercise_type": context.exercise_type,
            "q_no": context.q_no,
            "is_wrong": True,
            "behavior": context.behavior,
            "probe_trace": context.probe_trace,
        }
    if role == "coach":
        common["behavior"] = context.behavior
        common["probe_trace"] = context.probe_trace
    return common


def _system_prompt(role: str) -> str:
    allowed = ", ".join(CAUSE_LABELS)
    return f"""你是四六级错题诊断系统中的{ROLE_TITLES[role]}。{ROLE_TASKS[role]}
只能依据输入，不得编造原文、用户心理或未记录的行为。用中文，原文引用可保留英文。
只输出一个 JSON 对象，不要 Markdown：
{{"agent":"{role}","title":"{ROLE_TITLES[role]}","finding_zh":"结论及依据",\
"evidence":["输入中可核验的事实或短引文"],\
"causes":[{{"code":"原因代码","label":"会由系统覆盖","confidence":0.0,"basis_zh":"依据"}}],\
"suggestions":["可执行建议"],"confidence":0.0,"used_model":true}}
causes 最多3个，evidence/suggestions 最多4项。允许的原因代码：{allowed}。
confidence 表示本次单题证据对该判断的支持度，不代表学习者整体能力。"""


async def _ask_agent(role: str, context: WrongAnswerContext) -> AgentOpinion:
    client = get_llm_client()
    chunks: list[str] = []
    async with asyncio.timeout(45):
        async for chunk in client.stream(
            messages=[{
                "role": "user",
                "content": json.dumps(_compact_context(context, role), ensure_ascii=False),
            }],
            system=_system_prompt(role),
        ):
            chunks.append(chunk)
    raw = _FENCE.sub("", "".join(chunks).strip())
    opinion = AgentOpinion.model_validate_json(raw)
    if opinion.agent != role:
        raise ValueError("agent role mismatch")
    opinion.used_model = True
    return opinion


def _candidate(code: str, confidence: float, basis: str) -> CauseCandidate:
    return CauseCandidate(
        code=code,
        label=CAUSE_LABELS[code],
        confidence=max(0, min(confidence, 1)),
        basis_zh=basis,
    )


def _fallback_evidence(context: WrongAnswerContext) -> AgentOpinion:
    detail = context.stored_explanation or (
        f"正确答案 {context.correct_answer} 与原文证据一致；用户选择了 {context.user_answer}。"
    )
    evidence = [value for value in [context.stored_evidence, context.correct_text] if value]
    return AgentOpinion(
        agent="evidence",
        title=ROLE_TITLES["evidence"],
        finding_zh=detail[:800],
        evidence=evidence[:4],
        causes=[_candidate("distractor_trap", 0.58, "用户答案与标准答案不同，需核对两者限定条件。")],
        suggestions=["把正确项和所选项逐词对照，圈出主语、范围、程度、因果或时间差异。"],
        confidence=0.58,
        used_model=False,
    )


def _fallback_skill(context: WrongAnswerContext) -> AgentOpinion:
    mappings = {
        "part_of_speech": "part_of_speech", "collocation": "collocation",
        "paraphrase": "paraphrase_gap", "information_location": "evidence_mislocation",
        "paragraph_gist": "main_idea", "detail": "evidence_mislocation",
        "inference": "inference", "main_idea": "main_idea",
        "author_attitude": "author_attitude", "vocabulary_in_context": "vocabulary",
        "conditional_sentence": "grammar_syntax", "implicit_meaning": "inference",
        "sound_mapping": "sound_mapping", "connected_speech": "connected_speech",
    }
    code = next((mappings[tag] for tag in context.ability_tags if tag in mappings), "question_strategy")
    return AgentOpinion(
        agent="skill",
        title=ROLE_TITLES["skill"],
        finding_zh=f"本题标记的能力点为 {('、'.join(context.ability_tags) or '未标记')}，当前更值得复核“{CAUSE_LABELS[code]}”。",
        evidence=[f"题型：{context.exercise_type}", *(context.ability_tags[:3])],
        causes=[_candidate(code, 0.62 if context.ability_tags else 0.45, "由题型与能力标签映射得到的本题候选原因。")],
        suggestions=["先口述从原文证据到正确答案的两步推理，再做一道同能力点的新题验证。"],
        confidence=0.62 if context.ability_tags else 0.45,
        used_model=False,
    )


def _fallback_behavior(context: WrongAnswerContext) -> AgentOpinion:
    behavior = context.behavior
    facts = [f"{key}：{value}" for key, value in behavior.items() if value is not None]
    cause = "insufficient_evidence"
    finding = "现有行为记录只能描述本次过程，不能单独确定认知错因。"
    confidence = 0.35
    if context.module == "listening" and context.probe_trace:
        outcomes = "；".join(str(row.get("outcome", "")) for row in context.probe_trace)
        facts.append(outcomes)
        if "看原文后答对" in outcomes:
            cause, confidence = "sound_mapping", 0.72
            finding = "看原文后能够改对，听音到文字/词义的转换是较强候选原因，但重复作答也可能有帮助。"
        elif "重听后答对" in outcomes:
            cause, confidence = "attention", 0.62
            finding = "重听后改对说明第一次信息提取未完成；注意或处理速度是候选原因，尚不能二选一。"
        elif "看原文后仍未答对" in outcomes:
            cause, confidence = "grammar_syntax", 0.65
            finding = "文字辅助后仍未答对，困难更可能位于句意理解或选项推理，而不只是听音辨词。"
    return AgentOpinion(
        agent="behavior",
        title=ROLE_TITLES["behavior"],
        finding_zh=finding,
        evidence=facts[:4],
        causes=[_candidate(cause, confidence, "依据已记录的作答行为；没有记录的过程不作推断。")],
        suggestions=["完成一次不看答案的对照复测，再比较首次作答、重听和文字辅助后的变化。"],
        confidence=confidence,
        used_model=False,
    )


def _fallback_coach(context: WrongAnswerContext) -> AgentOpinion:
    if context.module == "listening":
        suggestions = [
            "只重听关键句，先写下听到的关键词，再对照原文标出漏听的连读、弱读和否定词。",
            "隐藏原文重听一次，用一句中文复述信息关系，再重新排除干扰项。",
            "换一段同题型材料，只播放一次完成迁移验证。",
        ]
    else:
        suggestions = [
            "回到证据句，圈出题干和原文中的同义替换，并写出正确项成立的唯一条件。",
            "给所选干扰项标记错误类型：无中生有、范围扩大、因果倒置或答非所问。",
            "换一道同能力点题，限时完成定位—释义—排除三步并复盘。",
        ]
    return AgentOpinion(
        agent="coach", title=ROLE_TITLES["coach"],
        finding_zh="训练应先修复本题的证据链，再用新材料验证是否能够迁移。",
        evidence=[f"本题类型：{context.exercise_type}"],
        causes=[_candidate("question_strategy", 0.48, "建议层不能独立确认根因，因此只标记策略候选。")],
        suggestions=suggestions, confidence=0.55, used_model=False,
    )


FALLBACKS: dict[str, Callable[[WrongAnswerContext], AgentOpinion]] = {
    "evidence": _fallback_evidence,
    "skill": _fallback_skill,
    "behavior": _fallback_behavior,
    "coach": _fallback_coach,
}


async def run_specialists(context: WrongAnswerContext) -> list[AgentOpinion]:
    """Run four independent roles concurrently; replace failed roles safely."""

    roles = ("evidence", "skill", "behavior", "coach")
    results = await asyncio.gather(
        *(_ask_agent(role, context) for role in roles), return_exceptions=True
    )
    opinions: list[AgentOpinion] = []
    for role, result in zip(roles, results):
        if isinstance(result, BaseException):
            opinions.append(FALLBACKS[role](context))
        else:
            opinions.append(result)
    return opinions
