"""Build the pronunciation catalogue from the existing CET books and CMUdict."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
from pathlib import Path

IPA = dict(
    zip(
        [
            "AA",
            "AE",
            "AH",
            "AO",
            "AW",
            "AY",
            "B",
            "CH",
            "D",
            "DH",
            "EH",
            "ER",
            "EY",
            "F",
            "G",
            "HH",
            "IH",
            "IY",
            "JH",
            "K",
            "L",
            "M",
            "N",
            "NG",
            "OW",
            "OY",
            "P",
            "R",
            "S",
            "SH",
            "T",
            "TH",
            "UH",
            "UW",
            "V",
            "W",
            "Y",
            "Z",
            "ZH",
        ],
        [
            "ɑ",
            "æ",
            "ʌ",
            "ɔ",
            "aʊ",
            "aɪ",
            "b",
            "tʃ",
            "d",
            "ð",
            "ɛ",
            "ɝ",
            "eɪ",
            "f",
            "ɡ",
            "h",
            "ɪ",
            "i",
            "dʒ",
            "k",
            "l",
            "m",
            "n",
            "ŋ",
            "oʊ",
            "ɔɪ",
            "p",
            "ɹ",
            "s",
            "ʃ",
            "t",
            "θ",
            "ʊ",
            "u",
            "v",
            "w",
            "j",
            "z",
            "ʒ",
        ],
    )
)
VOWELS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"}
ONSETS = {
    tuple(v.split())
    for v in [
        "P R",
        "B R",
        "T R",
        "D R",
        "K R",
        "G R",
        "F R",
        "TH R",
        "SH R",
        "P L",
        "B L",
        "K L",
        "G L",
        "F L",
        "S L",
        "S M",
        "S N",
        "S P",
        "S T",
        "S K",
        "S W",
        "T W",
        "K W",
        "S P R",
        "S T R",
        "S K R",
        "S P L",
        "S K W",
        "P Y",
        "B Y",
        "F Y",
        "V Y",
        "K Y",
        "G Y",
        "M Y",
        "H Y",
    ]
}

# US pronunciation equivalents for British spellings in the CET word lists.
ALIASES = dict(
    pair.split(":")
    for pair in [
        "dishonour:dishonor",
        "aeroplane:airplane",
        "gramme:gram",
        "analyse:analyze",
        "flavour:flavor",
        "waggon:wagon",
        "cigaret:cigarette",
        "vapour:vapor",
        "favourable:favorable",
        "reflexion:reflection",
        "gaol:jail",
        "jewellery:jewelry",
        "dependant:dependent",
        "paralyse:paralyze",
        "vigour:vigor",
        "offence:offense",
        "pyjamas:pajamas",
        "pedlar:peddler",
        "world-wide:worldwide",
        "nought:naught",
        "accessary:accessory",
    ]
)
# Explicit supplementary entries; provenance is kept separate from CMUdict.
SUPPLEMENT = {
    "aviate": "EY1 V IY0 EY2 T",
    "groundlessly": "G R AW1 N D L AH0 S L IY0",
    "toothache": "T UW1 TH EY2 K",
    "reframe": "R IY0 F R EY1 M",
    "groundsheet": "G R AW1 N D SH IY2 T",
    "advocator": "AE1 D V AH0 K EY2 T ER0",
    "impermanency": "IH0 M P ER1 M AH0 N AH0 N S IY0",
    "postgraduate": "P OW2 S T G R AE1 JH UW0 AH0 T",
    "impermanent": "IH0 M P ER1 M AH0 N AH0 N T",
    "expressiveness": "IH0 K S P R EH1 S IH0 V N AH0 S",
    "repave": "R IY0 P EY1 V",
    "maths": "M AE1 TH S",
    "preposition": "P R EH2 P AH0 Z IH1 SH AH0 N",
    "up-to-date": "AH2 P T AH0 D EY1 T",
    "systematical": "S IH2 S T AH0 M AE1 T IH0 K AH0 L",
    "remonstrate": "R IH0 M AA1 N S T R EY2 T",
    "proximately": "P R AA1 K S AH0 M AH0 T L IY0",
    "preindustrial": "P R IY2 IH0 N D AH1 S T R IY0 AH0 L",
    "aspirational": "AE2 S P ER0 EY1 SH AH0 N AH0 L",
    "untiring": "AH0 N T AY1 ER0 IH0 NG",
    "immersive": "IH0 M ER1 S IH0 V",
    "fearlessly": "F IH1 R L AH0 S L IY0",
    "regenerative": "R IH0 JH EH1 N ER0 AH0 T IH0 V",
    "subscript": "S AH1 B S K R IH2 P T",
    "southwards": "S AW1 TH W ER0 D Z",
    "faultless": "F AO1 L T L AH0 S",
    "tradesman": "T R EY1 D Z M AH0 N",
    "motorway": "M OW1 T ER0 W EY2",
    "destine": "D EH1 S T IH0 N",
    "gramophone": "G R AE1 M AH0 F OW2 N",
    "workpiece": "W ER1 K P IY2 S",
    "entreat": "IH0 N T R IY1 T",
}


def phonetic(phones: list[str]) -> str:
    """Broad US IPA, syllable onsets split by the maximal legal onset rule."""
    bases = [re.sub(r"\d", "", p) for p in phones]
    nuclei = [i for i, p in enumerate(bases) if p in VOWELS]
    starts = [0]
    for left, right in itertools.pairwise(nuclei):
        start = right
        for i in range(left + 1, right):
            cluster = tuple(bases[i:right])
            if len(cluster) == 1 and cluster[0] != "NG" or cluster in ONSETS:
                start = i
                break
        starts.append(start)
    parts = []
    for syllable, (start, end) in enumerate(zip(starts, starts[1:] + [len(phones)])):
        stress = next((p[-1] for p in phones[start:end] if p[-1:].isdigit()), "0")
        marker = "ˈ" if stress == "1" and len(nuclei) > 1 else "ˌ" if stress == "2" else ""
        symbols = [
            ("ə" if p == "AH0" else "ɚ" if p == "ER0" else IPA.get(re.sub(r"\d", "", p), ""))
            for p in phones[start:end]
        ]
        parts.append(marker + "".join(symbols))
    return ".".join(parts)


def build(project: Path, dictionary: Path):
    lexicon: dict[str, list[list[str]]] = {}
    for line in dictionary.read_text(encoding="utf-8").splitlines():
        parts = line.split("#", 1)[0].split()
        if len(parts) < 2:
            continue
        word = re.sub(r"\(\d+\)$", "", parts[0]).lower()
        if all(re.sub(r"\d", "", p) in IPA for p in parts[1:]):
            lexicon.setdefault(word, []).append(parts[1:])
    entries = {}
    missing = []
    for book in ("cet4", "cet6"):
        for line in (
            (project / "frontend/static" / f"words-{book}.txt")
            .read_text(encoding="utf-8-sig")
            .splitlines()
        ):
            raw, _, zh = line.partition("\t")
            en = raw.strip().lower()
            if not re.fullmatch(r"[a-z]+(?:[-'][a-z]+)*", en):
                continue
            variants = lexicon.get(en, []) or lexicon.get(ALIASES.get(en, ""), [])
            provenance = "CMUdict" if en in lexicon else "CMUdict spelling equivalent"
            if not variants and en in SUPPLEMENT:
                variants = [SUPPLEMENT[en].split()]
                provenance = "CET supplementary lexicon"
            if not variants:
                missing.append({"book": book, "en": en})
            phones = variants[0] if variants else []
            entry = entries.setdefault(
                en,
                {
                    "en": en,
                    "zh": zh.strip(),
                    "books": [],
                    "ipa": phonetic(phones) if phones else "",
                    "phones": phones,
                    "variants": variants,
                    "syllable_count": sum(p[-1:].isdigit() for p in phones),
                    "phonetic_source": provenance,
                    "reference_id": "zira-us-1-" + hashlib.sha256(en.encode()).hexdigest()[:16],
                    "reference_voice": "Microsoft Zira Desktop",
                    "accent": "en-US",
                    "category": "多音节"
                    if sum(p[-1:].isdigit() for p in phones) > 2
                    else "基础发音",
                },
            )
            entry["books"].append(book)
            entry.setdefault("definitions", {})[book] = zh.strip()
    out = project / "speech_service/word_assets"
    out.mkdir(exist_ok=True)
    payload = {
        "version": "cet-word-catalog-1.0",
        "dictionary": "CMUdict",
        "source": "https://github.com/cmusphinx/cmudict",
        "dictionary_sha256": hashlib.sha256(dictionary.read_bytes()).hexdigest(),
        "items": list(entries.values()),
    }
    (out / "catalog.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "unique_words": len(entries),
                "cet4": sum("cet4" in e["books"] for e in entries.values()),
                "cet6": sum("cet6" in e["books"] for e in entries.values()),
                "phonetic_words": sum(bool(e["phones"]) for e in entries.values()),
                "missing": missing,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dictionary", type=Path)
    args = parser.parse_args()
    build(Path(__file__).resolve().parents[1], args.dictionary)
