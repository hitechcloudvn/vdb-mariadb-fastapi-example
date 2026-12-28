from __future__ import annotations

import pytest
from pydantic import ValidationError

from vdb_notes.repository import search_terms
from vdb_notes.schemas import NoteIn


def test_note_in_trims_and_counts_characters() -> None:
    assert NoteIn(title="  Nấu phở bò ", body="  ").model_dump() == {
        "title": "Nấu phở bò",
        "body": None,
    }
    assert len(NoteIn(title="ă" * 200).title) == 200
    with pytest.raises(ValidationError):
        NoteIn(title="ă" * 201)
    with pytest.raises(ValidationError):
        NoteIn(title="   ")


def test_search_terms_strip_operators() -> None:
    assert search_terms("  Hà   Nội 2026 ") == "Hà Nội 2026"
    assert search_terms('+phở -bò "cà phê"* (x) ~y @3 <z>') == "phở bò cà phê x y 3 z"
    assert search_terms("'; DROP TABLE notes; --") == "DROP TABLE notes"
    assert search_terms("a_b") == "a b"
