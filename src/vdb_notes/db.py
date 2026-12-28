"""Async engines for the primary and the read replica, and a session that routes between them.

Reads go to the replica; anything that writes (flush, INSERT/UPDATE/DELETE) and everything after
the first write in a session goes to the primary, so a request always reads its own writes.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Delete, Insert, Update
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session

from .settings import Settings


@dataclass(frozen=True)
class Engines:
    primary: AsyncEngine
    replica: AsyncEngine

    async def dispose(self) -> None:
        await self.primary.dispose()
        if self.replica is not self.primary:
            await self.replica.dispose()


def _engine(settings: Settings, *, replica: bool) -> AsyncEngine:
    connect_args: dict[str, Any] = {"connect_timeout": settings.connect_timeout_s}
    context = settings.ssl_context()
    if context is not None:
        connect_args["ssl"] = context
    return create_async_engine(
        settings.url(replica=replica),
        pool_size=settings.pool_size,
        max_overflow=settings.max_overflow,
        pool_recycle=settings.pool_recycle_s,  # reconnect after failover / idle timeouts
        pool_pre_ping=True,  # drop dead connections before handing them out
        connect_args=connect_args,
    )


def create_engines(settings: Settings) -> Engines:
    primary = _engine(settings, replica=False)
    replica = _engine(settings, replica=True) if settings.has_replica else primary
    return Engines(primary=primary, replica=replica)


class RoutingSession(Session):
    """Sync-side session used by AsyncSession; picks the engine per statement."""

    def __init__(self, *args: Any, engines: Engines, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._engines = engines
        self._wrote = False

    def get_bind(self, mapper: Any = None, clause: Any = None, **kw: Any) -> Engine:
        if self._flushing or isinstance(clause, Insert | Update | Delete):
            self._wrote = True
        if self._wrote or self.info.get("use_primary"):
            return self._engines.primary.sync_engine
        return self._engines.replica.sync_engine


def session_factory(engines: Engines) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        sync_session_class=RoutingSession,
        expire_on_commit=False,
        engines=engines,
    )


async def session_scope(factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    async with factory() as session:
        yield session
