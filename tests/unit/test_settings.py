from __future__ import annotations

import ssl
from pathlib import Path

import pytest
from pydantic import ValidationError

from vdb_notes.settings import Settings

BASE = {"host": "db.example.test", "user": "app", "password": "unit-test-only", "database": "notes"}


def make(**overrides: object) -> Settings:
    return Settings.model_validate({**BASE, **overrides})


def test_url_escapes_credentials_and_forces_utf8mb4() -> None:
    settings = make(user="app@x", password="p@ss:w/rd")
    url = settings.url()
    assert url.startswith("mysql+aiomysql://app%40x:p%40ss%3Aw%2Frd@db.example.test:3306/notes")
    assert url.endswith("?charset=utf8mb4")


def test_replica_url_falls_back_to_primary() -> None:
    assert make().url(replica=True) == make().url()
    replica = make(replica_host="replica.example.test", replica_port=3307)
    assert replica.has_replica
    assert "@replica.example.test:3307/" in replica.url(replica=True)
    assert "@db.example.test:3306/" in replica.url()


def test_ssl_context_verifies_host_name(tmp_path: Path) -> None:
    assert make().ssl_context() is None
    ca = Path(ssl.get_default_verify_paths().cafile or "")
    if not ca.is_file():
        pytest.skip("no system CA bundle to load")
    context = make(ssl_ca=str(ca)).ssl_context()
    assert context is not None
    assert context.check_hostname is True
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.minimum_version >= ssl.TLSVersion.TLSv1_2


def test_validation() -> None:
    with pytest.raises(ValidationError):
        make(port=70000)
    with pytest.raises(ValidationError):
        make(pool_size=0)


def test_password_is_not_printed() -> None:
    assert "unit-test-only" not in repr(make())
