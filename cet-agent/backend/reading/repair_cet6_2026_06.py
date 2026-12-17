"""Repair OCR artefacts in the supplied 2026-06 CET-6 reading export.

The source PDF is a scan.  The first normalization pass occasionally joined
page footers or the next section into the last question on a page.  This
small, deterministic repair keeps the normalized export reproducible and is
safe to run repeatedly before importing it with ``import_exam``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def _exercise(payload: dict, set_no: int, exercise_type: str) -> dict:
    for item in payload["exercises"]:
        if item["set_no"] == set_no and item["exercise_type"] == exercise_type:
            return item
    raise KeyError((set_no, exercise_type))


def _questions(item: dict) -> dict[int, dict]:
    return {q["q_no"]: q for q in item["questions"]}


def repair(payload: dict) -> dict:
    # The OCR parser must never let a page footer or the next section leak into
    # a question.  Reorder options as A-D as well, so the UI is deterministic.
    for item in payload["exercises"]:
        for question in item["questions"]:
            options = question.get("options")
            if options:
                question["options"] = {
                    key: options[key] for key in "ABCD" if key in options
                }

    # Set 1, Section B: restore the clean text where OCR inserted symbols or
    # split words.  The wording is checked against the supplied page.
    matching = _exercise(payload, 1, "paragraph_matching")
    by_label = {p["label"]: p for p in matching["content"]["passages"]}
    by_label["C"]["text"] = by_label["C"]["text"].replace("Wi- Fi", "Wi-Fi").replace(". ;", ".")
    by_label["E"]["text"] = by_label["E"]["text"].replace(
        "the number of peop * who are able to live this life is growing quickly And in a rapidly urbanising * world",
        "the number of people who are able to live this life is growing quickly. And in a rapidly urbanising world",
    )
    by_label["F"]["text"] = by_label["F"]["text"].replace("expat ”", "expat”")
    by_label["I"]["text"] = (
        "“A fellow nomad posted quite a funny but honest message on Twitter a few days ago "
        "that stuck with me: ‘It’s funny that digital nomads spend 16 hours to fly to the "
        "other side of the world to sit in Starbucks,’ and it’s completely true,” Adams said. "
        "“When you're a digital nomad, you don’t actually have as much freedom as most people "
        "think you do. We have deadlines, we all have people relying on us and a mouth (or two) "
        "that needs to be fed. It’s nice to be able to work anywhere in the world but it’s not "
        "without its challenges.”"
    )
    q = _questions(matching)
    q[45]["stem"] = (
        "Interactions with local people and institutions provide nomads with far more "
        "cultural information than a visit to the national museum."
    )

    # Set 1, Section C: page 7 continues the first passage.  It was truncated
    # at “many” in the initial OCR export.
    careful = _exercise(payload, 1, "careful_reading")
    if "Safeguarding means more than the avoidance of physical threat." not in careful["content"]["passages"][0]["text"]:
        careful["content"]["passages"][0]["text"] += (
            " professionals as well as parents are confused and uncertain. The health secretary, "
        "Matt Hancock, wants official guidelines on time and age limits. This idea has the virtue "
        "of simplicity, though some experts question its effects and call for a greater degree of "
        "differentiation, arguing that time online by itself is not a bad thing and it all depends "
        "on what you are doing. Also due this year is information commissioner Elizabeth Denham’s "
        "Age Appropriate Design Code, covering the use of children’s personal data. Both initiatives "
        "are welcome. But the government is playing catch-up. Statutory regulation of the digital "
        "media giants is long overdue. The failure to protect children from data harvesting and "
        "targeted advertising thus far is as shocking as the lack of concern shown by the companies "
        "themselves with regard to children’s psychological health. Of course, social media companies "
        "are not the source of all our ills, and can offer a too-easy target for politicians keen to "
        "divert attention from inadequately resourced schools and health services. There are other "
        "reasons for the rising incidence of depression in young people, with increasing pressure to "
        "succeed in education and in life more broadly—to be famous, beautiful, rich—often cited as a "
        "source of unhappiness or anxiety which can, if aggravated by other factors, and not managed, "
            "tip into ill health. Safeguarding means more than the avoidance of physical threat."
        )
    p2 = careful["content"]["passages"][1]
    p2["text"] = p2["text"].replace("17%, At the same time", "17%. At the same time")
    p2["text"] = p2["text"].replace("many other countries, The U.S.", "many other countries. The U.S.")
    q = _questions(careful)
    q[50]["options"]["C"] = "Bad statutory regulation of digital media giants."
    q[50]["options"]["D"] = "Their parents’ educational background and life."

    # Set 2, Section B: repair symbols, names and punctuation introduced by
    # the scan/OCR (QR tagging, not GPS tagging).
    matching = _exercise(payload, 2, "paragraph_matching")
    by_label = {p["label"]: p for p in matching["content"]["passages"]}
    by_label["B"]["text"] = by_label["B"]["text"].replace(
        "place.“ We typically", "place. “We typically"
    ).replace(
        "device; a biodegradable ( \"J /: 99 | (6) ) cardboard container",
        "device: a biodegradable cardboard container",
    )
    by_label["C"]["text"] = by_label["C"]["text"].replace("Arout Asjes", "Arnout Asjes").replace(
        "GPS tagging", "QR tagging"
    )
    by_label["E"]["text"] = by_label["E"]["text"].replace("desertification .", "desertification.")
    by_label["F"]["text"] = by_label["F"]["text"].replace(
        "( what's known as * reforestation’ )", "(what's known as ‘reforestation’ )"
    ).replace("self-discipline ,", "self-discipline,")
    by_label["G"]["text"] = by_label["G"]["text"].replace("Initiative ,", "Initiative,").replace(
        "reforestation ,", "reforestation,"
    ).replace('“ You need', '“You need')
    by_label["H"]["text"] = by_label["H"]["text"].replace(
        "harvesting * non-wood products’", "harvesting ‘non-wood products’"
    )
    by_label["I"]["text"] = by_label["I"]["text"].replace("a a 455-hectare", "a 1,455-hectare").replace(
        "high- quality", "high-quality"
    )
    by_label["J"]["text"] = by_label["J"]["text"].replace("small- holder", "smallholder")
    by_label["K"]["text"] = by_label["K"]["text"].replace("“ By", "“By")
    by_label["M"]["text"] = by_label["M"]["text"].replace("330- hectare", "330-hectare").replace(
        "Refuge Bard", "Refuge Barú"
    ).replace("Bart’s former", "Barú’s former").replace(
        "decades ago; “", "decades ago: “"
    )
    q = _questions(matching)
    q[45]["stem"] = (
        "Land Life Company's operations are usually located where reforestation is "
        "impossible without human intervention."
    )

    careful = _exercise(payload, 2, "careful_reading")
    p1 = careful["content"]["passages"][0]
    p1["text"] = p1["text"].replace("use , and", "use, and").replace("those eee breaks", "those breaks")
    p2 = careful["content"]["passages"][1]
    p2["text"] = p2["text"].replace("my kids” smartphones", "my kids' smartphones")
    q = _questions(careful)
    q[46]["options"]["A"] = "Their belief about the nature of motivation."
    q[50]["options"]["D"] = "The more it is exercised, the more strengthened it gets."
    q[55]["options"]["D"] = "Online dangers are as serious as problems with teenagers’ mental health."

    # Set 3, Section B: repair obvious OCR substitutions and split words.
    matching = _exercise(payload, 3, "paragraph_matching")
    by_label = {p["label"]: p for p in matching["content"]["passages"]}
    by_label["D"]["text"] = by_label["D"]["text"].replace("habits.“", "habits. “")
    by_label["H"]["text"] = by_label["H"]["text"].replace("Orchard Toys top 10", "Orchard Toys' top 10")
    by_label["J"]["text"] = by_label["J"]["text"].replace(
        "exception, In this", "exception. In this"
    ).replace("around ,", "around,").replace("tool,", "tool.")
    by_label["L"]["text"] = by_label["L"]["text"].replace("Atsix", "At six").replace(
        "“Tt was", "“It was"
    )
    by_label["M"]["text"] = by_label["M"]["text"].replace("and 1 enjoyed", "and I enjoyed").replace(
        ". | would", ". I would"
    )
    by_label["N"]["text"] = by_label["N"]["text"].replace("Lifesayers", "Lifesavers").replace(
        "advice al a younger", "advice at a younger"
    ).replace("Wednesday ,", "Wednesday,")
    q = _questions(matching)
    q[45]["stem"] = (
        "According to one study, about 30% of parents allow their children to participate "
        "in discussions on their family finances."
    )

    careful = _exercise(payload, 3, "careful_reading")
    p1 = careful["content"]["passages"][0]
    p1["text"] = p1["text"].replace('“ AI image', '“AI image').replace("Al art", "AI art").replace(
        "As Al innovation", "As AI innovation"
    ).replace("However. since", "However, since")
    if not p1["text"].endswith("."):
        p1["text"] += "."
    p2 = careful["content"]["passages"][1]
    p2["text"] = p2["text"].replace("Historically ,", "Historically,").replace(
        "temporary “ solutions”", "temporary “solutions”"
    )
    q = _questions(careful)
    q[46]["options"]["A"] = "They claim that the use of the Stable Diffusion tool is a violation of law."
    q[50]["options"]["D"] = "It is subject to different interpretations."

    return payload


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "/private/tmp/reading_2026_06_cet6.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    repair(payload)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"repaired {path}")


if __name__ == "__main__":
    main()
