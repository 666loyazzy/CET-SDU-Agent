"""Read public news feeds only. Model output can select a row, never a URL."""

from __future__ import annotations

import asyncio
import hashlib
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from random import SystemRandom

import httpx
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from pydantic import BaseModel

FEEDS = ("china", "importnews", "finance")
BEIJING = timezone(timedelta(hours=8))
ARTICLE = re.compile(r"https://www\.chinanews\.com\.cn/[a-z0-9_-]+/\d{4}/\d\d-\d\d/\d+\.shtml")
rng = SystemRandom()


class Article(BaseModel):
    id: str
    title: str
    url: str
    date: str
    excerpt: str


def _clean(value: str) -> str:
    return " ".join(re.sub(r"<[^>]*>", " ", unescape(value)).split())


def parse_feed(raw: bytes, now: datetime) -> list[Article]:
    root = ElementTree.fromstring(raw, forbid_dtd=True)
    articles = []
    for item in root.findall("./channel/item"):
        url = (item.findtext("link") or "").strip()
        title = _clean(item.findtext("title") or "")
        if not ARTICLE.fullmatch(url) or not 6 <= len(title) <= 110:
            continue
        try:
            published = parsedate_to_datetime(item.findtext("pubDate") or "")
            if published.tzinfo is None or not timedelta() <= now - published <= timedelta(days=7):
                continue
            date = published.astimezone(BEIJING).date().isoformat()
        except (ValueError, TypeError, OverflowError):
            continue
        articles.append(
            Article(
                id=hashlib.sha256(url.encode()).hexdigest()[:16],
                title=title,
                date=date,
                url=url,
                excerpt=_clean(item.findtext("description") or "")[:280],
            )
        )
    return articles


async def _feed(client: httpx.AsyncClient, channel: str) -> list[Article]:
    try:
        async with (
            asyncio.timeout(10),
            client.stream("GET", f"https://www.chinanews.com.cn/rss/{channel}.xml") as response,
        ):
            response.raise_for_status()
            raw = bytearray()
            async for chunk in response.aiter_bytes():
                if len(raw) + len(chunk) > 512_000:
                    return []
                raw.extend(chunk)
            return parse_feed(bytes(raw), datetime.now(BEIJING))
    except (
        httpx.HTTPError,
        TimeoutError,
        ElementTree.ParseError,
        DefusedXmlException,
        LookupError,
        ValueError,
    ):
        return []


async def candidates(recent: list[str]) -> list[Article]:
    async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
        groups = await asyncio.gather(*(_feed(client, channel) for channel in FEEDS))
    by_title = {a.title: a for group in groups for a in group}
    articles = {a.id: a for a in by_title.values()}
    pool = [a for a in articles.values() if a.id not in recent]
    if not pool:
        pool = [a for a in articles.values() if a.id not in recent[-1:]]
    return rng.sample(pool, min(6, len(pool)))
