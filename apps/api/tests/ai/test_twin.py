"""
Tests for Capability Digital Twin — service and API layers.

Uses the existing test patterns from tests/conftest.py:
  - sync TestClient from fastapi.testclient
  - dependency_overrides for auth
  - asyncio.run() for async setup helpers
  - AsyncSessionFactory for direct DB interaction
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.ai.domain.twin import EvidenceFreshness, GapPriority, Trajectory
from app.ai.services.twin_service import (
    TwinService,
    _analyze_gap,
    _classify_freshness,
    _classify_trajectory,
)
from app.database.session import AsyncSessionFactory
from app.models.capability import Capability
from app.models.capability_score_history import CapabilityScoreHistory
from app.models.user import User
from app.models.user_capability import UserCapability

# Unique suffix per test session prevents UNIQUE constraint failures
# when the shared SQLite DB is not wiped between consecutive test runs.
_RUN_ID = uuid.uuid4().hex[:8]


# ===========================================================
# Helpers
# ===========================================================

NOW = datetime(2026, 11, 18, 10, 0, 0, tzinfo=UTC)


def _user(uid: str = "twin-user-1", email: str = "twin@test.local") -> User:
    uid = f"{uid}-{_RUN_ID}"
    return User(
        id=uid,
        first_name="Twin",
        last_name="Tester",
        username=uid.replace("-", "_"),
        email=f"{_RUN_ID}-{email}",
        password_hash="test-hash",
        is_active=True,
        is_verified=True,
        is_superuser=False,
        role="learner",
    )


def _capability(cid: str = "cap-1", name: str = "Python") -> Capability:
    unique_cid = f"{cid}-{_RUN_ID}"
    return Capability(
        id=unique_cid,
        name=f"{name}-{_RUN_ID}",
        slug=unique_cid,
        description=f"Test capability {name}",
        category="technical",
        is_active=True,
    )


def _user_capability(
    uid: str,
    cid: str,
    proficiency_level: int = 2,
    score: float = 50.0,
    confidence: float = 0.6,
    last_assessed_at: datetime | None = None,
) -> UserCapability:
    return UserCapability(
        user_id=f"{uid}-{_RUN_ID}",
        capability_id=f"{cid}-{_RUN_ID}",
        proficiency_level=proficiency_level,
        score=score,
        confidence=confidence,
        verified=False,
        last_assessed_at=last_assessed_at or datetime.now(UTC),
    )


def _history(
    uid: str,
    cid: str,
    score: float,
    days_ago: int = 10,
) -> CapabilityScoreHistory:
    return CapabilityScoreHistory(
        user_id=f"{uid}-{_RUN_ID}",
        capability_id=f"{cid}-{_RUN_ID}",
        score=score,
        proficiency=None,
        confidence=0.7,
        source="assessment",
        created_at=datetime.now(UTC) - timedelta(days=days_ago),
    )


# ===========================================================
# Unit tests — freshness classifier
# ===========================================================

class TestClassifyFreshness:
    def test_never_assessed_returns_never(self):
        f, days, note = _classify_freshness(None, NOW)
        assert f == EvidenceFreshness.NEVER_ASSESSED
        assert days is None
        assert "No assessment history" in note

    def test_fresh_within_90_days(self):
        assessed = NOW - timedelta(days=30)
        f, days, note = _classify_freshness(assessed, NOW)
        assert f == EvidenceFreshness.FRESH
        assert days == 30
        assert "30" in note

    def test_aging_between_90_and_180_days(self):
        assessed = NOW - timedelta(days=120)
        f, days, _note = _classify_freshness(assessed, NOW)
        assert f == EvidenceFreshness.AGING
        assert days == 120

    def test_stale_over_180_days(self):
        assessed = NOW - timedelta(days=200)
        f, days, note = _classify_freshness(assessed, NOW)
        assert f == EvidenceFreshness.STALE
        assert days == 200
        assert "overdue" in note.lower()

    def test_naive_datetime_handled(self):
        """Naive datetime should be treated as UTC without raising."""
        naive = datetime(2026, 1, 1, 0, 0, 0)  # no tzinfo
        f, _, _ = _classify_freshness(naive, NOW)
        assert f in EvidenceFreshness.__members__.values()

    def test_exactly_at_fresh_boundary(self):
        assessed = NOW - timedelta(days=90)
        f, _, _ = _classify_freshness(assessed, NOW)
        assert f == EvidenceFreshness.AGING  # 90 is not < 90

    def test_exactly_at_aging_boundary(self):
        assessed = NOW - timedelta(days=180)
        f, _, _ = _classify_freshness(assessed, NOW)
        assert f == EvidenceFreshness.STALE  # 180 is not < 180


# ===========================================================
# Unit tests — trajectory classifier
# ===========================================================

class TestClassifyTrajectory:
    def _h(self, score: float, days_ago: int = 0):
        """Create a lightweight fake history entry for unit testing."""
        from types import SimpleNamespace
        return SimpleNamespace(
            score=score,
            created_at=NOW - timedelta(days=days_ago),
        )

    def test_insufficient_data_with_zero_entries(self):
        t, basis = _classify_trajectory([])
        assert t == Trajectory.INSUFFICIENT_DATA
        assert "0" in basis

    def test_insufficient_data_with_one_entry(self):
        t, _basis = _classify_trajectory([self._h(70, 10)])
        assert t == Trajectory.INSUFFICIENT_DATA

    def test_improving(self):
        history = [self._h(50, 20), self._h(60, 10), self._h(70, 0)]
        t, basis = _classify_trajectory(history)
        assert t == Trajectory.IMPROVING
        assert "improved" in basis.lower()

    def test_declining(self):
        history = [self._h(80, 20), self._h(70, 10), self._h(60, 0)]
        t, _basis = _classify_trajectory(history)
        assert t == Trajectory.DECLINING

    def test_stable_small_delta(self):
        history = [self._h(70, 20), self._h(72, 10), self._h(71, 0)]
        t, _ = _classify_trajectory(history)
        assert t == Trajectory.STABLE

    def test_uses_last_three_entries(self):
        # 10 entries, only last 3 matter
        history = [self._h(10, 100 - i) for i in range(10)]
        history[-1].score = 60
        history[-2].score = 55
        history[-3].score = 50
        t, _ = _classify_trajectory(history)
        # delta = 60 - 50 = 10 > 5 → improving
        assert t == Trajectory.IMPROVING


# ===========================================================
# Unit tests — gap analyzer
# ===========================================================

class TestAnalyzeGap:
    def test_never_assessed_is_high_priority_gap(self):
        is_gap, reason, priority = _analyze_gap(1, 0.5, EvidenceFreshness.NEVER_ASSESSED, 0)
        assert is_gap is True
        assert priority == GapPriority.HIGH
        assert reason is not None

    def test_emerging_low_confidence_is_high_gap(self):
        is_gap, reason, priority = _analyze_gap(1, 0.3, EvidenceFreshness.FRESH, 20.0)
        assert is_gap is True
        assert priority == GapPriority.HIGH
        assert "30%" in reason

    def test_emerging_moderate_confidence_is_medium_gap(self):
        is_gap, reason, priority = _analyze_gap(1, 0.6, EvidenceFreshness.FRESH, 40.0)
        assert is_gap is True
        assert priority == GapPriority.MEDIUM
        assert "emerging" in reason

    def test_developing_is_low_gap(self):
        is_gap, reason, priority = _analyze_gap(2, 0.7, EvidenceFreshness.FRESH, 55.0)
        assert is_gap is True
        assert priority == GapPriority.LOW
        assert "developing" in reason

    def test_proficient_fresh_is_not_gap(self):
        is_gap, reason, priority = _analyze_gap(3, 0.8, EvidenceFreshness.FRESH, 75.0)
        assert is_gap is False
        assert reason is None
        assert priority is None

    def test_advanced_fresh_is_not_gap(self):
        is_gap, _, _ = _analyze_gap(4, 0.9, EvidenceFreshness.FRESH, 90.0)
        assert is_gap is False

    def test_proficient_stale_is_low_gap(self):
        is_gap, reason, priority = _analyze_gap(3, 0.8, EvidenceFreshness.STALE, 75.0)
        assert is_gap is True
        assert priority == GapPriority.LOW
        assert "proficient" in reason

    def test_proficient_aging_is_not_gap(self):
        """Aging (not stale) proficient capability should not be a gap."""
        is_gap, _, _ = _analyze_gap(3, 0.8, EvidenceFreshness.AGING, 75.0)
        assert is_gap is False


# ===========================================================
# Integration tests — TwinService
# ===========================================================

@pytest.mark.asyncio
async def test_twin_service_builds_empty_twin_for_new_learner():
    """A user with no UserCapability records gets a twin with empty lists."""
    user = _user(uid="twin-empty-user", email="twin-empty@test.local")
    async with AsyncSessionFactory() as session:
        session.add(user)
        await session.commit()

        service = TwinService(session)
        twin = await service.build_and_save(user.id)

        assert twin.user_id == user.id
        assert twin.summary.total_capabilities == 0
        assert twin.summary.gap_count == 0
        assert twin.capabilities == []
        assert twin.gaps == []
        assert twin.disclaimer != ""
        assert twin.algorithm_version == "1.0"
        assert twin.twin_schema_version == "1"


@pytest.mark.asyncio
async def test_twin_service_identifies_gap_for_emerging_capability():
    """A user with an emerging capability should have it in the gaps list."""
    uid = "twin-gap-user"
    cid = "twin-cap-python"
    user = _user(uid=uid, email="twin-gap@test.local")
    cap = _capability(cid=cid, name="Python")
    uc = _user_capability(uid, cid, proficiency_level=1, score=20.0, confidence=0.3)

    async with AsyncSessionFactory() as session:
        session.add(user)
        session.add(cap)
        session.add(uc)
        await session.commit()

        service = TwinService(session)
        twin = await service.build_and_save(user.id)

        assert twin.summary.gap_count == 1
        assert len(twin.gaps) == 1
        gap = twin.gaps[0]
        assert gap.capability_id == cap.id
        assert gap.is_gap is True
        assert gap.gap_priority in (GapPriority.HIGH, GapPriority.MEDIUM)
        assert gap.gap_reason is not None


@pytest.mark.asyncio
async def test_twin_service_no_gap_for_proficient_fresh_capability():
    """A proficient capability assessed recently should not be a gap."""
    uid = "twin-no-gap-user"
    cid = "twin-cap-sql"
    user = _user(uid=uid, email="twin-nogap@test.local")
    cap = _capability(cid=cid, name="SQL")
    uc = _user_capability(
        uid, cid,
        proficiency_level=3,
        score=78.0,
        confidence=0.85,
        last_assessed_at=datetime.now(UTC) - timedelta(days=10),
    )

    async with AsyncSessionFactory() as session:
        session.add(user)
        session.add(cap)
        session.add(uc)
        await session.commit()

        service = TwinService(session)
        twin = await service.build_and_save(user.id)

        assert twin.summary.gap_count == 0
        assert twin.gaps == []


@pytest.mark.asyncio
async def test_twin_service_get_current_returns_latest():
    """get_current returns the most recently saved twin."""
    uid = "twin-current-user"
    user = _user(uid=uid, email="twin-current@test.local")

    async with AsyncSessionFactory() as session:
        session.add(user)
        await session.commit()

        service = TwinService(session)
        # Build twice
        await service.build_and_save(user.id)
        twin2 = await service.build_and_save(user.id)

        current = await service.get_current(user.id)
        assert current is not None
        assert current.twin_id == twin2.twin_id


@pytest.mark.asyncio
async def test_twin_service_raises_for_unknown_user():
    async with AsyncSessionFactory() as session:
        service = TwinService(session)
        from app.core.exceptions import NotFoundError
        with pytest.raises(NotFoundError):
            await service.build_and_save("nonexistent-user-id")


@pytest.mark.asyncio
async def test_twin_includes_trajectory_from_history():
    """Trajectory should be 'improving' when score improved across 3 evaluations."""
    uid = "twin-traj-user"
    cid = "twin-cap-traj"
    user = _user(uid=uid, email="twin-traj@test.local")
    cap = _capability(cid=cid, name="Trajectory Cap")
    uc = _user_capability(uid, cid, proficiency_level=3, score=75.0, confidence=0.8)

    h1 = _history(uid, cid, score=50.0, days_ago=30)
    h2 = _history(uid, cid, score=60.0, days_ago=20)
    h3 = _history(uid, cid, score=75.0, days_ago=5)

    async with AsyncSessionFactory() as session:
        session.add(user)
        session.add(cap)
        session.add(uc)
        session.add(h1)
        session.add(h2)
        session.add(h3)
        await session.commit()

        service = TwinService(session)
        twin = await service.build_and_save(user.id)

        assert len(twin.capabilities) == 1
        item = twin.capabilities[0]
        assert item.trajectory == Trajectory.IMPROVING


# ===========================================================
# API endpoint tests
# ===========================================================

class TestTwinAPI:
    def test_get_my_twin_requires_auth(self, client: TestClient):
        response = client.get("/api/v1/ai/twin/me")
        assert response.status_code == 401

    def test_refresh_my_twin_requires_auth(self, client: TestClient):
        response = client.post("/api/v1/ai/twin/me/refresh")
        assert response.status_code == 401

    def test_get_user_twin_requires_manager_role(self, client: TestClient):
        """Learner role cannot access another user's twin."""
        from app.core.dependencies import get_current_user
        from app.main import app

        learner = _user(uid="twin-api-learner", email="twin-api-learner@test.local")

        async def setup():
            async with AsyncSessionFactory() as s:
                s.add(learner)
                await s.commit()

        asyncio.run(setup())

        async def override():
            return learner

        app.dependency_overrides[get_current_user] = override
        try:
            response = client.get("/api/v1/ai/twin/users/some-other-user-id")
            assert response.status_code == 403
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    def test_refresh_then_get_my_twin(self, client: TestClient):
        """POST /me/refresh builds twin; GET /me returns it."""
        from app.core.dependencies import get_current_user
        from app.main import app

        uid = "twin-api-flow-user"
        user = _user(uid=uid, email="twin-api-flow@test.local")

        async def setup():
            async with AsyncSessionFactory() as s:
                s.add(user)
                await s.commit()

        asyncio.run(setup())

        async def override():
            return user

        app.dependency_overrides[get_current_user] = override
        try:
            # Refresh
            r = client.post("/api/v1/ai/twin/me/refresh")
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["message"] == "Capability Digital Twin built successfully."
            twin = body["twin"]
            assert twin["user_id"] == user.id
            assert "disclaimer" in twin
            assert twin["algorithm_version"] == "1.0"
            assert twin["twin_schema_version"] == "1"
            assert "summary" in twin
            assert "capabilities" in twin
            assert "gaps" in twin

            # GET should return same twin
            r2 = client.get("/api/v1/ai/twin/me")
            assert r2.status_code == 200, r2.text
            twin2 = r2.json()
            assert twin2["user_id"] == user.id
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    def test_get_my_twin_404_when_none_built(self, client: TestClient):
        """404 when no twin has been built yet."""
        from app.core.dependencies import get_current_user
        from app.main import app

        uid = "twin-api-no-twin-user"
        user = _user(uid=uid, email="twin-no-twin@test.local")

        async def setup():
            async with AsyncSessionFactory() as s:
                s.add(user)
                await s.commit()

        asyncio.run(setup())

        async def override():
            return user

        app.dependency_overrides[get_current_user] = override
        try:
            response = client.get("/api/v1/ai/twin/me")
            assert response.status_code == 404
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    def test_manager_can_read_learner_twin(self, client: TestClient):
        """Manager can retrieve a learner's twin after the learner builds it."""
        from app.core.dependencies import get_current_user
        from app.main import app

        uid = "twin-managed-learner"
        manager_uid = f"twin-manager-user-{_RUN_ID}"
        user = _user(uid=uid, email="twin-managed@test.local")
        manager = User(
            id=manager_uid,
            first_name="Manager",
            last_name="User",
            username=f"twin_manager_{_RUN_ID}",
            email=f"{_RUN_ID}-twin-manager@test.local",
            password_hash="test-hash",
            is_active=True,
            is_verified=True,
            is_superuser=False,
            role="manager",
        )

        async def setup():
            async with AsyncSessionFactory() as s:
                s.add(user)
                s.add(manager)
                await s.commit()

        asyncio.run(setup())

        # Learner builds twin
        async def learner_override():
            return user

        app.dependency_overrides[get_current_user] = learner_override
        try:
            r = client.post("/api/v1/ai/twin/me/refresh")
            assert r.status_code == 200
        finally:
            app.dependency_overrides.pop(get_current_user, None)

        # Manager reads learner's twin
        async def manager_override():
            return manager

        app.dependency_overrides[get_current_user] = manager_override
        try:
            r = client.get(f"/api/v1/ai/twin/users/{user.id}")
            assert r.status_code == 200, r.text
            assert r.json()["user_id"] == user.id
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    def test_ai_health_no_auth_required(self, client: TestClient):
        response = client.get("/api/v1/ai/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["algorithm_version"] == "1.0"
        assert "capability_digital_twin" in body["features_active"]
