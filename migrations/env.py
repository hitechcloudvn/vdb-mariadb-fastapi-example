"""Alembic environment: async engine on the primary, built from VDB_* settings."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection

from vdb_notes.db import create_engines
from vdb_notes.models import Base
from vdb_notes.settings import get_settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_offline() -> None:
    context.configure(
        url=get_settings().url().replace("+aiomysql", ""),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def _run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engines = create_engines(get_settings())
    try:
        async with engines.primary.connect() as connection:
            await connection.run_sync(_run)
    finally:
        await engines.dispose()


if context.is_offline_mode():
    run_offline()
else:
    asyncio.run(run_online())
