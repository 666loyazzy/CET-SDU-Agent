"""Parse a CET listening exam-set directory into structured passages + questions.

Input layout (one exam set):
    25.12.六级第一套/
        2025.12六级听力第1套.mp3
        25.12.六级第一套听力原文.txt   (or "...听力材料.txt" — CET-4 wording)
        25.12.六级第一套听力题目.txt
        答案.txt                        (optional; user drops it in)
        <anything else>                 (pdf etc., ignored)

The transcript file carries: passage marker, body, then a `Question:` block
listing the stems. The questions file carries the A/B/C/D options only. We
join by q_no. Answers, if the user provides a `答案.txt`, are merged too.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

# -- Exam directory name --------------------------------------------------

_DIR_NAME_RE = re.compile(
    r"^(?P<yy>\d{2})\.(?P<mm>\d{1,2})\.(?P<lvl>四|六)级第"
    r"(?P<set>一|二|三|四|五|六|七|八|九|十)套$"
)
_CN_NUM = {c: i + 1 for i, c in enumerate("一二三四五六七八九十")}


def parse_exam_dir_name(name: str) -> dict[str, Any]:
    m = _DIR_NAME_RE.match(name)
    if not m:
        raise ValueError(f"invalid exam dir name: {name!r}")
    return {
        "exam_year": 2000 + int(m["yy"]),
        "exam_month": int(m["mm"]),
        "level": "cet4" if m["lvl"] == "四" else "cet6",
        "set_no": _CN_NUM[m["set"]],
    }


# -- Transcript ------------------------------------------------------------

SECTION_MAP = {
    "News Report": "news",
    "Conversation": "conversation",
    "Passage": "passage",
    "Recording": "recording",
    "Lecture": "lecture",
}

_SPLIT_RE = re.compile(r"\n\s*-{5,}\s*\n")
_HEAD_RE = re.compile(
    r"^\s*(?P<kind>News Report|Conversation|Passage|Recording|Lecture)\s+"
    r"(?P<idx>\d+)\s*$",
    re.MULTILINE,
)
_QUESTION_SPLIT_RE = re.compile(r"\n\s*Question\s*:?\s*\n", re.IGNORECASE)
_Q_LINE_RE = re.compile(r"^\s*(?P<no>\d+)\s*[\.、]\s*(?P<stem>.+?)\s*$")
_SPEAKER_RE = re.compile(r"^\s*[MW]\s*:", re.MULTILINE)


def parse_transcript(text: str) -> list[dict[str, Any]]:
    segments = [s.strip() for s in _SPLIT_RE.split(text) if s.strip()]
    section_idx: dict[str, int] = defaultdict(int)
    out: list[dict[str, Any]] = []
    for seg in segments:
        head = _HEAD_RE.match(seg)
        if not head:
            continue
        section = SECTION_MAP[head["kind"]]
        body = seg[head.end():].lstrip("\n")
        parts = _QUESTION_SPLIT_RE.split(body, maxsplit=1)
        if len(parts) == 2:
            transcript, q_block = parts[0].strip(), parts[1].strip()
        else:
            transcript, q_block = body.strip(), ""
        questions: list[dict[str, Any]] = []
        for line in q_block.splitlines():
            m = _Q_LINE_RE.match(line)
            if m:
                questions.append({"q_no": int(m["no"]), "stem": m["stem"].strip()})
        section_idx[section] += 1
        out.append({
            "section": section,
            "index_in_section": section_idx[section],
            "transcript": transcript,
            "speakers": "dual" if _SPEAKER_RE.search(transcript) else "single",
            "questions": questions,
        })
    return out


# -- Options file ----------------------------------------------------------

# Matches lines that start a new question, e.g. `1. A) At the gate...` or
# `**1. A) At the gate...**`. We deliberately allow leading `**` because the
# CET-6 answer keys mark question numbers with bold headings we still want to
# skip. The section-header line `### Section A` is caught by the `#` prefix.
_Q_OPT_HEAD_RE = re.compile(
    r"^\s*\*{0,2}(?P<no>\d+)\s*[\.、]\s*(?P<letter>[A-D])\)\s*(?P<text>.+?)\*{0,2}\s*$"
)
_OPT_LINE_RE = re.compile(
    r"^\s*\*{0,2}(?P<letter>[A-D])\)\s*(?P<text>.+?)\*{0,2}\s*$"
)


def parse_questions_file(text: str) -> dict[int, dict[str, str]]:
    out: dict[int, dict[str, str]] = {}
    current_q: int | None = None
    current_opts: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        # skip "Questions X to Y are based on..." headers
        if re.match(r"^\s*\*{0,2}Questions?\s+\d+", line):
            continue
        head = _Q_OPT_HEAD_RE.match(line)
        if head:
            if current_q is not None:
                out[current_q] = current_opts
            current_q = int(head["no"])
            current_opts = {head["letter"]: head["text"].strip()}
            continue
        opt = _OPT_LINE_RE.match(line)
        if opt and current_q is not None:
            current_opts[opt["letter"]] = opt["text"].strip()
    if current_q is not None:
        out[current_q] = current_opts
    return out


# -- Answers file (optional) ----------------------------------------------

_ANS_LINE_RE = re.compile(r"^\s*(?P<no>\d+)\s*[\.、,:：)\s]+\s*(?P<letter>[A-D])\s*$")


def parse_answers_file(text: str) -> dict[int, str]:
    out: dict[int, str] = {}
    for raw in text.splitlines():
        m = _ANS_LINE_RE.match(raw)
        if m:
            out[int(m["no"])] = m["letter"].upper()
    return out


# -- Entry point ----------------------------------------------------------

def _find(paths: list[Path], *keywords: str) -> Path | None:
    for p in paths:
        if any(k in p.name for k in keywords):
            return p
    return None


def parse_exam_set(exam_dir: Path) -> dict[str, Any]:
    meta = parse_exam_dir_name(exam_dir.name)
    mp3s = sorted(exam_dir.glob("*.mp3"))
    if not mp3s:
        raise FileNotFoundError(f"no mp3 found in {exam_dir}")
    audio_path = mp3s[0]

    txts = sorted(exam_dir.glob("*.txt"))
    trans_file = _find(txts, "听力材料", "听力原文")
    quest_file = _find(txts, "听力题目")
    ans_file = _find(txts, "答案")

    if trans_file is None:
        raise FileNotFoundError(f"missing transcript txt in {exam_dir}")
    if quest_file is None:
        raise FileNotFoundError(f"missing questions txt in {exam_dir}")

    passages = parse_transcript(trans_file.read_text(encoding="utf-8"))
    options = parse_questions_file(quest_file.read_text(encoding="utf-8"))
    answers = parse_answers_file(ans_file.read_text(encoding="utf-8")) if ans_file else {}

    for p in passages:
        for q in p["questions"]:
            q["options"] = options.get(q["q_no"], {})
            q["answer"] = answers.get(q["q_no"])

    return {"meta": meta, "audio_path": str(audio_path), "passages": passages}


if __name__ == "__main__":  # quick smoke test
    import sys
    result = parse_exam_set(Path(sys.argv[1]))
    print(json.dumps(result, ensure_ascii=False, indent=2)[:2000])
