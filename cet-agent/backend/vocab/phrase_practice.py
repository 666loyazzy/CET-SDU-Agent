"""Select and grade short phrases using one learner's recall history."""

from __future__ import annotations

import hashlib
import json
import random
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.vocab.ebbinghaus import STAGES

Category = Literal["usage", "writing", "daily"]
Book = Literal["cet4", "cet6"]
Scope = Literal["all", "usage", "writing", "daily"]
Action = Literal["next", "previous", "check", "reveal"]
REVIEW_GAP = 3
DAY = 86400
BASIS = ("usage", "writing", "daily", "usage", "writing", "daily", "usage", "writing")
HISTORY_LIMIT = 120
RECENT_LIMIT = 7 * DAY


class Phrase(BaseModel):
    id: str
    book: Book
    category: Category
    english: str
    chinese: str
    context: str = ""
    alternatives: list[str] = Field(default_factory=list)


@lru_cache(maxsize=1)
def load_phrases() -> tuple[Phrase, ...]:
    data = json.loads(Path(__file__).with_name("phrase_bank.json").read_text(encoding="utf-8"))
    phrases = tuple(Phrase.model_validate(entry) for entry in data)
    if len({phrase.id for phrase in phrases}) != len(phrases):
        raise ValueError("Duplicate phrase IDs")
    if any(not 1 <= len(answer.split()) <= 7 for phrase in phrases for answer in [phrase.english, *phrase.alternatives]):
        raise ValueError("A phrase answer must contain 1 to 7 words")
    return phrases


class Recall(BaseModel):
    level: int = 0
    lapses: int = 0
    due_at: int
    intervening: list[str] = Field(default_factory=list)
    needs_retry: bool = False


class Card(BaseModel):
    id: str
    phrase_id: str
    reason: Literal["new", "retry", "due"]
    opened_at: int = 0
    answers: list[str] = Field(default_factory=list)
    matches: list[bool] = Field(default_factory=list)
    checked: bool = False
    complete: bool = False
    assisted: bool = False
    revealed: bool = False


class PracticeState(BaseModel):
    scope: Scope = "all"
    recall: dict[str, Recall] = Field(default_factory=dict)
    history: list[Card] = Field(default_factory=list)
    cursor: int = 0
    category_cursor: int = 0


class PracticeError(ValueError):
    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status


def _word(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().translate(str.maketrans("‘’‐‑", "''--"))
    return re.sub(r"^[\"'(\[]+|[.!?,;:\"')\]]+$", "", text.strip())


def _grade(phrase: Phrase, answers: list[str]) -> tuple[bool, list[bool]]:
    words = [_word(answer) for answer in answers]
    options = (
        [bool(word) and word == _word(reference) for word, reference in zip(words, candidate.split())]
        for candidate in (phrase.english, *phrase.alternatives)
        if len(candidate.split()) == len(words)
    )
    matches = max(options, key=sum, default=[False] * len(words))
    return all(matches), matches


class PhrasePractice:
    def __init__(self, learner: str, state: PracticeState, phrases: tuple[Phrase, ...], now: int):
        self.state = state
        self.phrases = {phrase.id: phrase for phrase in phrases}
        self.now = now
        self.order = list(self.phrases)
        seed = hashlib.sha256(learner.encode()).digest()
        random.Random(seed).shuffle(self.order)
        self.rank = {key: rank for rank, key in enumerate(self.order)}
        self.offset = int.from_bytes(seed[:2], "big") % len(BASIS)

    @property
    def current(self) -> Card | None:
        state = self.state
        return state.history[state.cursor] if state.cursor < len(state.history) else None

    def _fits(self, key: str) -> bool:
        return key in self.phrases and (self.state.scope == "all" or self.phrases[key].category == self.state.scope)

    def _overdue(self, key: str, recall: Recall) -> bool:
        if not self._fits(key):
            return False
        if recall.needs_retry:
            return len(recall.intervening) >= REVIEW_GAP or recall.due_at <= self.now
        return recall.due_at <= self.now

    def _counts_as_intervening(self, key: str) -> None:
        for other, recall in self.state.recall.items():
            if recall.needs_retry and other != key and len(recall.intervening) < REVIEW_GAP and key not in recall.intervening:
                recall.intervening.append(key)

    def _select(self, leaving: str | None) -> tuple[str, Literal["new", "retry", "due"]] | None:
        state = self.state
        due = [(key, record) for key, record in state.recall.items() if key != leaving and self._overdue(key, record)]
        if due:
            key, record = min(due, key=lambda row: (not row[1].needs_retry, row[1].level, row[1].due_at, -row[1].lapses, self.rank[row[0]]))
            return key, "retry" if record.needs_retry else "due"

        # Prefer unseen expressions. An explicitly skipped card can return on the next pass.
        candidates = [key for key in self.order if self._fits(key) and key != leaving and key not in state.recall]
        recent = {card.phrase_id for card in state.history}
        fresh = [key for key in candidates if key not in recent]
        if fresh:
            candidates = fresh
        elif candidates:
            last_seen = {card.phrase_id: index for index, card in enumerate(state.history)}
            candidates.sort(key=lambda key: last_seen.get(key, -1))
        if not candidates:
            return None

        if state.scope == "all":
            for step in range(len(BASIS)):
                cycle = (self.offset + state.category_cursor + step) % len(BASIS)
                key = next((key for key in candidates if self.phrases[key].category == BASIS[cycle]), None)
                if key:
                    state.category_cursor = (state.category_cursor + step + 1) % len(BASIS)
                    return key, "new"
        return candidates[0], "new"

    def _advance(self, *, use_history: bool = True) -> None:
        state = self.state
        leaving = self.current.phrase_id if self.current else None
        if use_history:
            for index in range(state.cursor + 1, len(state.history)):
                card = state.history[index]
                recall = state.recall.get(card.phrase_id)
                if self._fits(card.phrase_id) and not (recall and recall.needs_retry):
                    state.cursor = index
                    return

        selected = self._select(leaving)
        if selected:
            key, reason = selected
            self._counts_as_intervening(key)
            state.history.append(Card(id=uuid4().hex, phrase_id=key, reason=reason, opened_at=self.now))
            state.history = state.history[-HISTORY_LIMIT:]
            state.cursor = len(state.history) - 1
        else:
            state.cursor = len(state.history)

    def resume(self, scope: Scope) -> None:
        scope_changed = scope != self.state.scope
        self.state.scope = scope
        card = self.current
        if scope_changed or card is None or not self._fits(card.phrase_id) or card.complete or card.assisted:
            self._advance(use_history=False)
        elif self.now - card.opened_at >= RECENT_LIMIT or any(
            key != card.phrase_id and self._overdue(key, record) for key, record in self.state.recall.items()
        ):
            self._advance(use_history=False)

    def _mark_assisted(self, card: Card) -> None:
        if card.assisted:
            return
        card.assisted = True
        previous = self.state.recall.get(card.phrase_id)
        self.state.recall[card.phrase_id] = Recall(
            lapses=1 + (previous.lapses if previous else 0), due_at=self.now + DAY, needs_retry=True,
        )

    def act(self, action: Action, attempt_id: str | None, answers: list[str] | None) -> None:
        card = self.current
        if attempt_id != (card.id if card else None):
            raise PracticeError("这道题已更新，请从当前题继续。", 409)
        if action == "previous":
            for index in range(self.state.cursor - 1, -1, -1):
                if self._fits(self.state.history[index].phrase_id):
                    self.state.cursor = index
                    break
            return
        if action == "next":
            self._advance()
            return
        if card is None or card.phrase_id not in self.phrases:
            raise PracticeError("这道题已更新，请从当前题继续。", 409)
        phrase = self.phrases[card.phrase_id]
        if action == "reveal":
            if not card.complete:
                self._mark_assisted(card)
            card.revealed = True
        elif not card.complete:
            if answers is None or len(answers) != len(phrase.english.split()) or any(
                len(unicodedata.normalize("NFKC", word).split()) != 1 or not re.search(r"[a-z]", _word(word)) for word in answers
            ):
                raise PracticeError("每条横线上填一个英文单词后再检查。")
            correct, matches = _grade(phrase, answers)
            card.answers = [answer.strip() for answer in answers]
            card.matches = matches
            card.checked = True
            card.complete = correct
            if not correct:
                self._mark_assisted(card)
            elif not card.assisted:
                previous = self.state.recall.get(phrase.id)
                level = min((previous.level if previous else 0) + 1, len(STAGES) - 1)
                self.state.recall[phrase.id] = Recall(
                    level=level, lapses=previous.lapses if previous else 0, due_at=self.now + STAGES[level] * DAY,
                )

    def snapshot(self, revision: int) -> dict:
        pool = [key for key in self.order if self._fits(key)]
        memory = self.state.recall
        card = self.current
        phrase = self.phrases.get(card.phrase_id) if card else None
        upcoming = [memory[key].due_at for key in pool if key in memory and not self._overdue(key, memory[key])]
        question = None
        if card and phrase:
            question = {
                "id": card.id,
                "category": phrase.category,
                "chinese": phrase.chinese,
                "context": phrase.context,
                "word_count": len(phrase.english.split()),
                "reason": card.reason,
                "answers": card.answers,
                "matches": card.matches,
                "complete": card.complete,
                "checked": card.checked,
                "assisted": card.assisted,
                "reference": phrase.english if card.revealed else None,
            }
        return {
            "revision": revision,
            "scope": self.state.scope,
            "question": question,
            "can_go_back": any(self._fits(previous.phrase_id) for previous in self.state.history[:self.state.cursor]),
            "new_count": sum(key not in memory for key in pool),
            "due_count": sum(key in memory and self._overdue(key, memory[key]) for key in pool),
            "retry_count": sum(key in memory and memory[key].needs_retry for key in pool),
            "stable_count": sum(key in memory and memory[key].level >= 3 for key in pool),
            "next_due_at": min(upcoming, default=None),
        }
