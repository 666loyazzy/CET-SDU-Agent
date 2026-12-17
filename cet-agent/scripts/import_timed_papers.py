"""Import the public RSB Word/MP3 bundle for 2025-12 and 2026-06.

Run from the project root: python -m scripts.import_timed_papers /path/to/bundle [--download]
The parser targets this specific layout. A parser/layout error aborts the batch.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import shutil
from pathlib import Path
from zipfile import ZipFile

import httpx
from defusedxml import ElementTree

from backend.db.models import TimedExamPaper
from backend.db.session import async_session_factory, engine
from backend.timed_exam.papers import audio_dir, measure_audio
from backend.timed_exam.service import LISTENING_LAYOUTS, SECTION_LABELS

# Last answer pause before sections B and C, measured against these recordings.
# Leave a fraction of a second of silence before the next spoken direction.
SESSIONS = ("2026-06", "2025-12")
BREAKS = {
    "cet4_2025-12-1": (1369.025, 395.0, 786.4),
    "cet4_2025-12-2": (1423.987, 447.5, 849.9),
    "cet6_2025-12-1": (1543.245, 420.8, 809.6),
    "cet6_2025-12-2": (1554.413, 429.8, 834.4),
    "cet4_2026-06-1": (1430.140, 431.1, 838.7),
    "cet4_2026-06-2": (1403.577, 414.8, 801.6),
    "cet6_2026-06-1": (1495.806, 407.5, 795.9),
    "cet6_2026-06-2": (1587.409, 421.5, 835.0),
}
ROOT = "https://rsbenglish.com/downloads"


def paragraphs(path: Path) -> list[str]:
    with ZipFile(path) as doc:
        root = ElementTree.fromstring(doc.read("word/document.xml"))
    lines = [
        "".join(t.text or "" for t in p.findall(".//{*}t")).strip()
        for p in root.findall(".//{*}p")
    ]
    return [line for line in lines if line]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def split_options(text: str, letters: str = "ABCD"):
    parts = re.split(r"([A-O])\)", text)
    require("".join(parts[1::2]) == letters and all(v.strip() for v in parts[2::2]),
            f"选项缺失或顺序错误，应为 {letters}")
    return parts[0].strip(), dict(zip(letters, (part.strip() for part in parts[2::2])))


def question(number, stem, keys, options=None, passage=1):
    key = keys[number]
    if options:
        require(key in options, f"第 {number} 题答案不在选项中")
    return {"id": f"q-{number}", "q_no": number, "passage_index": passage,
            "stem": stem, "options": options, "answer": key}


def choices(text, start, count, keys, passage=1):
    parts = re.split(r"(?m)^(\d{1,2})\.\s*", text)
    require(list(map(int, parts[1::2])) == list(range(start, start + count)),
            f"从第 {start} 题起的题号不连续")
    items = []
    for number, body in enumerate(parts[2::2], start):
        stem, options = split_options(body)
        require(number <= 25 or stem, f"第 {number} 题缺少问题")
        items.append(question(number, stem, keys, options, passage))
    return parts[0].strip(), items


def reading(lines, keys):
    a = lines.index("Section A", 8)
    b = lines.index("Section B", a)
    c = lines.index("Section C", b)
    bank_start = next(i for i in range(a + 2, b) if lines[i].startswith("A)"))
    text = "\n\n".join(lines[a+2:bank_start])
    blanks = re.findall(r"__(\d+)__", text)
    require(list(map(int, blanks)) == list(range(26, 36)), "选词题号不完整")
    _, bank = split_options(" ".join(lines[bank_start:b]), "ABCDEFGHIJKLMNO")
    require(all(keys[int(n)] in bank for n in blanks), "选词答案缺失")
    cloze = {
        "id": "cloze", "type": "banked_cloze", "title": "Section A",
        "instruction": lines[a+1],
        "content": {"passages": [{"label": "Section A", "text": text}],
                    "word_bank": list(bank.values())},
        "questions": [question(int(n), f"Blank {n}", keys) for n in blanks],
    }
    paragraphs = [{"label": p[0], "text": p[2:].strip()} for p in lines[b+3:c-10]]
    labels = "".join(p["label"] for p in paragraphs)
    require(labels == "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(labels)] and all(p["text"] for p in paragraphs),
            "匹配段落不完整")
    questions = []
    for i, line in enumerate(lines[c-10:c], 36):
        require(line.startswith(f"{i}.") and keys[i] in labels, f"匹配题 {i} 不完整")
        questions.append(question(i, line.split(".", 1)[1].strip(), keys))
    matching = {
        "id": "matching", "type": "paragraph_matching", "title": lines[b+2],
        "instruction": lines[b+1], "content": {"passages": paragraphs},
        "questions": questions,
    }
    passages, questions = [], []
    second = lines.index("Passage Two", c)
    for index, start, end in [(1, lines.index("Passage One", c), second), (2, second, len(lines)-3)]:
        body, qs = choices("\n".join(lines[start+2:end]), 41 + 5 * index, 5, keys, index)
        require(len(body.split()) > 150, "仔细阅读正文缺失")
        passages.append({"label": lines[start], "text": body})
        questions.extend(qs)
    careful = {
        "id": "careful", "type": "careful_reading", "title": "Section C",
        "instruction": lines[c+1], "content": {"passages": passages}, "questions": questions,
    }
    return {"sections": [cloze, matching, careful]}


def store_audio(path: Path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    target = audio_dir() / f"{digest}.mp3"
    if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        shutil.copyfile(path, target)
    return {"file": target.name, "bytes": target.stat().st_size, "duration": measure_audio(target)}


def listening(directory, track, level, keys):
    lines = paragraphs(directory / f"{track}-original.docx")
    items = lines[lines.index("Section A")+1:lines.index("Section A", 8)-1]
    ranges = [list(map(int, re.findall(r"\d+", s))) for s in items if s.startswith("Questions")]
    require(len(ranges) == len(LISTENING_LAYOUTS[level]), "听力题组数量不匹配")
    body = "\n".join(s for s in items if not s.startswith(("Section", "Questions", "Directions")))
    _, qs = choices(body, 1, 25, keys)
    pages, counts, first = [], {}, 0
    for i, (kind, size) in enumerate(LISTENING_LAYOUTS[level], 1):
        require(ranges[i-1] == [first+1, first+size], "听力题号与录音分段不匹配")
        counts[kind] = counts.get(kind, 0) + 1
        pages.append({"id": i, "section": kind, "section_label": SECTION_LABELS[kind],
                      "index_in_section": counts[kind], "questions": qs[first:first+size]})
        first += size
    recording = store_audio(directory / f"{track}.mp3")
    duration, *offsets = BREAKS[track]
    require(abs(recording["duration"] - duration) < .1, f"{track} 录音时长不匹配")
    recording["section_offsets"] = offsets
    return {"passages": pages, "recording": recording}


def complete(directory, level, term, number):
    paper_id = f"{level}_{term}-{number}"
    track = f"{level}_{term}-{1 if number == 3 else number}"
    lines = paragraphs(directory / f"{paper_id}-original.docx")
    analysis = paragraphs(directory / f"{paper_id}-analysis.docx")
    year, month = term.split("-")
    title = f"{year}年{int(month)}月"
    grade = "四级" if level == "cet4" else "六级"
    require(all(title in t and grade in t and f"第{number}套" in t for t in (lines[0], analysis[0])),
            f"{paper_id} 题目与答案版本不一致")
    idx = analysis.index("客观题答案速查")
    keys = {int(n): v for n, v in re.findall(r"\b(\d+) ([A-Z])\b", " ".join(analysis[idx+1:idx+7]))}
    require(set(keys) == set(range(1, 56)), f"{paper_id} 参考答案不完整")
    if number == 3:
        require(any("第1套" in s and "共用" in s for s in lines[:11]), "听力套号不清楚")
    require("Writing" in lines[1] and "Translation" in lines[-3] and len(lines[-1]) > 100,
            "作文或翻译缺失")
    writing = " ".join(lines[2:next(i for i, s in enumerate(lines) if "Listening Comprehension" in s)])
    require(len(writing) > 100, "作文题干缺失")
    content = {"writing": {"prompt": writing}, "listening": listening(directory, track, level, keys),
               "reading": reading(lines, keys),
               "translation": {"instruction": lines[-2], "prompt": lines[-1]}}
    # IDs identify prior exposure only. Always grade with this paper's own key.
    from backend.timed_exam.local_papers import available
    for module, groups, prefix in (("listening", content["listening"]["passages"], "l"),
                                   ("reading", content["reading"]["sections"], "r")):
        variant = 1 if module == "listening" and number == 3 else number
        archive = available(level).get(variant) if term == "2025-12" else None
        for i, group in enumerate(groups):
            mid = (archive[module + "_ids"][i] if archive else
                   int(f"9{level[-1]}{year}{month}{variant}{i:02d}"))
            group["source"] = "exam"
            for q in group["questions"]:
                q["id"] = f"{prefix}-{mid}-{q['q_no']}"
    sources = [f"{ROOT}/original/{paper_id}.docx", f"{ROOT}/analysis/{paper_id}.docx",
               f"{ROOT}/audio/{track}.mp3"]
    if number == 3:
        sources.append(f"{ROOT}/original/{track}.docx")
    details = {}
    for i, line in enumerate(analysis):
        match = re.match(r"^第(\d+)题\s*答案\s*([A-Z])", line)
        if match:
            no, letter = match.groups()
            require(no not in details and keys[int(no)] == letter, f"{paper_id} 第{no}题答案冲突")
            details[no] = {"basis": analysis[i+1], "explanation": analysis[i+2]}
    require(set(details) == set(map(str, keys)), f"{paper_id} 解析缺失")
    content["review"] = {
        "questions": details,
        "writing": analysis[analysis.index("写作参考与讲解")+1:analysis.index("听力逐题解析")],
        "translation": analysis[analysis.index("翻译参考与三步讲解")+1:],
        "notes": analysis[2:idx],
    }
    return content, sources


def download(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=90, follow_redirects=True) as client:
        for track in BREAKS:
            files = [(f"{ROOT}/audio/{track}.mp3", f"{track}.mp3")]
            papers = [track, track[:-1]+"3"] if track.endswith("-1") else [track]
            for name in papers:
                for role in ("original", "analysis"):
                    files.append((f"{ROOT}/{role}/{name}.docx", f"{name}-{role}.docx"))
            for url, filename in files:
                target = directory / filename
                if not target.exists():
                    response = client.get(url)
                    response.raise_for_status()
                    target.write_bytes(response.content)


async def run(directory):
    audio_dir().mkdir(parents=True, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(TimedExamPaper.__table__.create, checkfirst=True)
    async with async_session_factory() as db:
        for level in ("cet4", "cet6"):
            for term in SESSIONS:
                year, month = map(int, term.split("-"))
                for number in (1, 2, 3):
                    paper_id = f"{level}_{term}-{number}"
                    content, sources = complete(directory, level, term, number)
                    row = await db.get(TimedExamPaper, paper_id)
                    if not row:
                        row = TimedExamPaper(id=paper_id, level=level, exam_year=year,
                                             exam_month=month, set_no=number)
                        db.add(row)
                    row.content_json = json.dumps(content, ensure_ascii=False)
                    row.sources_json = json.dumps(sources, ensure_ascii=False)
                    row.incomplete_reason = None
                    print(paper_id, "完整")
        await db.commit()
    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--download", action="store_true", help="Fetch missing source files")
    args = parser.parse_args()
    if args.download:
        download(args.directory)
    asyncio.run(run(args.directory))
