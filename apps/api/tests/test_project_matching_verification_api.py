from __future__ import annotations

import asyncio
import uuid

from app.core.dependencies import get_current_user
from app.database.session import AsyncSessionFactory
from app.main import app
from app.models.capability import Capability
from app.models.project import Project
from app.models.project_requirement import ProjectRequirement
from app.models.user import User
from app.models.user_capability import UserCapability
from fastapi.testclient import TestClient


def _seed_unverified_match() -> tuple[str, str]:
    async def seed() -> tuple[str, str]:
        async with AsyncSessionFactory() as session:
            suffix = uuid.uuid4().hex[:8]
            learner = User(
                first_name="Unverified",
                last_name="Learner",
                username=f"unverified_{suffix}",
                email=f"unverified.{suffix}@test.local",
                password_hash="test-password-hash",
            )
            manager = User(
                first_name="Project",
                last_name="Owner",
                username=f"project_owner_{suffix}",
                email=f"project.owner.{suffix}@test.local",
                password_hash="test-password-hash",
                role="manager",
            )
            capability = Capability(
                name=f"Unverified capability {suffix}",
                slug=f"unverified-capability-{suffix}",
                category="technical",
            )
            session.add_all([learner, manager, capability])
            await session.flush()

            project = Project(
                name=f"Verification project {suffix}",
                description="Requires verified capability evidence.",
                status="open",
                project_type="practical",
                owner_id=manager.id,
            )
            session.add(project)
            await session.flush()
            session.add_all(
                [
                    ProjectRequirement(
                        project_id=project.id,
                        capability_id=capability.id,
                        minimum_proficiency_level=3,
                        importance=1.0,
                        required=True,
                    ),
                    UserCapability(
                        user_id=learner.id,
                        capability_id=capability.id,
                        proficiency_level=5,
                        score=100.0,
                        confidence=1.0,
                        verified=False,
                    ),
                ]
            )
            await session.commit()
            return learner.id, project.id

    return asyncio.run(seed())


def test_project_match_does_not_count_unverified_capability():
    learner_id, project_id = _seed_unverified_match()

    async def get_test_user() -> User:
        return User(
            id=learner_id,
            role="learner",
            is_superuser=False,
            is_active=True,
        )

    app.dependency_overrides[get_current_user] = get_test_user
    try:
        with TestClient(app) as client:
            response = client.get(
                f"/api/v1/projects/{project_id}/match"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["eligible"] is False
        assert data["matched"] == []
        assert data["missing"][0]["status"] == "unverified"
        assert data["missing"][0]["current_level"] is None
    finally:
        app.dependency_overrides.pop(get_current_user, None)
