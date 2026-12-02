from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assessment import Assessment
from app.models.capability import Capability
from app.models.project import Project
from app.models.project_requirement import ProjectRequirement
from app.models.user_capability import UserCapability
from app.schemas.adaptive_journey import (
    AdaptiveJourneyResponse,
    JourneyAssessment,
    JourneyProject,
    JourneyRecommendation,
)


@dataclass
class _JourneyTarget:
    capability_name: str
    target_level: int = 0
    priority_score: float = 0.0
    projects: dict[str, JourneyProject] = field(default_factory=dict)


class AdaptiveJourneyService:
    """Recommend existing assessments and open projects for verified gaps."""

    LIMITATION = (
        "Recommendations use verified capability records and open project "
        "requirements. They are deterministic and do not assess work with an AI model."
    )

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def recommend_for_user(
        self,
        user_id: str,
    ) -> AdaptiveJourneyResponse:
        capabilities_result = await self.session.execute(
            select(UserCapability).where(UserCapability.user_id == user_id)
        )
        user_capabilities = {
            item.capability_id: item
            for item in capabilities_result.scalars().all()
        }
        verified_levels = {
            capability_id: item.proficiency_level
            for capability_id, item in user_capabilities.items()
            if item.verified
        }

        requirements_result = await self.session.execute(
            select(ProjectRequirement, Project, Capability)
            .join(Project, Project.id == ProjectRequirement.project_id)
            .join(Capability, Capability.id == ProjectRequirement.capability_id)
            .where(Project.status == "open")
            .order_by(Project.name, Capability.name)
        )
        targets: dict[str, _JourneyTarget] = {}
        for requirement, project, capability in requirements_result.all():
            verified_level = verified_levels.get(capability.id)
            target_level = requirement.minimum_proficiency_level
            gap = max(target_level - (verified_level or 0), 0)
            if gap == 0:
                continue

            target = targets.setdefault(
                capability.id,
                _JourneyTarget(capability_name=capability.name),
            )
            target.target_level = max(target.target_level, target_level)
            importance = max(float(requirement.importance), 0.0)
            target.priority_score += importance * gap * (
                1.0 if requirement.required else 0.5
            )
            target.projects[project.id] = JourneyProject(
                id=project.id,
                name=project.name,
            )

        if not targets:
            return AdaptiveJourneyResponse(
                limitation=self.LIMITATION,
                recommendations=[],
            )

        capability_ids = list(targets)
        assessments_result = await self.session.execute(
            select(Assessment)
            .where(
                Assessment.capability_id.in_(capability_ids),
                Assessment.is_active.is_(True),
            )
            .order_by(Assessment.title)
        )
        assessments_by_capability: dict[str, list[JourneyAssessment]] = {
            capability_id: []
            for capability_id in capability_ids
        }
        for assessment in assessments_result.scalars().all():
            assessments_by_capability[assessment.capability_id].append(
                JourneyAssessment(
                    id=assessment.id,
                    title=assessment.title,
                    difficulty=assessment.difficulty,
                )
            )

        recommendations: list[JourneyRecommendation] = []
        for capability_id, target in targets.items():
            verified_level = verified_levels.get(capability_id)
            gap = max(target.target_level - (verified_level or 0), 0)
            rationale = [
                (
                    f"Open projects require proficiency level "
                    f"{target.target_level} for {target.capability_name}."
                )
            ]
            if capability_id in user_capabilities and verified_level is None:
                rationale.append(
                    "Your current capability record is not manager-verified, "
                    "so it does not reduce this gap."
                )
            elif verified_level is None:
                rationale.append(
                    "No manager-verified capability level is recorded yet."
                )
            if assessments_by_capability[capability_id]:
                rationale.append(
                    "An active assessment is available as a practice step."
                )

            recommendations.append(
                JourneyRecommendation(
                    capability_id=capability_id,
                    capability_name=target.capability_name,
                    verified_level=verified_level,
                    target_level=target.target_level,
                    gap=gap,
                    priority_score=round(target.priority_score, 2),
                    assessments=assessments_by_capability[capability_id],
                    projects=sorted(
                        target.projects.values(),
                        key=lambda item: item.name.casefold(),
                    ),
                    rationale=rationale,
                )
            )

        recommendations.sort(
            key=lambda item: (
                -item.priority_score,
                item.capability_name.casefold(),
            )
        )
        return AdaptiveJourneyResponse(
            limitation=self.LIMITATION,
            recommendations=recommendations[:10],
        )
