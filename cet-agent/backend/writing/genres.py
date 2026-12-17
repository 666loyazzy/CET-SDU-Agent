"""Writing prompt genre catalog.

Genres describe the writing FORMAT (letter, notice, argumentative essay...),
orthogonal to themes (which describe the TOPIC domain). Together they steer
the AI-generated prompt shape. Both are optional; when empty the backend
picks randomly.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Genre:
    id: str
    label: str
    hint: str


WRITING_GENRES: list[Genre] = [
    Genre("argumentative", "议论文", "阐述观点，提供论据"),
    Genre("narrative", "记叙文", "叙述个人经历或事件"),
    Genre("expository", "说明文", "客观介绍事物或现象"),
    Genre("letter", "书信", "私人或商务信件"),
    Genre("email", "电子邮件", "正式邮件"),
    Genre("notice", "通知", "校园或活动通知"),
    Genre("press", "新闻稿", "校园新闻或事件报道"),
    Genre("report", "报告", "调查报告或研究总结"),
    Genre("proposal", "建议书", "针对某问题提出建议"),
    Genre("review", "评论", "对现象或作品的评论"),
]


def get_genre(genre_id: str) -> Genre | None:
    return next((g for g in WRITING_GENRES if g.id == genre_id), None)
