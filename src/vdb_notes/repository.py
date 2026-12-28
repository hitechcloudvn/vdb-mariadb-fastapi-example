"""Queries. The column collation utf8mb4_uca1400_vietnamese_ai_ci ignores tone marks and case
("ha nôi" finds "Hà Nội") but keeps ă â đ ê ô ơ ư as separate letters ("pho" ≠ "phở")."""

from __future__ import annotations

import re
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.mysql import match
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Note
from .schemas import NoteIn

_NON_WORD = re.compile(r"[^\w\s]+|_+")
_SPACES = re.compile(r"\s+")


def search_terms(q: str) -> str:
    """Keep letters, digits and spaces so input cannot use full-text operators."""
    return _SPACES.sub(" ", _NON_WORD.sub(" ", q)).strip()[:200]


async def list_notes(session: AsyncSession, q: str = "", limit: int = 50) -> Sequence[Note]:
    terms = search_terms(q)
    stmt = select(Note).limit(limit)
    if terms:
        relevance = match(
            Note.title.expression, Note.body.expression, against=terms
        ).in_natural_language_mode()
        stmt = stmt.where(relevance).order_by(relevance.desc(), Note.id.desc())
    else:
        stmt = stmt.order_by(Note.done, Note.id.desc())
    return (await session.scalars(stmt)).all()


async def create_note(session: AsyncSession, data: NoteIn) -> Note:
    note = Note(title=data.title, body=data.body, done=False)
    session.add(note)
    await session.flush()  # routed to the primary
    await session.refresh(note)  # created_at from the server, read on the primary
    await session.commit()
    return note


async def set_done(session: AsyncSession, note_id: int, done: bool) -> Note | None:
    session.info["use_primary"] = True  # read-modify-write: read the latest row
    note = await session.get(Note, note_id, with_for_update=True)
    if note is None:
        return None
    note.done = done
    await session.commit()
    return note
