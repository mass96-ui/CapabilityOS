from __future__ import annotations

import asyncio
import uuid

from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user
from app.database.session import AsyncSessionFactory
from app.main import app
from app.models.assessment import Assessment
from app.models.capability import Capability
from app.models.project import Project
from app.models.project_requirement import ProjectRequirement
from app.models.user import User
from app.models.user_capability import UserCapability


def _seed_journey() -> tuple[str, str, str, str]:
    async def seed() -> tuple[str, str, str, str]:
        async with AsyncSessionFactory() as session:
            suffix = uuid.uuid4().hex[:8]
            learner = User(
                first_name="Journey",
                last_name="Learner",
                username=f"journey_{suffix}",
                email=f"journey.{suffix}@test.local",
                password_hash="test-password-hash",
            )
            manager = User(
                first_name="Journey",
                last_name="Manager",
                username=f"journey_manager_{suffix}",
                email=f"journey.manager.{suffix}@test.local",
                password_hash="test-password-hash",
                role="manager",
            )
            capability = Capability(
                name=f"Journey capability {suffix}",
                slug=f"journey-capability-{suffix}",
                category="technical",
            )
            verified_capability = Capability(
                name=f"Verified journey capability {suffix}",
                slug=f"verified-journey-capability-{suffix}",
                category="technical",
            )
            session.add_all(
                [learner, manager, capability, verified_capability]
            )
            await session.flush()

            project = Project(
                name=f"Journey project {suffix}",
                description="Practice project.",
                status="open",
                project_type="practical",
                owner_id=manager.id,
            )
            assessment = Assessment(
                capability_id=capability.id,
                title=f"Journey assessment {suffix}",
                slug=f"journey-assessment-{suffix}",
                difficulty="beginner",
                is_active=True,
            )
            session.add_all([project, assessment])
            await session.flush()
            session.add_all(
                [
                    ProjectRequirement(
                        project_id=project.id,
                        capability_id=capability.id,
                        minimum_proficiency_level=3,
                        importance=2.0,
                        required=True,
                    ),
                    ProjectRequirement(
                        project_id=project.id,
                        capability_id=verified_capability.id,
                        minimum_proficiency_level=3,
                        importance=2.0,
                        required=True,
                    ),
                    UserCapability(
                        user_id=learner.id,
                        capability_id=capability.id,
                        proficiency_level=5,
                        score=100.0,
                        confidence=0.8,
                        verified=False,
                    ),
                    UserCapability(
                        user_id=learner.id,
                        capability_id=verified_capability.id,
                        proficiency_level=3,
                        score=60.0,
                        confidence=0.8,
                        verified=True,
                    ),
                ]
            )
            await session.commit()
            return learner.id, capability.id, project.id, verified_capability.id

    return asyncio.run(seed())


def _override_learner(user_id: str) -> None:
    async def get_test_user() -> User:
        return User(
            id=user_id,
            role="learner",
            is_superuser=False,
            is_active=True,
        )

    app.dependency_overrides[get_current_user] = get_test_user


def test_journey_uses_only_verified_levels_and_links_existing_steps():
    learner_id, capability_id, project_id, verified_capability_id = (
        _seed_journey()
    )
    _override_learner(learner_id)
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/learner/journey")

        assert response.status_code == 200
        data = response.json()
        recommendations = data["recommendations"]
        recommendation = next(
            item
            for item in recommendations
            if item["capability_id"] == capability_id
        )
        assert all(
            item["capability_id"] != verified_capability_id
            for item in recommendations
        )
        assert recommendation["capability_id"] == capability_id
        assert recommendation["verified_level"] is None
        assert recommendation["target_level"] == 3
        assert recommendation["gap"] == 3
        assert recommendation["projects"][0]["id"] == project_id
        assert recommendation["assessments"]
        assert data["recommendation_method"] == "verified_gap_rules"
        assert "deterministic" in data["limitation"]
    finally:
        app.dependency_overrides.pop(get_current_user, None)
