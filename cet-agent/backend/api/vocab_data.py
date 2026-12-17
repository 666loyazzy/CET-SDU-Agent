"""Data endpoints for the vocab module (V2 persistence layer).

Companion to `vocab.py` (which owns /judge). Split for readability — this
file talks to SQLite, that file talks to the LLM.
"""

from __future__ import annotations

from typing import Any
import hashlib

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from backend.db.models import Book, Review, ReviewReceipt, Word
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import get_session
from backend.api.pronunciation import owner
from backend.vocab import service

router = APIRouter(prefix="/vocab", tags=["vocab-data"])

DEFAULT_USER_ID = service.DEFAULT_USER_ID


class ReviewRequest(BaseModel):
    word_id: int
    remembered: bool
    user_id: int = Field(default=DEFAULT_USER_ID)


class ReviewResponse(BaseModel):
    word_id: int
    total_num: int
    forget_num: int
    rate: float
    history: str
    last_reviewed_at: str | None
    next_due_at: str | None


class ListReviewRequest(BaseModel):
    book: str
    list_no: int
    user_id: int = Field(default=DEFAULT_USER_ID)


class ReviewByEnRequest(BaseModel):
    book: str
    en: str
    remembered: bool
    user_id: int = Field(default=DEFAULT_USER_ID)


class FlagRequest(BaseModel):
    # Either provide word_id, or (book + en). Caller picks the shape that
    # matches its source of truth — HomeView has word_id from the local API,
    # DictationView has book+en from the shuffled wordlist.
    word_id: int | None = None
    book: str | None = None
    en: str | None = None
    flag: int = Field(..., ge=-1, le=2)
    user_id: int = Field(default=DEFAULT_USER_ID)


@router.get("/books")
async def get_books(session: AsyncSession = Depends(get_session)) -> list[dict[str, Any]]:
    return await service.list_book_summaries(session)


@router.get("/lists")
async def get_lists(
    book: str,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    rows = await service.list_lists_of_book(session, book, user_id)
    if not rows:
        raise HTTPException(status_code=404, detail=f"book '{book}' not found or empty")
    return rows


@router.get("/list/{book}/{list_no}")
async def get_list(
    book: str,
    list_no: int,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
    private_owner: str = Depends(owner),
) -> dict[str, Any]:
    words = await service.list_words_in_list(session, book, list_no, user_id, owner_id=private_owner)
    if not words and not await service.list_words_in_list(session, book, list_no, user_id):
        raise HTTPException(status_code=404, detail=f"list {book}/{list_no} not found")
    return {"book": book, "list_no": list_no, "words": words}


@router.get("/word/{book}/{word_en}")
async def get_word(
    book: str,
    word_en: str,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    word = await service.find_word(session, book, word_en, user_id)
    if word is None:
        raise HTTPException(status_code=404, detail=f"word '{word_en}' not in {book}")
    return word


async def _duplicate(session, req, submission):
    """Reserve in the same transaction as the review. A replay must match the payload."""
    if not submission:
        return None
    fingerprint = hashlib.sha256(req.model_dump_json().encode()).hexdigest()
    key = (req.user_id, submission)
    added = await session.execute(insert(ReviewReceipt).values(
        user_id=req.user_id, request_id=submission, fingerprint=fingerprint
    ).on_conflict_do_nothing())
    if added.rowcount:
        return None
    receipt = await session.get(ReviewReceipt, key)
    if not receipt or receipt.fingerprint != fingerprint:
        raise HTTPException(409, "此提交编号已用于另一条复习记录。")
    stmt = select(Review).where(Review.user_id == req.user_id)
    if isinstance(req, ReviewRequest):
        stmt = stmt.where(Review.word_id == req.word_id)
    else:
        stmt = stmt.join(Word).join(Book).where(Book.code == req.book, Word.en == req.en)
    previous = await session.scalar(stmt)
    if previous is None:
        raise HTTPException(409, "对应记录已删除，请重新开始练习。")
    return previous


@router.post("/review", response_model=ReviewResponse)
async def submit_review(
    req: ReviewRequest,
    session: AsyncSession = Depends(get_session),
    x_cet_submission: str | None = Header(default=None, min_length=1, max_length=96),
) -> ReviewResponse:
    review = await _duplicate(session, req, x_cet_submission)
    if review is None:
        review = await service.submit_review(session, req.user_id, req.word_id, req.remembered)
    return ReviewResponse(
        word_id=review.word_id,
        total_num=review.total_num,
        forget_num=review.forget_num,
        rate=review.rate,
        history=review.history,
        last_reviewed_at=review.last_reviewed_at.isoformat() if review.last_reviewed_at else None,
        next_due_at=review.next_due_at.isoformat() if review.next_due_at else None,
    )


@router.get("/stats")
async def get_stats(
    book: str | None = None,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await service.compute_stats(session, user_id, book_code=book)


@router.get("/today")
async def get_today(
    book: str,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await service.today_due_lists(session, book, user_id)


@router.get("/activity")
async def get_activity(
    days: int = 30,
    book: str | None = None,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    rows = await service.daily_activity(session, user_id, days=days, book_code=book)
    return {"days": days, "book": book, "series": rows}


@router.get("/struggling")
async def get_struggling(
    limit: int = 20,
    window: int = 5,
    min_forgets: int = 3,
    book: str | None = None,
    user_id: int = DEFAULT_USER_ID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    rows = await service.struggling_words(
        session, user_id, limit=limit, book_code=book,
        window=window, min_forgets=min_forgets,
    )
    return {"count": len(rows), "words": rows}


@router.post("/review/list")
async def submit_list_review(
    req: ListReviewRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    result = await service.finalize_list(session, req.book, req.list_no, req.user_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"book '{req.book}' not found")
    return result


@router.post("/review/flag")
async def set_review_flag(
    req: FlagRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """Mark a word: -1=重难词, 0=default, 1=太简单, 2=已掌握.
    flag>=2 excludes the word from list_words_in_list and counts it as
    manually known. Set flag=0 to undo."""
    if req.word_id is not None:
        review = await service.set_review_flag(session, req.user_id, req.word_id, req.flag)
    elif req.book and req.en:
        review = await service.set_review_flag_by_en(
            session, req.user_id, req.book, req.en, req.flag
        )
    else:
        raise HTTPException(status_code=422, detail="need word_id or (book+en)")
    if review is None:
        raise HTTPException(status_code=404, detail="word not found")
    return {"word_id": review.word_id, "flag": review.flag}


@router.post("/review/by-en", response_model=ReviewResponse)
async def submit_review_by_en(
    req: ReviewByEnRequest,
    session: AsyncSession = Depends(get_session),
    x_cet_submission: str | None = Header(default=None, min_length=1, max_length=96),
) -> ReviewResponse:
    """Dictation-friendly variant: caller identifies the word by its
    English spelling instead of DB id. Returns 200 with a null-ish body
    when the word isn't found (dictation may test words outside the seeded
    book), so it doesn't have to special-case 404."""
    review = await _duplicate(session, req, x_cet_submission) or await service.submit_review_by_en(
        session, req.user_id, req.book, req.en, req.remembered
    )
    if review is None:
        return ReviewResponse(
            word_id=0, total_num=0, forget_num=0, rate=-1.0,
            history="", last_reviewed_at=None, next_due_at=None,
        )
    return ReviewResponse(
        word_id=review.word_id,
        total_num=review.total_num,
        forget_num=review.forget_num,
        rate=review.rate,
        history=review.history,
        last_reviewed_at=review.last_reviewed_at.isoformat() if review.last_reviewed_at else None,
        next_due_at=review.next_due_at.isoformat() if review.next_due_at else None,
    )
