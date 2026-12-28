from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str | None = Field(default=None, max_length=10_000)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title is required")
        return value

    @field_validator("body")
    @classmethod
    def strip_body(cls, value: str | None) -> str | None:
        value = value.strip() if value is not None else None
        return value or None


class NotePatch(BaseModel):
    done: bool


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    body: str | None
    done: bool
    created_at: datetime


class HealthOut(BaseModel):
    status: str
    version: str | None = None
    tls: str | None = None
    replica: bool = False
