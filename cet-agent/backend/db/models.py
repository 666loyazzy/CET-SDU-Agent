"""SQLAlchemy models for the vocab persistence layer.

Design decisions (see plan `cet-agent-vocab-integration.md`):
- List-level ebbinghaus scheduling on BookList; word-level next_due_at is a
  fallback for heavy words drilled independently.
- history is a compact bitstring "10110" — cheap to store, easy for the
  agent to eyeball, avoids a separate ReviewEvent table for V2.
- Word.embedding was reserved in V2 but is superseded by EmbeddingItem
  (multi-entity vector store keyed on entity_type/entity_ref). The column
  stays for backward compat but new writes go through EmbeddingItem so
  listening/reading errors can share the same vector space.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), default="default")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class PhrasePracticeState(Base):
    __tablename__ = "phrase_browser_states"
    browser_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    book: Mapped[str] = mapped_column(String(4), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, default=0)
    data_json: Mapped[str] = mapped_column(Text)


class LearnerProfileSettings(Base):
    """Explicit preferences for the current local learner; never inferred."""
    __tablename__ = "learner_profile_settings"
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    settings_json: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class LearningEvent(Base):
    """Browser-scoped, idempotent trail. No essays, prompts or recordings here."""
    __tablename__ = "learning_events"
    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_id: Mapped[str] = mapped_column(String(96), primary_key=True)
    level: Mapped[str] = mapped_column(String(4), index=True)
    module: Mapped[str] = mapped_column(String(24))
    action: Mapped[str] = mapped_column(String(16))
    data_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)


class ReviewReceipt(Base):
    """Idempotency keys for existing per-word submissions."""
    __tablename__ = "vocabulary_review_receipts"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[str] = mapped_column(String(96), primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64))


class WrongAnswerDiagnosis(Base):
    """Supplemental reports; the original attempt and diagnosis remain authoritative."""
    __tablename__ = "wrong_answer_diagnoses"
    __table_args__ = (UniqueConstraint("module", "attempt_id", "q_no",
                                     name="uq_wrong_answer_diagnosis"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    module: Mapped[str] = mapped_column(String(16), index=True)
    attempt_id: Mapped[str] = mapped_column(String(64), index=True)
    q_no: Mapped[int] = mapped_column(Integer)
    data_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)


class LearningMemory(Base):
    """Validated LangMem observations; source records remain authoritative."""
    __tablename__ = "learning_memories"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, default=1, index=True)
    level: Mapped[str] = mapped_column(String(8), index=True)
    exercise_type: Mapped[str] = mapped_column(String(32), index=True)
    source_hash: Mapped[str] = mapped_column(String(64))
    data_json: Mapped[str] = mapped_column(Text)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name_zh: Mapped[str] = mapped_column(String(64))
    total_words: Mapped[int] = mapped_column(Integer, default=0)

    words: Mapped[list[Word]] = relationship(back_populates="book", cascade="all, delete-orphan")


class Word(Base):
    __tablename__ = "words"
    __table_args__ = (UniqueConstraint("book_id", "en", name="uq_words_book_en"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), index=True)
    list_no: Mapped[int] = mapped_column(Integer, index=True)
    index_in_list: Mapped[int] = mapped_column(Integer)
    en: Mapped[str] = mapped_column(String(80), index=True)
    zh: Mapped[str] = mapped_column(String(200))
    zh_full: Mapped[str] = mapped_column(String(400))
    embedding: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)

    book: Mapped[Book] = relationship(back_populates="words")


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (UniqueConstraint("user_id", "word_id", name="uq_reviews_user_word"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id"), index=True)
    total_num: Mapped[int] = mapped_column(Integer, default=0)
    forget_num: Mapped[int] = mapped_column(Integer, default=0)
    rate: Mapped[float] = mapped_column(Float, default=-1.0)
    history: Mapped[str] = mapped_column(String(64), default="")
    flag: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_due_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )


class ReviewEvent(Base):
    """Append-only log of every vocab review, one row per submit_review call.

    The aggregate `Review` row is per-word (total_num / forget_num / history);
    ReviewEvent keeps the per-attempt timestamp so ProgressView can plot
    daily activity + rolling forget-rate trends without reshaping the
    bitstring. Kept lightweight (no evidence text) — the 40-bit history on
    Review is still where the agent eyeballs recent trend.
    """

    __tablename__ = "review_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id"), index=True)
    remembered: Mapped[int] = mapped_column(Integer)  # 0 or 1
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )


class PracticeSession(Base):
    """One row per completed non-vocab practice session.

    Module: 'listening' | 'speaking' | 'writing'. Score is 0-100 for
    listening/speaking (rate * 100) and 1-15 for writing (CET holistic
    score). meta_json holds module-specific detail (e.g. writing's
    dimensions map, listening's set_no + section, speaking's topic_id).
    """

    __tablename__ = "practice_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    module: Mapped[str] = mapped_column(String(24), index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )
    ended_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    meta_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class BookList(Base):
    __tablename__ = "book_lists"
    __table_args__ = (
        UniqueConstraint("user_id", "book_id", "list_no", name="uq_book_lists_ubl"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), index=True)
    list_no: Mapped[int] = mapped_column(Integer)
    ebbinghaus_stage: Mapped[int] = mapped_column(Integer, default=0)
    last_review_date: Mapped[Optional[date]] = mapped_column(nullable=True)
    list_rate: Mapped[float] = mapped_column(Float, default=-1.0)


class ListeningPassage(Base):
    """One listening segment (news / conversation / passage / lecture).

    A whole exam set has ~10 passages sharing one big mp3; audio_start_sec /
    audio_end_sec are filled later by the WhisperX slicer. Null timestamps
    mean "play the full audio, no slice offset yet" — the frontend can still
    show transcript + play the full file while slicing is pending.

    Vector-side lives in EmbeddingItem with entity_type='listening_passage'
    and entity_ref = str(passage.id).
    """

    __tablename__ = "listening_passages"
    __table_args__ = (
        UniqueConstraint(
            "level", "set_no", "section", "index_in_section",
            name="uq_ls_passages_lssi",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(16), index=True)  # cet4 / cet6
    exam_year: Mapped[int] = mapped_column(Integer)
    exam_month: Mapped[int] = mapped_column(Integer)
    set_no: Mapped[int] = mapped_column(Integer, index=True)
    section: Mapped[str] = mapped_column(String(24), index=True)  # news / conversation / passage / lecture
    index_in_section: Mapped[int] = mapped_column(Integer)  # 1-based within (level, set_no, section)
    transcript: Mapped[str] = mapped_column(Text)
    speakers: Mapped[str] = mapped_column(String(16), default="single")  # single / dual
    audio_path: Mapped[str] = mapped_column(String(255))
    audio_start_sec: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    audio_end_sec: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    questions: Mapped[list[ListeningQuestion]] = relationship(
        back_populates="passage", cascade="all, delete-orphan",
        order_by="ListeningQuestion.q_no",
    )


class ListeningQuestion(Base):
    __tablename__ = "listening_questions"
    __table_args__ = (
        UniqueConstraint("passage_id", "q_no", name="uq_ls_questions_pq"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    passage_id: Mapped[int] = mapped_column(ForeignKey("listening_passages.id"), index=True)
    q_no: Mapped[int] = mapped_column(Integer)  # global within the exam set (1-25)
    stem: Mapped[str] = mapped_column(Text)
    options_json: Mapped[str] = mapped_column(Text)  # {"A": "...", "B": "...", ...}
    answer: Mapped[Optional[str]] = mapped_column(String(1), nullable=True)  # A/B/C/D

    passage: Mapped[ListeningPassage] = relationship(back_populates="questions")


class GeneratedListeningPassage(Base):
    """One LLM-generated listening passage. Mirrors ListeningPassage but drops
    the exam-set fields (year/month/set_no) and audio path/slicing since these
    are AI-authored text without audio (Phase 5 will add TTS)."""

    __tablename__ = "generated_listening_passages"

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(16), index=True)   # cet4 / cet6
    section: Mapped[str] = mapped_column(String(24), index=True) # news / conversation / passage / recording
    index_in_section: Mapped[int] = mapped_column(Integer)       # auto-increment per (level, section)
    transcript: Mapped[str] = mapped_column(Text)
    speakers: Mapped[str] = mapped_column(String(16), default="single")
    tags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scene_hint: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    model_name: Mapped[str] = mapped_column(String(64))
    # 生成后 MiniMax TTS 输出的 MP3 绝对路径; 为 null 表示还没生成过或上次失败
    audio_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # JSON manifest for sentence-level MiniMax clips. Each item stores text,
    # index and a relative clip filename; the full MP3 remains in audio_path.
    audio_segments_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # LLM 生成的结构化分析 JSON: {"questions":[{"q_no","correct_reason","distractors":{},"evidence"}]}
    # 前端用来做错题解析 chat 面板的种子内容 + 原文对应句高亮.
    analysis_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Candidate-pool passages are fully generated in the background but stay
    # invisible until atomically claimed by POST /listening/generated.
    pool_hidden: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True,
    )

    questions: Mapped[list[GeneratedListeningQuestion]] = relationship(
        back_populates="passage", cascade="all, delete-orphan",
        order_by="GeneratedListeningQuestion.q_no",
    )


class GeneratedListeningQuestion(Base):
    __tablename__ = "generated_listening_questions"
    __table_args__ = (
        UniqueConstraint("passage_id", "q_no", name="uq_gls_questions_pq"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    passage_id: Mapped[int] = mapped_column(
        ForeignKey("generated_listening_passages.id"), index=True,
    )
    q_no: Mapped[int] = mapped_column(Integer)  # 1-based within the passage
    stem: Mapped[str] = mapped_column(Text)
    options_json: Mapped[str] = mapped_column(Text)  # {"A": "...", "B": "...", "C": "...", "D": "..."}
    answer: Mapped[str] = mapped_column(String(1))   # A/B/C/D, always set for AI-generated

    passage: Mapped[GeneratedListeningPassage] = relationship(back_populates="questions")


class ListeningGenerationPool(Base):
    """One background-generated candidate per level/section/topic key.

    ``topic_key`` uses ``__any__`` for the UI's unrestricted-topic option so
    the unique constraint also works on SQLite (where multiple NULLs would be
    allowed). The referenced passage remains hidden until the row is claimed.
    """

    __tablename__ = "listening_generation_pool"
    __table_args__ = (
        UniqueConstraint(
            "level", "section", "topic_key", name="uq_listening_pool_key"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(16), index=True)
    section: Mapped[str] = mapped_column(String(24), index=True)
    topic_key: Mapped[str] = mapped_column(String(24), index=True)
    status: Mapped[str] = mapped_column(String(16), default="empty", index=True)
    passage_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("generated_listening_passages.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, index=True,
    )


class EmbeddingItem(Base):
    """One row per vectorized artifact, discriminated by (entity_type, entity_ref).

    Vocab is the first `entity_type` ('word', entity_ref = str(word_id)).
    Listening/reading errors plug in later with their own type strings and
    per-type `meta_json` — the search API filters on entity_type so callers
    only see the slice they care about, but all vectors share one virtual
    table so cross-type retrieval works out of the box.

    Companion virtual table `vec_embedding_items` (sqlite-vec) is created in
    the app lifespan and keyed on this table's `id`. Keep them in sync: any
    insert into embedding_items must also insert the vector under the same id.
    """

    __tablename__ = "embedding_items"
    __table_args__ = (
        UniqueConstraint("entity_type", "entity_ref", name="uq_emb_items_type_ref"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(32), index=True)
    entity_ref: Mapped[str] = mapped_column(String(128), index=True)
    text: Mapped[str] = mapped_column(Text)
    book_code: Mapped[Optional[str]] = mapped_column(String(16), nullable=True, index=True)
    meta_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model: Mapped[str] = mapped_column(String(64))
    dim: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class WritingDiagnosis(Base):
    """Immutable essay/review snapshot; no inferred learner profile."""
    __tablename__ = "writing_diagnoses"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    level: Mapped[str] = mapped_column(String(16), index=True)
    snapshot_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ReadingDiagnosis(Base):
    """Versioned single-attempt observations, not a learner profile."""
    __tablename__ = "reading_diagnoses"
    attempt_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, default=0)
    data_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ListeningAttempt(Base):
    """Immutable submission snapshot; source disambiguates the two passage tables."""
    __tablename__ = "listening_attempts"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(8), index=True)
    passage_id: Mapped[int] = mapped_column(Integer, index=True)
    payload_json: Mapped[str] = mapped_column(Text)
    result_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ListeningSavedWord(Base):
    """Shared unknown-word library used by listening and reading.

    The table name is retained for backward compatibility with installations
    that already collected listening words.  ``module`` records where a word
    was first saved; the unique level/word key intentionally makes the library
    global rather than creating separate copies for each learning module.
    """

    __tablename__ = "listening_saved_words"
    __table_args__ = (UniqueConstraint("level", "word", name="uq_listening_saved_word"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(16))
    word: Mapped[str] = mapped_column(String(80))
    meaning: Mapped[str] = mapped_column(String(400))
    sentence: Mapped[str] = mapped_column(Text)
    example_translation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    module: Mapped[str] = mapped_column(String(16), default="listening", index=True)
    source: Mapped[str] = mapped_column(String(8))
    passage_id: Mapped[int] = mapped_column(Integer)
    word_id: Mapped[Optional[int]] = mapped_column(ForeignKey("words.id"), nullable=True)
    stage: Mapped[int] = mapped_column(Integer, default=0)
    next_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ListeningCoach(Base):
    __tablename__ = "listening_coach"
    attempt_id: Mapped[str] = mapped_column(ForeignKey("listening_attempts.id"), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, default=0)
    data_json: Mapped[str] = mapped_column(Text)


class ListeningEvidence(Base):
    __tablename__ = "listening_evidence"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    data_json: Mapped[str] = mapped_column(Text)


class ReadingExercise(Base):
    """One reading section, either imported from an exam or AI-authored.

    ``content_json`` contains only the passage-side material (paragraphs and,
    for banked cloze, the word bank). Answers and Chinese explanations live on
    ReadingQuestion so public exercise responses can never leak them by
    accidentally serialising a generation payload.
    """

    __tablename__ = "reading_exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(8), index=True)  # exam / ai
    level: Mapped[str] = mapped_column(String(8), index=True)  # cet4 / cet6
    exercise_type: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(240))
    instruction: Mapped[str] = mapped_column(Text)
    content_json: Mapped[str] = mapped_column(Text)
    exam_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    exam_month: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    set_no: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_original: Mapped[bool] = mapped_column(Boolean, default=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    # Fully validated AI exercises can wait in the background candidate pool.
    # Hidden rows must never be returned by list/detail/attempt endpoints until
    # the pool atomically claims them for a learner.
    pool_hidden: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    questions: Mapped[list[ReadingQuestion]] = relationship(
        back_populates="exercise",
        cascade="all, delete-orphan",
        order_by="ReadingQuestion.q_no",
    )


class ReadingQuestion(Base):
    __tablename__ = "reading_questions"
    __table_args__ = (
        UniqueConstraint("exercise_id", "q_no", name="uq_reading_questions_eq"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("reading_exercises.id"), index=True
    )
    q_no: Mapped[int] = mapped_column(Integer)
    passage_index: Mapped[int] = mapped_column(Integer, default=1)
    stem: Mapped[str] = mapped_column(Text)
    options_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answer: Mapped[str] = mapped_column(String(2))
    explanation_zh: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text)
    ability_tags_json: Mapped[str] = mapped_column(Text, default="[]")

    exercise: Mapped[ReadingExercise] = relationship(back_populates="questions")


class ReadingGenerationPool(Base):
    """One ready AI reading exercise per level/type/topic combination."""

    __tablename__ = "reading_generation_pool"
    __table_args__ = (
        UniqueConstraint(
            "level", "exercise_type", "topic_key", name="uq_reading_pool_key"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(8), index=True)
    exercise_type: Mapped[str] = mapped_column(String(32), index=True)
    topic_key: Mapped[str] = mapped_column(String(200), index=True)
    status: Mapped[str] = mapped_column(String(16), default="empty", index=True)
    exercise_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("reading_exercises.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, index=True
    )


class ReadingAttempt(Base):
    """Immutable reading submission; result_json is revealed after submit."""

    __tablename__ = "reading_attempts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("reading_exercises.id"), index=True
    )
    payload_json: Mapped[str] = mapped_column(Text)
    result_json: Mapped[str] = mapped_column(Text)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )


class TimedExamPaper(Base):
    """Private source material. Only a validated full paper can start an exam."""

    __tablename__ = "timed_exam_papers"
    __table_args__ = (
        UniqueConstraint("level", "exam_year", "exam_month", "set_no"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    level: Mapped[str] = mapped_column(String(8))
    exam_year: Mapped[int] = mapped_column(Integer)
    exam_month: Mapped[int] = mapped_column(Integer)
    set_no: Mapped[int] = mapped_column(Integer)
    content_json: Mapped[str] = mapped_column(Text)
    sources_json: Mapped[str] = mapped_column(Text)
    incomplete_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class TimedExamSession(Base):
    """Authoritative state for one full, timed CET mock exam.

    The complete paper and answer keys stay inside ``content_json``.  API
    serializers expose only the current phase, which prevents a submitted
    writing/listening section from being reopened through a page refresh.
    """

    __tablename__ = "timed_exam_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    level: Mapped[str] = mapped_column(String(8), index=True)
    status: Mapped[str] = mapped_column(String(16), default="preparing", index=True)
    phase: Mapped[str] = mapped_column(String(16), default="ready", index=True)
    content_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    response_json: Mapped[str] = mapped_column(
        Text,
        default='{"writing":"","listening":{},"reading":{},"translation":""}',
    )
    result_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    writing_submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    listening_submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reading_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    listening_core_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
