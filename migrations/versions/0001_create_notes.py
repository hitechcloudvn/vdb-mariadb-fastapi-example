"""create notes

Revision ID: 0001
Revises:
Create Date: 2026-12-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COLLATION = "utf8mb4_uca1400_vietnamese_ai_ci"


def upgrade() -> None:
    op.create_table(
        "notes",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("done", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()
        ),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate=COLLATION,
    )
    op.create_index("notes_done_id", "notes", ["done", "id"])
    # InnoDB FULLTEXT. Two-letter Vietnamese syllables need innodb_ft_min_token_size=2.
    op.create_index("notes_title_body", "notes", ["title", "body"], mysql_prefix="FULLTEXT")


def downgrade() -> None:
    op.drop_table("notes")
