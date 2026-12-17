"""Short phrase practice with progress scoped to the current browser."""

from __future__ import annotations

import hashlib
import re
import secrets
import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import PhrasePracticeState
from backend.db.session import get_session
from backend.vocab.phrase_practice import (
    DAY, Action, Book, PhrasePractice, PracticeError, PracticeState, Scope, load_phrases,
)

COOKIE = "cet-phrase-session"
COOKIE_PATH = "/api/phrase-practice"
Session = Annotated[AsyncSession, Depends(get_session)]


def private_request(request: Request, response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"
    if request.method not in ("GET", "HEAD"):
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "请从本站页面操作。")


class PhraseRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def with_private_errors(request: Request):
            try:
                return await handle(request)
            except RequestValidationError:
                raise HTTPException(422, "请检查短语练习请求。", headers={"Cache-Control": "private, no-store"}) from None

        return with_private_errors


router = APIRouter(prefix="/phrase-practice", tags=["phrase-practice"], dependencies=[Depends(private_request)], route_class=PhraseRoute)


class PracticeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["start", "next", "previous", "check", "reveal"]
    book: Book = "cet4"
    scope: Scope | None = None
    revision: int | None = Field(default=None, ge=0)
    attempt_id: str | None = Field(default=None, max_length=32)
    answers: list[Annotated[str, Field(max_length=40)]] | None = Field(default=None, max_length=7)


@router.post("/exercise")
async def exercise(req: PracticeRequest, request: Request, response: Response, session: Session):
    token = request.cookies.get(COOKIE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        token = secrets.token_urlsafe(32)
    if req.action == "start":
        response.set_cookie(
            COOKIE, token, max_age=365 * DAY, httponly=True,
            secure=request.url.scheme == "https", samesite="strict", path=COOKIE_PATH,
        )

    browser_key = hashlib.sha256(token.encode()).hexdigest()
    row = await session.get(PhrasePracticeState, (browser_key, req.book))
    before = row.revision if row else 0
    state = PracticeState.model_validate_json(row.data_json) if row else PracticeState()
    if req.action != "start" and (row is None or req.revision != before):
        raise HTTPException(409, "短语进度已在另一个页面更新，请重新加载。")

    phrases = tuple(phrase for phrase in load_phrases() if phrase.book == req.book)
    practice = PhrasePractice(browser_key, state, phrases, int(time.time()))
    original = state.model_dump_json()
    try:
        if req.action == "start":
            practice.resume(req.scope or state.scope)
        else:
            action: Action = req.action
            practice.act(action, req.attempt_id, req.answers)
    except PracticeError as error:
        raise HTTPException(error.status, str(error)) from None

    encoded = state.model_dump_json()
    if row and original == encoded:
        return {"book": req.book, **practice.snapshot(before)}
    if row is None:
        statement = insert(PhrasePracticeState).values(
            browser_key=browser_key, book=req.book, revision=1, data_json=encoded,
        ).on_conflict_do_nothing(index_elements=[PhrasePracticeState.browser_key, PhrasePracticeState.book])
    else:
        statement = update(PhrasePracticeState).where(
            PhrasePracticeState.browser_key == browser_key,
            PhrasePracticeState.book == req.book,
            PhrasePracticeState.revision == before,
        ).values(revision=before + 1, data_json=encoded)
    if (await session.execute(statement)).rowcount != 1:
        await session.rollback()
        raise HTTPException(409, "短语进度已在另一个页面更新，请重新加载。")
    await session.commit()
    return {"book": req.book, **practice.snapshot(before + 1)}
