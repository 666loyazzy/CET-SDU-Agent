"""Reuse final review evidence without making another model call."""
from datetime import UTC, datetime


def build_diagnosis(run_id: str, essay: dict, final: dict) -> dict:
    groups = {"language": [], "task": [], "suggestion": []}
    seen = set()
    rejected = 0
    for item in final.get("evidence", []):
        if item.get("polarity") != "limits":
            continue
        quote = str(item.get("quote", "")).strip()
        explanation = str(item.get("explanation", "")).strip()
        category = item.get("category")
        if not quote or quote not in essay["essay"] or not explanation:
            rejected += 1
            continue
        key = (quote, category, explanation)
        if key in seen:
            continue
        seen.add(key)
        # Existing evidence does not distinguish lexical errors from stylistic advice.
        # Keep those observations as suggestions rather than inventing certainty.
        group = "language" if category == "grammar" else (
            "task" if category in ("task", "content", "coherence") else "suggestion")
        groups[group].append({
            "quote": quote, "explanation": explanation, "category": category,
            "severity": item.get("severity", "minor"),
            "source": "final_review", "status": "needs_review",
        })
    return {
        "id": run_id, "created_at": datetime.now(UTC).isoformat(),
        "level": essay["level"], "topic": essay["topic"], "essay": essay["essay"],
        "result": final, "groups": groups, "rejected_evidence_count": rejected,
        "note": "复用本次最终评审；原文引用已核对，问题判断仍需核对。表达建议不计为确定错误，不生成能力画像。",
    }
