"""Syllabus coverage uses learning records, independently from sampling estimates."""
from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import Book, Review, Word
from backend.db.session import get_session
from backend.vocab.service import DEFAULT_USER_ID
from backend.vocab.syllabus import coverage

router = APIRouter(prefix="/vocab", tags=["vocab-data"])


@router.get("/syllabus-stats")
async def syllabus_stats(
    book: Literal["cet4", "cet6"] = "cet4",
    session: AsyncSession = Depends(get_session),
) -> dict:
    # The syllabus counts shared headwords once. The active book, like the
    # progress page, counts the learner's reviews of that book's own word IDs.
    rows = (await session.execute(
        select(Book.code, Word.en, Review.id)
        .join(Book, Book.id == Word.book_id)
        .outerjoin(Review, and_(
            Review.word_id == Word.id,
            Review.user_id == DEFAULT_USER_ID,
            or_(Review.flag >= 2, (Review.total_num >= 2) & Review.rate.between(0, .2)),
        ))
    )).all()
    available = {word for _, word, _ in rows}
    mastered = {word for _, word, review in rows if review is not None}
    return {
        **coverage(mastered, available, book),
        "book_progress": {
            "mastered": sum(code == book and review is not None for code, _, review in rows),
            "total": sum(code == book for code, _, _ in rows),
        },
    }
