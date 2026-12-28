"""The OpenAPI contract: request bodies are JSON and the DB session is never a parameter."""

from typing import Any

from vdb_notes.api import create_app
from vdb_notes.settings import Settings


def _openapi() -> dict[str, Any]:
    settings = Settings.model_validate(
        {"host": "db.example.test", "user": "app", "password": "unit-test-only", "database": "n"}
    )
    return create_app(settings).openapi()


def test_session_dependency_is_not_exposed() -> None:
    for path, item in _openapi()["paths"].items():
        for operation in item.values():
            names = {p["name"] for p in operation.get("parameters", [])}
            assert "session" not in names, f"{path} exposes the DB session as a parameter"


def test_bodies_and_parameters() -> None:
    paths = _openapi()["paths"]
    assert "requestBody" in paths["/notes"]["post"]
    assert "requestBody" in paths["/notes/{note_id}"]["patch"]
    assert {p["name"] for p in paths["/notes"]["get"]["parameters"]} == {"q"}
    assert {p["name"] for p in paths["/notes/{note_id}"]["patch"]["parameters"]} == {"note_id"}
