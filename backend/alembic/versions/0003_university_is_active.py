"""Add universities.is_active (schema requires it; endpoint 500s without it).

Revision ID: 0003_university_is_active
Revises: 0002_ticket_resolved_at
Create Date: 2026-10-16

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_university_is_active"
down_revision: str | None = "0002_ticket_resolved_at"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "universities",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
    )


def downgrade() -> None:
    op.drop_column("universities", "is_active")
