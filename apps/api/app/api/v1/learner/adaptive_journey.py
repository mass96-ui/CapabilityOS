from __future__ import annotations

from fastapi import APIRouter

from app.core.dependencies import DatabaseDep, LearnerDep
from app.schemas.adaptive_journey import AdaptiveJourneyResponse
from app.services.adaptive_journey import AdaptiveJourneyService

router = APIRouter(
    prefix="/learner",
    tags=["Adaptive Journey"],
)


@router.get(
    "/journey",
    response_model=AdaptiveJourneyResponse,
)
async def get_adaptive_journey(
    current_user: LearnerDep,
    session: DatabaseDep,
) -> AdaptiveJourneyResponse:
    service = AdaptiveJourneyService(session)
    return await service.recommend_for_user(current_user.id)
