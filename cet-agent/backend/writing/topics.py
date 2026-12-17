"""Writing prompt theme catalog.

Themes are curated CET writing topic categories the user picks from. The
actual prompt text is produced by the LLM per request via
POST /api/writing/generate-topic, using the theme's Chinese label plus an
optional custom requirement.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    id: str
    label: str
    hint: str


WRITING_TOPIC_THEMES: list[Theme] = [
    Theme("education", "教育与学习", "校园生活、学习方法、教育制度"),
    Theme("technology", "科技与生活", "AI、互联网、数字化生活"),
    Theme("environment", "环境与可持续", "环保、气候、可持续发展"),
    Theme("society", "社会现象", "热点议题、社会心态"),
    Theme("culture", "文化与传统", "传统文化、文化差异、中外对比"),
    Theme("career", "职业与工作", "职业规划、职场文化、就业观"),
    Theme("health", "健康与心理", "身心健康、生活方式、压力"),
    Theme("growth", "个人成长", "价值观、习惯、目标与选择"),
    Theme("media", "网络与媒体", "新媒体、信息素养、社交平台"),
    Theme("urban_rural", "城乡与经济", "城乡差异、消费与经济现象"),
]


def get_theme(theme_id: str) -> Theme | None:
    return next((t for t in WRITING_TOPIC_THEMES if t.id == theme_id), None)
