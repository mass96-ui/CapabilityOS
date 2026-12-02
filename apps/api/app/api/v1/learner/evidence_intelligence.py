from __future__ import annotations

from fastapi import APIRouter

from app.core.dependencies import DatabaseDep, LearnerDep
from app.schemas.evidence_intelligence import EvidenceIntelligenceResponse
from app.services.evidence_intelligence import EvidenceIntelligenceService

router = APIRouter(
    prefix="/learner",
    tags=["Evidence Intelligence"],
)


@router.get(
    "/evidence-intelligence",
    response_model=EvidenceIntelligenceResponse,
)
async def get_evidence_intelligence(
    current_user: LearnerDep,
    session: DatabaseDep,
) -> EvidenceIntelligenceResponse:
    service = EvidenceIntelligenceService(session)
    return await service.analyze_user(current_user.id)
