"""FastAPI app: notes CRUD + search, and a health endpoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from . import __version__, repository
from .db import Engines, create_engines, session_factory
from .schemas import HealthOut, NoteIn, NoteOut, NotePatch
from .settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engines = create_engines(settings or get_settings())
        app.state.engines = engines
        app.state.sessions = session_factory(engines)
        try:
            yield
        finally:
            await engines.dispose()

    app = FastAPI(title="vDB MariaDB notes", version=__version__, lifespan=lifespan)

    async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
        factory: async_sessionmaker[AsyncSession] = request.app.state.sessions
        async with factory() as session:
            yield session

    SessionDep = Annotated[AsyncSession, Depends(get_session)]

    @app.get("/health", response_model=HealthOut)
    async def health(request: Request) -> HealthOut | JSONResponse:
        engines: Engines = request.app.state.engines
        try:
            async with engines.primary.connect() as conn:
                row = (
                    await conn.execute(
                        text(
                            "SELECT VERSION(), (SELECT VARIABLE_VALUE FROM "
                            "information_schema.SESSION_STATUS WHERE VARIABLE_NAME = 'Ssl_version')"
                        )
                    )
                ).one()
        except Exception:  # never leak driver errors (they may contain user and host names)
            return JSONResponse({"status": "error"}, status_code=503)
        return HealthOut(
            status="ok",
            version=row[0],
            tls=row[1] or "none",
            replica=engines.replica is not engines.primary,
        )

    @app.get("/notes", response_model=list[NoteOut])
    async def list_notes(
        session: SessionDep, q: Annotated[str, Query(max_length=200)] = ""
    ) -> list[NoteOut]:
        return [NoteOut.model_validate(n) for n in await repository.list_notes(session, q)]

    @app.post("/notes", response_model=NoteOut, status_code=201)
    async def create_note(session: SessionDep, data: NoteIn) -> NoteOut:
        return NoteOut.model_validate(await repository.create_note(session, data))

    @app.patch("/notes/{note_id}", response_model=NoteOut)
    async def patch_note(session: SessionDep, note_id: int, data: NotePatch) -> NoteOut:
        note = await repository.set_done(session, note_id, data.done)
        if note is None:
            raise HTTPException(status_code=404, detail="note not found")
        return NoteOut.model_validate(note)

    return app


app = create_app()
