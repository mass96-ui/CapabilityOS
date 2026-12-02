from __future__ import annotations

from collections import defaultdict

from app.models.assessment_attempt import AssessmentAttempt
from app.models.assessment_evidence import AssessmentEvidence
from app.models.capability import Capability
from app.models.user_capability import UserCapability
from app.repositories.assessment_evidence import AssessmentEvidenceRepository
from app.schemas.evidence_intelligence import (
    EvidenceIntelligenceItem,
    EvidenceIntelligenceResponse,
)
from app.services.capability_scoring import CapabilityScoringService
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class EvidenceIntelligenceService:
    """Provide explainable metadata analysis without changing capability scores."""

    RELEVANT_EVIDENCE_TYPES = frozenset({
        "assessment",
        "project",
        "task",
        "interview",
        "self_reported",
    })

    LIMITATION = (
        "Analysis uses recorded evidence metadata only. It does not inspect "
        "external artifacts or independently verify authorship."
    )

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.evidence_repository = AssessmentEvidenceRepository(session)
        self.scoring_service = CapabilityScoringService(session)

    async def analyze_user(
        self,
        user_id: str,
    ) -> EvidenceIntelligenceResponse:
        evidence = await self.evidence_repository.get_by_user(user_id)
        if not evidence:
            return EvidenceIntelligenceResponse(
                limitation=self.LIMITATION,
                items=[],
            )

        evidence_by_capability: dict[str, list[AssessmentEvidence]] = defaultdict(list)
        attempt_ids_by_capability: dict[str, set[str]] = defaultdict(set)
        for item in evidence:
            evidence_by_capability[item.capability_id].append(item)
            attempt_ids_by_capability[item.capability_id].add(item.attempt_id)

        capability_ids = list(evidence_by_capability)
        capabilities_result = await self.session.execute(
            select(Capability).where(Capability.id.in_(capability_ids))
        )
        capabilities = {
            capability.id: capability
            for capability in capabilities_result.scalars().all()
        }

        attempts_result = await self.session.execute(
            select(AssessmentAttempt).where(
                AssessmentAttempt.user_id == user_id,
                AssessmentAttempt.id.in_(
                    {
                        attempt_id
                        for attempt_ids in attempt_ids_by_capability.values()
                        for attempt_id in attempt_ids
                    }
                ),
            )
        )
        attempts = {
            attempt.id: attempt
            for attempt in attempts_result.scalars().all()
        }

        user_capabilities_result = await self.session.execute(
            select(UserCapability).where(
                UserCapability.user_id == user_id,
                UserCapability.capability_id.in_(capability_ids),
            )
        )
        user_capabilities = {
            capability.capability_id: capability
            for capability in user_capabilities_result.scalars().all()
        }

        items: list[EvidenceIntelligenceItem] = []
        for capability_id, capability_evidence in evidence_by_capability.items():
            measurement = await self.scoring_service.calculate_capability(
                user_id=user_id,
                capability_id=capability_id,
            )
            attempts_for_capability = [
                attempts[attempt_id]
                for attempt_id in attempt_ids_by_capability[capability_id]
                if attempt_id in attempts
            ]
            total_questions = sum(
                attempt.question_count for attempt in attempts_for_capability
            )
            answered_questions = sum(
                attempt.answered_count for attempt in attempts_for_capability
            )
            completeness_ratio = (
                answered_questions / total_questions
                if total_questions
                else 0.0
            )

            relevant_count = sum(
                item.evidence_type.lower() in self.RELEVANT_EVIDENCE_TYPES
                for item in capability_evidence
            )
            relevance_ratio = relevant_count / len(capability_evidence)
            current_capability = user_capabilities.get(capability_id)
            verified = bool(
                current_capability and current_capability.verified
            )
            evaluator_types = sorted(
                {item.evaluator_type.lower() for item in capability_evidence}
            )
            if verified:
                credibility = "manager_verified"
            elif evaluator_types and set(evaluator_types) == {"rule_based"}:
                credibility = "automated_unverified"
            else:
                credibility = "unverified"

            insights = [
                "Evidence is linked to this capability through its recorded source."
            ]
            if completeness_ratio < 1:
                insights.append(
                    "One or more assessment attempts are incomplete."
                )
            if not verified:
                insights.append(
                    "A manager has not verified this capability; it is excluded from industry matching."
                )

            capability = capabilities.get(capability_id)
            items.append(
                EvidenceIntelligenceItem(
                    capability_id=capability_id,
                    capability_name=(
                        capability.name if capability else capability_id
                    ),
                    evidence_count=len(capability_evidence),
                    relevance_ratio=round(relevance_ratio, 3),
                    quality_score=round(measurement.evidence_quality, 3),
                    completeness_ratio=round(completeness_ratio, 3),
                    credibility=credibility,
                    verified=verified,
                    evidence_types=sorted(
                        {item.evidence_type.lower() for item in capability_evidence}
                    ),
                    evaluator_types=evaluator_types,
                    insights=insights,
                )
            )

        items.sort(key=lambda item: item.capability_name.casefold())
        return EvidenceIntelligenceResponse(
            limitation=self.LIMITATION,
            items=items,
        )
