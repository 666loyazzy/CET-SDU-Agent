from __future__ import annotations

from collections import defaultdict

from backend.diagnosis.agents import run_specialists
from backend.diagnosis.schemas import (
    CAUSE_LABELS,
    AdviceItem,
    CauseCandidate,
    DiagnosisReport,
    WrongAnswerContext,
)

ROLE_WEIGHTS = {"evidence": 1.0, "skill": 1.1, "behavior": 0.9, "coach": 0.45}


def _aggregate_causes(opinions) -> list[CauseCandidate]:
    scores: dict[str, float] = defaultdict(float)
    score_limits: dict[str, float] = defaultdict(float)
    bases: dict[str, list[str]] = defaultdict(list)
    votes: dict[str, int] = defaultdict(int)
    for opinion in opinions:
        seen: set[str] = set()
        for cause in opinion.causes:
            if cause.code in seen:
                continue
            seen.add(cause.code)
            weight = ROLE_WEIGHTS[opinion.agent]
            scores[cause.code] += cause.confidence * opinion.confidence * weight
            score_limits[cause.code] += opinion.confidence * weight
            votes[cause.code] += 1
            if cause.basis_zh not in bases[cause.code]:
                bases[cause.code].append(cause.basis_zh)
    if not scores:
        return [CauseCandidate(
            code="insufficient_evidence", label=CAUSE_LABELS["insufficient_evidence"],
            confidence=0.3, basis_zh="各分析角色都没有形成可验证的错因判断。",
        )]
    ordered = sorted(scores, key=lambda code: (scores[code], votes[code]), reverse=True)
    return [CauseCandidate(
        code=code,
        label=CAUSE_LABELS[code],
        confidence=round(min(
            0.92,
            0.75 * (scores[code] / max(score_limits[code], 0.01))
            + 0.25 * (votes[code] / 4),
        ), 2),
        basis_zh="；".join(bases[code][:2])[:500],
    ) for code in ordered[:5]]


def _advice(opinions, primary: CauseCandidate) -> list[AdviceItem]:
    suggestions: list[str] = []
    for role in ("coach", "evidence", "skill", "behavior"):
        opinion = next(item for item in opinions if item.agent == role)
        for suggestion in opinion.suggestions:
            normalized = suggestion.strip()
            if normalized and normalized not in suggestions:
                suggestions.append(normalized)
    if not suggestions:
        suggestions.append("重新标出原文证据并说明正确项成立、所选项不成立的具体条件。")
    titles = ("立刻纠错", "专项练习", "迁移验证", "行为对照")
    return [AdviceItem(
        title=titles[index],
        action=text[:500],
        rationale=(
            f"针对当前首要候选原因“{primary.label}”，把判断变成可观察、可复测的步骤。"
            if index < 2 else "用新材料或对照条件验证本次判断，避免只凭一道题下结论。"
        ),
    ) for index, text in enumerate(suggestions[:4])]


async def diagnose_wrong_answer(context: WrongAnswerContext) -> DiagnosisReport:
    opinions = await run_specialists(context)
    candidates = _aggregate_causes(opinions)
    primary = candidates[0]
    model_count = sum(item.used_model for item in opinions)
    generated_by = "multi_agent" if model_count == 4 else "hybrid" if model_count >= 2 else "rule_fallback"
    dissenting = [item for item in opinions if item.causes and item.causes[0].code != primary.code]
    disagreement = ""
    if dissenting:
        alternatives = "、".join(dict.fromkeys(item.causes[0].label for item in dissenting))
        disagreement = f"各角色并未完全一致：另有角色提出 {alternatives}。建议通过下一次对照复测再确认。"
    evidence_view = next(item for item in opinions if item.agent == "evidence")
    skill_view = next(item for item in opinions if item.agent == "skill")
    limitations = [
        "这是对本次错题的补充解释，不代表稳定能力结论。",
        "支持度来自模型意见与规则加权，尚未校准为诊断准确率。",
    ]
    if not context.probe_trace:
        limitations.append("尚无重做、文字辅助或重听后的对照结果，行为归因置信度有限。")
    if not context.stored_evidence:
        limitations.append("题库未提供独立证据片段，原文定位主要依赖当前题目上下文。")
    return DiagnosisReport(
        module=context.module,
        attempt_id=context.attempt_id,
        q_no=context.q_no,
        generated_by=generated_by,
        summary_zh=(
            f"本题待核对的候选问题点是“{primary.label}”。{evidence_view.finding_zh} "
            f"从能力点看，{skill_view.finding_zh}"
        )[:1000],
        primary_cause=primary,
        candidate_causes=candidates,
        agent_views=opinions,
        advice=_advice(opinions, primary),
        next_step_zh="按“立刻纠错”完成一次后，用同题型新材料验证；本次分析仅作训练线索，不自动写入长期能力画像。",
        disagreement_note=disagreement[:500],
        limitations=limitations,
    )
