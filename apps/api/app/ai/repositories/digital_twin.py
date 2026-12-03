"""AIDigitalTwin async repository."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.models.digital_twin import AIDigitalTwin


class AIDigitalTwinRepository:
    """
    Persistence layer for AIDigitalTwin snapshots.

    One user can have multiple snapshots over time.
    is_current=True marks the latest snapshot for quick retrieval.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_current(self, user_id: str) -> AIDigitalTwin | None:
        """Return the most recent twin snapshot for a user, or None."""
        result = await self.session.execute(
            select(AIDigitalTwin)
            .where(
                AIDigitalTwin.user_id == user_id,
                AIDigitalTwin.is_current.is_(True),
            )
            .order_by(AIDigitalTwin.computed_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def save(
        self,
        *,
        user_id: str,
        algorithm_version: str,
        twin_schema_version: str,
        total_capabilities: int,
        gap_count: int,
        stale_count: int,
        twin_data_json: str,
    ) -> AIDigitalTwin:
        """
        Save a new twin snapshot and mark all previous snapshots
        for this user as not current.
        """
        # Mark previous current twins as historical
        await self.session.execute(
            update(AIDigitalTwin)
            .where(
                AIDigitalTwin.user_id == user_id,
                AIDigitalTwin.is_current.is_(True),
            )
            .values(is_current=False)
        )

        now = datetime.now(UTC)

        twin = AIDigitalTwin(
            user_id=user_id,
            algorithm_version=algorithm_version,
            twin_schema_version=twin_schema_version,
            total_capabilities=total_capabilities,
            gap_count=gap_count,
            stale_count=stale_count,
            is_current=True,
            twin_data_json=twin_data_json,
            computed_at=now,
            created_at=now,
        )

        self.session.add(twin)
        await self.session.commit()
        await self.session.refresh(twin)

        return twin
