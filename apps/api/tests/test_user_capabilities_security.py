from __future__ import annotations

import asyncio
import uuid

from app.core.dependencies import get_current_user
from app.database.session import AsyncSessionFactory
from app.main import app
from app.models.capability import Capability
from app.models.user import User
from app.models.user_capability import UserCapability
from fastapi.testclient import TestClient


def _seed_capability_profile() -> tuple[str, str, str]:
    async def seed() -> tuple[str, str, str]:
        async with AsyncSessionFactory() as session:
            suffix = uuid.uuid4().hex[:8]
            owner = User(
                first_name="Capability",
                last_name="Owner",
                username=f"cap_owner_{suffix}",
                email=f"cap.owner.{suffix}@test.local",
                password_hash="test-password-hash",
            )
            other_user = User(
                first_name="Other",
                last_name="Learner",
                username=f"cap_other_{suffix}",
                email=f"cap.other.{suffix}@test.local",
                password_hash="test-password-hash",
            )
            capability = Capability(
                name=f"Verified capability {suffix}",
                slug=f"verified-capability-{suffix}",
                category="technical",
            )
            session.add_all([owner, other_user, capability])
            await session.flush()
            session.add(
                UserCapability(
                    user_id=owner.id,
                    capability_id=capability.id,
                    proficiency_level=4,
                    score=85.0,
                    confidence=0.9,
                    verified=True,
                )
            )
            await session.commit()
            return owner.id, other_user.id, capability.id

    return asyncio.run(seed())


def _override_user(user_id: str, role: str = "learner") -> None:
    async def get_test_user() -> User:
        return User(
            id=user_id,
            role=role,
            is_superuser=False,
            is_active=True,
        )

    app.dependency_overrides[get_current_user] = get_test_user


def _clear_override() -> None:
    app.dependency_overrides.pop(get_current_user, None)


def test_user_capability_endpoints_require_authentication():
    with TestClient(app) as client:
        read_response = client.get(
            "/api/v1/users/00000000-0000-0000-0000-000000000001/capabilities"
        )
        write_response = client.post(
            "/api/v1/users/00000000-0000-0000-0000-000000000001/capabilities",
            json={
                "capability_id": "00000000-0000-0000-0000-000000000002",
                "verified": True,
            },
        )

    assert read_response.status_code == 401
    assert write_response.status_code == 401


def test_learner_can_read_own_capabilities_but_not_another_users():
    owner_id, other_user_id, _ = _seed_capability_profile()
    _override_user(owner_id)
    try:
        with TestClient(app) as client:
            own_response = client.get(
                f"/api/v1/users/{owner_id}/capabilities"
            )
            other_response = client.get(
                f"/api/v1/users/{other_user_id}/capabilities"
            )

        assert own_response.status_code == 200
        assert own_response.json()[0]["verified"] is True
        assert other_response.status_code == 403
    finally:
        _clear_override()


def test_manager_can_read_another_users_capabilities():
    owner_id, _, _ = _seed_capability_profile()
    _override_user("manager-test-user", role="manager")
    try:
        with TestClient(app) as client:
            response = client.get(
                f"/api/v1/users/{owner_id}/capabilities"
            )

        assert response.status_code == 200
        assert response.json()[0]["verified"] is True
    finally:
        _clear_override()


def test_learner_cannot_create_verified_capability():
    owner_id, _, capability_id = _seed_capability_profile()
    _override_user(owner_id)
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/users/{owner_id}/capabilities",
                json={
                    "capability_id": capability_id,
                    "proficiency_level": 5,
                    "score": 100,
                    "confidence": 1,
                    "verified": True,
                },
            )

        assert response.status_code == 403
    finally:
        _clear_override()


def test_manager_can_create_verified_capability():
    _, other_user_id, capability_id = _seed_capability_profile()
    _override_user("manager-test-user", role="manager")
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/users/{other_user_id}/capabilities",
                json={
                    "capability_id": capability_id,
                    "proficiency_level": 4,
                    "score": 85,
                    "confidence": 0.9,
                    "verified": True,
                },
            )

        assert response.status_code == 201
        assert response.json()["verified"] is True
    finally:
        _clear_override()
