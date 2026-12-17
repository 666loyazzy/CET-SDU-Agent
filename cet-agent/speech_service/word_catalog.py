"""Shared, read-only word/reference metadata. No model or audio dependencies."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "word_assets"

PHONE_TIPS = {
    "AA": ("ɑ", "张开下颌，舌位靠后，保持一个稳定元音。"),
    "AE": ("æ", "嘴角略向两侧展开，下颌打开，舌位靠前。"),
    "AH": ("ʌ", "重读时自然张口；弱读时放松成短促的 /ə/。"),
    "AO": ("ɔ", "舌位靠后，嘴唇略圆，气流保持连贯。"),
    "AW": ("aʊ", "从开口的 /a/ 平滑滑向圆唇的 /ʊ/。"),
    "AY": ("aɪ", "从开口元音滑向 /ɪ/，两部分连成一个音节。"),
    "B": ("b", "双唇闭合后放开，声带振动。"),
    "CH": ("tʃ", "舌前部先阻住气流，再释放成摩擦声。"),
    "D": ("d", "舌尖触上齿龈后放开，声带振动。"),
    "DH": ("ð", "舌尖轻触上下齿之间，让气流通过并振动声带。"),
    "EH": ("ɛ", "舌位靠前，嘴唇放松，保持短元音。"),
    "ER": ("ɝ", "舌身略向后收，形成美式卷舌元音；弱读时缩短。"),
    "EY": ("eɪ", "从 /e/ 平滑滑向 /ɪ/，保持一个连续音节。"),
    "F": ("f", "上齿轻触下唇，让气流通过，声带保持放松。"),
    "G": ("ɡ", "舌后部接触软腭后放开，声带振动。"),
    "HH": ("h", "口形跟随后面的元音，轻轻呼气。"),
    "IH": ("ɪ", "舌位靠前而放松，发短促元音。"),
    "IY": ("i", "舌位较高、靠前，嘴角略展开。"),
    "JH": ("dʒ", "舌前部先阻气再摩擦释放，同时振动声带。"),
    "K": ("k", "舌后部接触软腭，再释放气流。"),
    "L": ("l", "舌尖轻触上齿龈，气流从舌两侧通过。"),
    "M": ("m", "双唇闭合，让声音从鼻腔通过。"),
    "N": ("n", "舌尖触上齿龈，让声音从鼻腔通过。"),
    "NG": ("ŋ", "舌后部接触软腭，让声音从鼻腔通过。"),
    "OW": ("oʊ", "从 /o/ 滑向更圆唇的 /ʊ/，平滑连接。"),
    "OY": ("ɔɪ", "从圆唇的 /ɔ/ 滑向 /ɪ/，保持一个音节。"),
    "P": ("p", "双唇闭合后释放气流，接着连到后一个音。"),
    "R": ("ɹ", "舌身略向后收，与上腭保持间隙，嘴唇微圆。"),
    "S": ("s", "舌尖靠近上齿龈，送出细而连续的气流。"),
    "SH": ("ʃ", "舌前部略向后收，嘴唇微圆，持续摩擦送气。"),
    "T": ("t", "舌尖触上齿龈，再释放气流并衔接后一个音。"),
    "TH": ("θ", "舌尖轻放齿间，让气流擦过舌面。"),
    "UH": ("ʊ", "舌位靠后，嘴唇稍圆，保持短而放松的元音。"),
    "UW": ("u", "嘴唇圆拢，舌位较高、靠后，气流连续。"),
    "V": ("v", "上齿轻触下唇，持续送气并振动声带。"),
    "W": ("w", "先圆唇，再迅速滑向后面的元音。"),
    "Y": ("j", "舌位从较高的前元音位置，迅速滑向后面的元音。"),
    "Z": ("z", "舌尖靠近上齿龈，持续摩擦送气并振动声带。"),
    "ZH": ("ʒ", "舌前部略向后收，嘴唇微圆，摩擦送气并振动声带。"),
}


@lru_cache(maxsize=1)
def catalog() -> dict[str, dict]:
    payload = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8-sig"))
    return {item["en"]: item for item in payload["items"]}


@lru_cache(maxsize=1)
def references() -> dict[str, dict]:
    path = ASSETS / "references.json"
    return json.loads(path.read_text(encoding="utf-8-sig"))["items"] if path.exists() else {}


def reference_path(word: dict) -> Path:
    return ASSETS / "references" / (word["reference_id"] + ".flac")


def detail(en: str, book: str = "cet4") -> dict | None:
    item = catalog().get(en.lower().strip())
    if item is None:
        return None
    reference = references().get(item["en"], {})
    tips = []
    for phone in item["phones"]:
        base = phone.rstrip("012")
        ipa, tip = PHONE_TIPS.get(base, (base, "先听示范，再连回整个单词。"))
        tips.append(
            {
                "phone": phone,
                "ipa": "ə" if phone == "AH0" else "ɚ" if phone == "ER0" else ipa,
                "stress": int(phone[-1]) if phone[-1:].isdigit() else None,
                "tip": tip,
            }
        )
    return {
        **item,
        "zh": item.get("definitions", {}).get(book, item["zh"]),
        "reference_sha256": reference.get("sha256", ""),
        "reference_available": bool(reference) and reference_path(item).is_file(),
        "reference_url": "/api/pronunciation/word-references/" + item["en"],
        "phoneme_tips": tips,
    }
