"""add ai_digital_twins table

Revision ID: a1b2c3d4e5f7
Revises: d4e5f6a7b8c9
Create Date: 2026-11-11 16:00:00.000000

Adds the ai_digital_twins table which stores computed capability twin
snapshots. This is an additive migration — no existing tables or columns
are modified. Fully reversible via downgrade().
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f7"
down_revision: str | None = "d4e5f6a7b8c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_digital_twins",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column(
            "algorithm_version",
            sa.String(20),
            nullable=False,
            server_default="1.0",
        ),
        sa.Column(
            "twin_schema_version",
            sa.String(10),
            nullable=False,
            server_default="1",
        ),
        sa.Column(
            "total_capabilities",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "gap_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "stale_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "is_current",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column("twin_data_json", sa.Text(), nullable=False),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_ai_digital_twins_user_id",
        "ai_digital_twins",
        ["user_id"],
    )
    op.create_index(
        "ix_ai_digital_twins_user_current",
        "ai_digital_twins",
        ["user_id", "is_current"],
    )
    op.create_index(
        "ix_ai_digital_twins_computed_at",
        "ai_digital_twins",
        ["computed_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_ai_digital_twins_computed_at", table_name="ai_digital_twins")
    op.drop_index("ix_ai_digital_twins_user_current", table_name="ai_digital_twins")
    op.drop_index("ix_ai_digital_twins_user_id", table_name="ai_digital_twins")
    op.drop_table("ai_digital_twins")
