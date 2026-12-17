"""Offline translation contracts. No local keys or student data used."""

import json
import re
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.api import translation as tr
from backend.api import translation_news as news
from backend.config import TextModel
from backend.progress.trail import client_facts

library = json.loads(
    (Path(__file__).parents[1] / "vocab-frontend/src/views/translation/topics.json").read_text(
        encoding="utf8"
    )
)


@pytest.mark.parametrize("lesson", library, ids=lambda t: t["id"])
@pytest.mark.parametrize("level", ["cet4", "cet6"])
def test_study_sets(level, lesson):
    item = tr.Lesson.model_validate(lesson)
    text = "".join(s.zh for s in item.sentences[: 5 if level == "cet4" else 6])
    lo, hi = tr.LIMITS[level]
    assert lo <= len(re.findall("[一-鿿]", text)) <= hi
    assert all(t.zh in text for t in item.terms)


def mock_model(monkeypatch, *answers):
    calls = []
    queue = iter(answers)

    class Client:
        async def __aenter__(self):
            self.chat = self.completions = self
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **params):
            calls.append(params)
            result = next(queue)
            if isinstance(result, Exception):
                raise result
            msg = SimpleNamespace(content=json.dumps(result, ensure_ascii=False))
            return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    monkeypatch.setattr(
        tr,
        "settings",
        SimpleNamespace(text_model=lambda: TextModel("fake", "https://model.invalid/v1", "test")),
    )
    monkeypatch.setattr(tr, "text_client", lambda *args, **kwargs: Client())
    return calls


@pytest.mark.asyncio
async def test_generate_repairs_length_and_checks_topic(monkeypatch):
    lesson = library[0]
    calls = mock_model(monkeypatch, {**lesson, "sentences": lesson["sentences"][:4]}, lesson)
    item = await tr.generate(tr.Topic(level="cet6", topic="低空经济", material="物流"))
    assert item.terms[0].zh == "低空经济"
    assert len(calls) == 2 and "低空经济" in calls[0]["messages"][1]["content"]
    assert "汉字" in calls[-1]["messages"][-1]["content"]
    mock_model(monkeypatch, lesson, lesson)
    with pytest.raises(HTTPException, match="校验"):
        await tr.generate(tr.Topic(level="cet4", topic="配送"))


@pytest.mark.asyncio
async def test_review_rejects_unfounded_quotes_and_invalid_scores(monkeypatch):
    sub = tr.Submission(
        mode="sentence",
        level="cet4",
        zh="我去上学。",
        answer="I goes to school.",
        reference="I go to school.",
    )
    result = {
        "summary": "注意主谓一致。",
        "improved": sub.reference,
        "meaning": 6,
        "grammar": 2,
        "vocabulary": 3,
        "flow": 3,
        "changes": [
            {"kind": "语法", "quote": "goes", "reason": "主语为第一人称。", "suggestion": "go"}
        ],
    }
    bad = {**result, "changes": [{**result["changes"][0], "quote": "invented"}]}
    calls = mock_model(monkeypatch, bad, result)
    assert (await tr.review(sub)).changes[0].quote == "goes" and len(calls) == 2
    mock_model(monkeypatch, bad, {**result, "meaning": 9})
    with pytest.raises(HTTPException, match="校验"):
        await tr.review(sub)
    mock_model(monkeypatch, RuntimeError("private upstream"))
    with pytest.raises(HTTPException) as err:
        await tr.review(sub)
    assert "private" not in err.value.detail


def test_trail_separates_chat_from_practice():
    data = {
        "id": "e",
        "level": "cet4",
        "module": "translation",
        "action": "complete",
        "at": "2026-12-01T10:00:00",
    }
    chat, sentence = client_facts(
        [{**data, "data": {}}, {**data, "data": {"mode": "sentence", "assisted": True}}]
    )
    assert chat["path"] == "/?practice=translation" and sentence["path"] == "/translation"
    assert sentence["kind"] == "assisted" and "逐句" in sentence["title"]


def test_library_identity():
    assert len({x["id"] for x in library}) == len(library) >= 20
    assert len({x["topic"] for x in library}) == len(library)


def test_recent_news_uses_only_dated_trusted_articles():
    def row(date, host="www.chinanews.com.cn"):
        return (
            f"<item><title>城市公共交通发展</title><link>https://{host}/gn/2026/12-15/123.shtml</link>"
            f"<description><![CDATA[<b>摘要</b>]]></description><pubDate>{date}</pubDate></item>"
        )

    today = "Tue, 15 Dec 2026 11:20:00 +0800"
    xml = (
        "<rss><channel>"
        + "".join(
            [
                row(today),
                row(today, "www.chinanews.com.cn.bad.invalid"),
                row("invalid"),
                row("Tue, 01 Dec 2026 10:00:00 +0800"),
                row("Thu, 17 Dec 2026 11:00:00 +0800"),
            ]
        )
        + "</channel></rss>"
    )
    items = news.parse_feed(xml.encode(), datetime(2026, 12, 15, 12, tzinfo=news.BEIJING))
    assert len(items) == 1 and items[0].excerpt == "摘要" and items[0].date == "2026-12-15"


async def test_hotspot_avoids_repeats_and_keeps_source(monkeypatch):
    def article(n):
        return news.Article(
            id=str(n) * 16,
            title=f"新闻{n}",
            url=f"https://www.chinanews.com.cn/gn/2026/12-15/{n}.shtml",
            date="2026-12-15",
            excerpt="摘要",
        )

    async def feed(client, channel):
        return [] if channel == "finance" else [article(1), article(2)]

    monkeypatch.setattr(news, "_feed", feed)
    mock_model(
        monkeypatch,
        {"index": 2, "topic": "错误编号"},
        {"index": 1, "topic": "城市公共交通", "url": "https://bad.invalid/"},
    )
    result = await tr.search(tr.Search(level="cet6", recent=[article(1).id]))
    assert result.topic == "城市公共交通" and result.source == article(2)

    async def offline(recent):
        return []

    monkeypatch.setattr(tr, "candidates", offline)
    with pytest.raises(HTTPException, match="暂未"):
        await tr.search(tr.Search(level="cet4"))
