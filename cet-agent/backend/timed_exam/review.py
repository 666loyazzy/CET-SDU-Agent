"""Post-exam projection from a frozen session, independent of future catalogue updates."""
import json

from backend.db.models import TimedExamSession

READING_LABELS = {"banked_cloze": "选词填空", "paragraph_matching": "段落匹配",
                  "careful_reading": "仔细阅读"}


def build_review(exam: TimedExamSession) -> dict:
    content = json.loads(exam.content_json)
    responses = json.loads(exam.response_json)
    review = content.get("review", {})
    spent = responses.get("_spent_ms")
    parts = []
    listening = content["listening"]
    recording = listening.get("recording")
    offsets = iter([0, *recording["section_offsets"]]) if recording else None
    section, offset = None, 0
    for module, groups in (("listening", listening["passages"]),
                           ("reading", content["reading"]["sections"])):
        for group in groups:
            part = {"module": module, "questions": []}
            if module == "listening":
                if offsets and group["section"] != section:
                    section, offset = group["section"], next(offsets, 0)
                pid = 1 if recording else group["id"]
                part.update(label=group["section_label"], offset=offset,
                            transcript=group.get("transcript"),
                            audio_url=f"/api/timed-exams/{exam.id}/audio/{pid}")
            else:
                part.update(label=READING_LABELS.get(group["type"], "阅读"),
                            content=group["content"])
            for q in group["questions"]:
                no = str(q["q_no"])
                details = review.get("questions", {}).get(no, {})
                part["questions"].append({
                    "no": int(no), "stem": q.get("stem") or "", "options": q.get("options"),
                    "chosen": responses.get(module, {}).get(no, ""),
                    "answer": q["answer"], "passage": q.get("passage_index"),
                    "basis": details.get("basis") or q.get("evidence") or "",
                    "explanation": details.get("explanation") or q.get("explanation_zh") or "",
                    "spent_ms": spent.get(no, 0) if spent is not None and module == "reading" else None,
                })
            parts.append(part)
    result = {"parts": parts, "notes": review.get("notes", [])}
    for key in ("writing", "translation"):
        result[key] = {"prompt": content[key]["prompt"], "answer": responses.get(key, ""),
                       "analysis": review.get(key, [])}
    result["translation"]["spent_ms"] = spent.get("translation", 0) if spent is not None else None
    return result
