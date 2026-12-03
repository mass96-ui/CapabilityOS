"""
AIDigitalTwin SQLAlchemy model.

Stores computed twin snapshots per user.
is_current=True marks the latest snapshot for quick retrieval.
Previous snapshots (is_current=False) are retained for history.

Design notes:
- No foreign key to users.id declared — the twin is advisory and
  decoupled from the User domain. UserCapability and Capability
  records remain authoritative; this table only stores derived output.
- algorithm_version and twin_schema_version enable forward compatibility
  and audit of which computation logic produced each snapshot.
"""
from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class AIDigitalTwin(Base):
    """
    AI-computed capability twin snapshot.

    Advisory only. Never modifies UserCapability, AssessmentEvidence,
    or CapabilityScoreHistory.
    """

    __tablename__ = "ai_digital_twins"

    __table_args__ = (
        Index("ix_ai_digital_twins_user_id", "user_id"),
        Index("ix_ai_digital_twins_user_current", "user_id", "is_current"),
        Index("ix_ai_digital_twins_computed_at", "computed_at"),
    )

    # ==========================================================
    # Primary Key
    # ==========================================================

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    # ==========================================================
    # User reference — opaque string, not a FK
    # ==========================================================

    user_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    # ==========================================================
    # Versioning
    # algorithm_version: computation logic version ("1.0")
    # twin_schema_version: JSON payload schema version ("1")
    # ==========================================================

    algorithm_version: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="1.0",
    )

    twin_schema_version: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="1",
    )

    # ==========================================================
    # Summary counters (denormalized for fast listing queries)
    # ==========================================================

    total_capabilities: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    gap_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    stale_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # ==========================================================
    # Recency flag
    # ==========================================================

    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # ==========================================================
    # Full twin payload (JSON, schema governed by twin_schema_version)
    # ==========================================================

    twin_data_json: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # ==========================================================
    # Timestamps
    # ==========================================================

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        return (
            f"AIDigitalTwin("
            f"id={self.id!r}, "
            f"user_id={self.user_id!r}, "
            f"algorithm_version={self.algorithm_version!r}, "
            f"gap_count={self.gap_count!r}, "
            f"is_current={self.is_current!r}"
            f")"
        )
