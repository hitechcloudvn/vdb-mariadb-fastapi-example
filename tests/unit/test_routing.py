"""RoutingSession sends reads to the replica and writes (and later reads) to the primary."""

from __future__ import annotations

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import create_async_engine

from vdb_notes.db import Engines, RoutingSession
from vdb_notes.models import Note


def engines() -> Engines:
    # Engines are lazy: nothing connects in these tests.
    return Engines(
        primary=create_async_engine("mysql+aiomysql://u:p@primary.example.test/db"),
        replica=create_async_engine("mysql+aiomysql://u:p@replica.example.test/db"),
    )


def test_reads_use_replica_until_the_first_write() -> None:
    e = engines()
    session = RoutingSession(engines=e)
    assert session.get_bind(clause=select(Note)) is e.replica.sync_engine
    assert session.get_bind(clause=insert(Note)) is e.primary.sync_engine
    # read-your-own-writes: after a write, reads stick to the primary
    assert session.get_bind(clause=select(Note)) is e.primary.sync_engine


def test_update_and_delete_go_to_primary() -> None:
    e = engines()
    assert RoutingSession(engines=e).get_bind(clause=update(Note)) is e.primary.sync_engine
    assert RoutingSession(engines=e).get_bind(clause=delete(Note)) is e.primary.sync_engine


def test_use_primary_flag() -> None:
    e = engines()
    session = RoutingSession(engines=e)
    session.info["use_primary"] = True
    assert session.get_bind(clause=select(Note)) is e.primary.sync_engine
