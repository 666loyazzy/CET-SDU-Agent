"""Map recorded word mastery to the published CET syllabus headwords."""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path


def spelling(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip().lower().replace("’", "'")


def aliases(head: str) -> set[str]:
    head = re.sub(r"\d", "", head).replace("\U001001b3", "'")
    variants = head.split("/")
    first = variants[0]
    result: set[str] = set()
    for part in variants:
        if part.startswith("-"):
            part = first[: -len(part[1:])] + part[1:]
        forms = {part}
        while any("(" in form for form in forms):
            expanded = set()
            for form in forms:
                match = re.search(r"\(([^()]*)\)", form)
                if match:
                    expanded.add(form[:match.start()] + form[match.end():])
                    expanded.add(form[:match.start()] + match[1] + form[match.end():])
                else:
                    expanded.add(form)
            if expanded == forms:
                break
            forms = expanded
        result.update(spelling(form).rstrip(".") for form in forms if form)
    return result


@lru_cache(maxsize=1)
def syllabus() -> dict:
    return json.loads((Path(__file__).parent / "syllabus_2016.json").read_text(encoding="utf-8"))


def coverage(mastered: set[str], available: set[str], book: str) -> dict:
    data = syllabus()
    known = {spelling(word) for word in mastered}
    catalog = {spelling(word) for word in available}
    mapped = [aliases(row["head"]) for row in data["entries"]]
    count = sum(bool(forms & known) for forms in mapped)
    total = data["published_total"]
    return {
        "book": book, "scope": "cet4_and_cet6", "total": total,
        "mastered": count, "coverage": round(count / total, 6),
        "matched_catalog": sum(bool(forms & catalog) for forms in mapped),
        "mapped_entries": len(mapped), "source": data["source"],
        "counted_by": "recorded_mastery_mapped_to_syllabus_headword",
        "method": "将学习记录中已掌握的词形对照大纲词目，同形分列词目共享词形记录。",
        "mapping_note": data["mapping_note"],
    }
