"""End-to-end tests against a real MariaDB (CI: TLS-only 10.11, 11.4 and 11.8 + a GTID replica).

Needs VDB_HOST, VDB_USER, VDB_PASSWORD, VDB_DATABASE; usually VDB_SSL_CA and VDB_REPLICA_HOST.
The schema is created by `alembic upgrade head` before the tests run.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import text

from vdb_notes.api import create_app
from vdb_notes.db import Engines
from vdb_notes.settings import Settings

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.environ.get("VDB_HOST"), reason="VDB_HOST not set"),
]

SEED = [
    ("Mua cà phê sữa đá", "Ghé quán đầu ngõ, mua hai ly mang về văn phòng."),
    ("Đặt vé tàu Hà Nội - Đà Nẵng", "Chọn giường nằm khoang bốn, khởi hành tối thứ Sáu."),
    ("Gọi điện cho bà Nguyễn Thị Hằng", "Hỏi lịch khám mắt."),
    ("Nấu phở bò cuối tuần", "Mua xương ống, quế, hồi và bánh phở tươi."),
]


@pytest.fixture(scope="session")
async def app() -> AsyncIterator[FastAPI]:
    application = create_app(Settings())
    async with application.router.lifespan_context(application):
        yield application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    engines: Engines = app.state.engines
    async with engines.primary.begin() as conn:
        await conn.execute(text("DELETE FROM notes"))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def wait_for_replica(app: FastAPI) -> None:
    """Replication is asynchronous; wait until the replica has the same rows as the primary."""
    engines: Engines = app.state.engines
    probe = text("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM notes")
    async with engines.primary.connect() as conn:
        expected = tuple((await conn.execute(probe)).one())
    for _ in range(100):
        async with engines.replica.connect() as conn:
            if tuple((await conn.execute(probe)).one()) == expected:
                return
        await asyncio.sleep(0.1)
    raise AssertionError("replica did not catch up")


async def seed(client: httpx.AsyncClient, app: FastAPI) -> None:
    for title, body in SEED:
        assert (await client.post("/notes", json={"title": title, "body": body})).status_code == 201
    await wait_for_replica(app)


async def test_health_reports_tls_and_replica(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "MariaDB" in body["version"]
    if os.environ.get("VDB_SSL_CA"):
        assert body["tls"].startswith("TLSv1.")
    assert body["replica"] is bool(os.environ.get("VDB_REPLICA_HOST"))


async def test_create_round_trips_vietnamese(client: httpx.AsyncClient) -> None:
    title = "Đặt vé tàu Hà Nội - Đà Nẵng: ă â đ ê ô ơ ư 🍜"
    response = await client.post("/notes", json={"title": f"  {title} "})
    assert response.status_code == 201
    note = response.json()
    assert note["title"] == title
    assert note["done"] is False
    assert note["created_at"]


async def test_validation(client: httpx.AsyncClient) -> None:
    assert (await client.post("/notes", json={"title": ""})).status_code == 422
    assert (await client.post("/notes", json={"title": "ă" * 201})).status_code == 422
    assert (await client.patch("/notes/999999999", json={"done": True})).status_code == 404


async def test_search_ignores_tone_marks_but_not_base_letters(
    client: httpx.AsyncClient, app: FastAPI
) -> None:
    await seed(client, app)

    async def first(q: str) -> str | None:
        data = (await client.get("/notes", params={"q": q})).json()
        return data[0]["title"] if data else None

    assert await first("ha nôi") == "Đặt vé tàu Hà Nội - Đà Nẵng"
    assert await first("NGUYÊN THI HĂNG") == "Gọi điện cho bà Nguyễn Thị Hằng"
    assert await first("ca phê") == "Mua cà phê sữa đá"  # needs innodb_ft_min_token_size=2
    assert await first("pho") is None  # ơ is a separate letter
    assert await first("phở") == "Nấu phở bò cuối tuần"
    assert len((await client.get("/notes", params={"q": "+++"})).json()) == len(SEED)


async def test_update_reads_and_writes_the_primary(client: httpx.AsyncClient) -> None:
    created = (await client.post("/notes", json={"title": "Học bài"})).json()
    response = await client.patch(f"/notes/{created['id']}", json={"done": True})
    assert response.status_code == 200
    assert response.json()["done"] is True


async def test_vietnamese_sort_order(app: FastAPI, client: httpx.AsyncClient) -> None:
    for title in ["Đào", "Dũng", "An", "Ân", "Ăn", "Bình"]:
        await client.post("/notes", json={"title": title})
    engines: Engines = app.state.engines
    async with engines.primary.connect() as conn:
        titles = (
            (await conn.execute(text("SELECT title FROM notes ORDER BY title"))).scalars().all()
        )
    assert titles == ["An", "Ăn", "Ân", "Bình", "Dũng", "Đào"]


async def test_replica_refuses_writes(app: FastAPI) -> None:
    if not os.environ.get("VDB_REPLICA_HOST"):
        pytest.skip("no replica configured")
    engines: Engines = app.state.engines
    with pytest.raises(Exception, match=r"read-only|READ-ONLY|1290|1836"):
        async with engines.replica.begin() as conn:
            await conn.execute(text("DELETE FROM notes"))
