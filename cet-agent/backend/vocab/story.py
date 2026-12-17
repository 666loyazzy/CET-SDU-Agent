"""Short contextual stories built from words in the shared unknown-word library."""

from __future__ import annotations

import asyncio
import json
import re
from random import choice
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from backend.agent.llm_client import get_llm_client

StoryTheme = Literal[
    "news",
    "daily_life",
    "myth",
    "campus",
    "travel",
    "technology",
    "nature",
    "history",
    "mystery",
    "sports",
    "workplace",
    "fable",
]

# The learner never needs to choose from this list. A new theme is selected for
# every request so saved words can be met in varied contexts.
THEME_SPECS: dict[StoryTheme, tuple[str, str, tuple[int, int]]] = {
    "news": ("新闻报道", "a concise news report about a believable recent event", (125, 170)),
    "daily_life": ("日常生活", "a realistic daily-life story", (110, 150)),
    "myth": ("神话传说", "an imaginative myth or legend", (140, 185)),
    "campus": ("校园故事", "a lively story set on a university campus", (115, 160)),
    "travel": ("旅行见闻", "a compact travel or exploration story", (120, 170)),
    "technology": ("科技想象", "an accessible story about technology or a future invention", (125, 175)),
    "nature": ("自然环境", "a nature or environmental story", (120, 165)),
    "history": ("历史文化", "a story inspired by history, art, or cultural heritage", (130, 180)),
    "mystery": ("悬疑故事", "a light mystery with a clear ending", (125, 175)),
    "sports": ("体育故事", "an energetic sports or teamwork story", (115, 160)),
    "workplace": ("职场故事", "a realistic workplace story", (115, 160)),
    "fable": ("寓言故事", "a short fable with a natural moral", (120, 165)),
}


class StorySeed(BaseModel):
    word: str = Field(min_length=1, max_length=80)
    meaning: str = Field(min_length=1, max_length=400)
    example: str = Field(default="", max_length=4000)


class StoryDraft(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    story: str = Field(min_length=40, max_length=2400)

    @model_validator(mode="after")
    def english_only(self):
        if re.search(r"[\u3400-\u9fff]", self.title + self.story):
            raise ValueError("title and story must be English")
        return self


class GeneratedSavedWordStory(BaseModel):
    title: str
    theme: StoryTheme
    theme_label: str
    story: str
    used_words: list[str]
    word_count: int
    generation_source: Literal["ai", "quick_fallback"]


def choose_story_theme() -> StoryTheme:
    return choice(tuple(THEME_SPECS))


def count_english_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)?", text))


def _contains_word(text: str, word: str) -> bool:
    return bool(
        re.search(
            rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])",
            text,
            flags=re.IGNORECASE,
        )
    )


def _extract_json(raw: str) -> dict:
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw, flags=re.MULTILINE).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError("模型没有返回 JSON 对象")
        value = json.loads(match.group(0))
    if not isinstance(value, dict):
        raise ValueError("模型输出的顶层结构必须是对象")
    return value


def _validate_draft(draft: StoryDraft, theme: StoryTheme, seeds: list[StorySeed]) -> None:
    minimum, maximum = THEME_SPECS[theme][2]
    actual = count_english_words(draft.story)
    if not minimum <= actual <= maximum:
        raise ValueError(f"短文应为 {minimum}-{maximum} 词，实际为 {actual} 词")
    missing = [seed.word for seed in seeds if not _contains_word(draft.story, seed.word)]
    if missing:
        raise ValueError("短文没有使用这些目标词：" + ", ".join(missing))


def _prompt(level: str, theme: StoryTheme, seeds: list[StorySeed], repair: str = "") -> str:
    theme_label, theme_prompt, (minimum, maximum) = THEME_SPECS[theme]
    difficulty = (
        "Use clear CET-4 vocabulary and mostly straightforward sentence structures."
        if level == "cet4"
        else "Use natural CET-6 vocabulary, denser ideas, and moderately complex sentences."
    )
    entries = [seed.model_dump() for seed in seeds]
    requirement = (
        f"Write {theme_prompt} of {minimum}-{maximum} English words. "
        "Use every target word below naturally and preserve its exact spelling at least once. "
        "The piece must be coherent rather than a list of unrelated example sentences. "
        "Do not explain vocabulary and do not include Chinese. "
        f"{difficulty} Return only JSON with exactly two string fields: title and story."
    )
    if repair:
        requirement += f"\nRepair the previous result. Validation error: {repair}"
    return (
        requirement
        + f"\nInternally selected theme: {theme_label}."
        + "\nTarget words:\n"
        + json.dumps(entries, ensure_ascii=False)
    )


async def generate_saved_word_story(
    *, level: str, theme: StoryTheme, seeds: list[StorySeed]
) -> GeneratedSavedWordStory:
    """Generate and validate a short story, retrying once for malformed output."""
    llm = get_llm_client()
    last_error = "unknown error"
    for attempt in range(2):
        chunks: list[str] = []
        prompt = _prompt(level, theme, seeds, last_error if attempt else "")
        try:
            async with asyncio.timeout(20):
                async for chunk in llm.stream(
                    messages=[{"role": "user", "content": prompt}],
                    system=(
                        "You write compact English learning texts that naturally contextualize "
                        "a learner's saved vocabulary. Follow the requested JSON format exactly."
                    ),
                ):
                    chunks.append(chunk)
            draft = StoryDraft.model_validate(_extract_json("".join(chunks)))
            _validate_draft(draft, theme, seeds)
            return GeneratedSavedWordStory(
                title=draft.title,
                theme=theme,
                theme_label=THEME_SPECS[theme][0],
                story=draft.story,
                used_words=[seed.word for seed in seeds],
                word_count=count_english_words(draft.story),
                generation_source="ai",
            )
        except Exception as exc:
            last_error = str(exc)[:300]
    raise ValueError(last_error)


def _short_example(seed: StorySeed) -> str:
    example = " ".join(seed.example.replace("\n", " ").split())
    first_sentence = re.split(r"(?<=[.!?])\s+", example, maxsplit=1)[0]
    tokens = first_sentence.split()
    shortened = " ".join(tokens[:14]).strip()
    if shortened and _contains_word(shortened, seed.word):
        return shortened.rstrip(".!?") + "."
    return f"The word {seed.word} became the clue everyone needed."


def build_quick_fallback(
    *, theme: StoryTheme, seeds: list[StorySeed]
) -> GeneratedSavedWordStory:
    """Produce an immediate coherent fallback from the saved example sentences."""
    frames: dict[StoryTheme, tuple[str, str, str]] = {
        "news": ("A Community Project", "A local community launched a new public project on Friday.", "Residents welcomed the result and planned another event for next month."),
        "daily_life": ("An Unexpected Saturday", "Maya left home on Saturday expecting an ordinary day.", "By evening, a few small choices had turned the day into a lasting memory."),
        "myth": ("The Book Beneath the Moon", "Long ago, a traveler found a silver book beneath the moon.", "At dawn, the book closed and its lesson remained with the traveler forever."),
        "campus": ("The Campus Challenge", "A university club announced a curious challenge at the start of the week.", "Working together helped the students finish it and understand one another better."),
        "travel": ("Beyond the Last Station", "Nora stepped off the train in a town she had never visited before.", "The short journey showed her that discovery often begins with an unfamiliar path."),
        "technology": ("The Helpful Machine", "A young engineer tested a small invention designed to solve an everyday problem.", "The machine was not perfect, but its first success suggested a promising future."),
        "nature": ("A Morning by the River", "At sunrise, volunteers gathered beside a quiet river to observe its changing environment.", "Their careful work gave the community a new reason to protect the area."),
        "history": ("The Letter in the Museum", "An old letter discovered in a museum revealed a forgotten moment in local history.", "Its message connected the past with people living in the city today."),
        "mystery": ("The Missing Key", "When the library key disappeared, everyone offered a different explanation.", "One overlooked detail finally solved the mystery before the doors opened."),
        "sports": ("The Final Minute", "The team entered the final minute knowing that cooperation mattered more than individual glory.", "Their patient effort produced a result that the whole crowd celebrated."),
        "workplace": ("A Better Plan", "A small office faced a difficult problem just before an important meeting.", "Clear communication helped the group agree on a practical solution."),
        "fable": ("The Sparrow and the Stone", "A sparrow once believed that a heavy stone blocked every possible road.", "The bird eventually learned that a new viewpoint can reveal a hidden way forward."),
    }
    title, opening, closing = frames[theme]
    examples = " ".join(_short_example(seed) for seed in seeds)
    story = f"{opening} {examples} {closing}"
    return GeneratedSavedWordStory(
        title=title,
        theme=theme,
        theme_label=THEME_SPECS[theme][0],
        story=story,
        used_words=[seed.word for seed in seeds],
        word_count=count_english_words(story),
        generation_source="quick_fallback",
    )
