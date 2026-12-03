"""
Capability Digital Twin API routes.

Endpoints:
  GET  /api/v1/ai/twin/me             — learner retrieves their current twin
  POST /api/v1/ai/twin/me/refresh     — learner triggers a twin rebuild
  GET  /api/v1/ai/twin/users/{user_id} — manager/admin reads another learner's twin

Authorization:
  - Learner endpoints use LearnerDep (requires authenticated learner/manager/admin).
  - Manager view requires ManagerDep (admin or manager role only).
  - A learner cannot access another user's twin.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.ai.domain.twin import CapabilityTwin
from app.ai.schemas.v1.twin import (
    CapabilityTwinResponse,
    TwinCapabilitySchema,
    TwinRefreshResponse,
    TwinSummarySchema,
)
from app.ai.services.twin_service import TwinService
from app.core.dependencies import DatabaseDep, LearnerDep, ManagerDep
from app.core.exceptions import NotFoundError

router = APIRouter()


# ==========================================================
# Schema conversion helper
# ==========================================================

def _twin_to_response(twin: CapabilityTwin) -> CapabilityTwinResponse:
    caps = [
        TwinCapabilitySchema(
            capability_id=c.capability_id,
            capability_name=c.capability_name,
            capability_slug=c.capability_slug,
            category=c.category,
            proficiency_level=c.proficiency_level,
            proficiency_label=c.proficiency_label,
            score=c.score,
            confidence=c.confidence,
            verified=c.verified,
            last_assessed_at=c.last_assessed_at,
            evidence_freshness=c.evidence_freshness.value,
            evidence_freshness_days=c.evidence_freshness_days,
            evidence_freshness_note=c.evidence_freshness_note,
            trajectory=c.trajectory.value,
            trajectory_basis=c.trajectory_basis,
            is_gap=c.is_gap,
            gap_reason=c.gap_reason,
            gap_priority=c.gap_priority.value if c.gap_priority else None,
        )
        for c in twin.capabilities
    ]
    gaps = [
        TwinCapabilitySchema(
            capability_id=g.capability_id,
            capability_name=g.capability_name,
            capability_slug=g.capability_slug,
            category=g.category,
            proficiency_level=g.proficiency_level,
            proficiency_label=g.proficiency_label,
            score=g.score,
            confidence=g.confidence,
            verified=g.verified,
            last_assessed_at=g.last_assessed_at,
            evidence_freshness=g.evidence_freshness.value,
            evidence_freshness_days=g.evidence_freshness_days,
            evidence_freshness_note=g.evidence_freshness_note,
            trajectory=g.trajectory.value,
            trajectory_basis=g.trajectory_basis,
            is_gap=g.is_gap,
            gap_reason=g.gap_reason,
            gap_priority=g.gap_priority.value if g.gap_priority else None,
        )
        for g in twin.gaps
    ]
    return CapabilityTwinResponse(
        twin_id=twin.twin_id,
        user_id=twin.user_id,
        algorithm_version=twin.algorithm_version,
        twin_schema_version=twin.twin_schema_version,
        computed_at=twin.computed_at,
        disclaimer=twin.disclaimer,
        summary=TwinSummarySchema(
            total_capabilities=twin.summary.total_capabilities,
            gap_count=twin.summary.gap_count,
            stale_count=twin.summary.stale_count,
            proficiency_distribution=twin.summary.proficiency_distribution,
        ),
        capabilities=caps,
        gaps=gaps,
    )


# ==========================================================
# Learner: read own twin
# ==========================================================

@router.get(
    "/me",
    response_model=CapabilityTwinResponse,
    summary="Get my Capability Digital Twin",
    description=(
        "Returns the learner's current Capability Digital Twin. "
        "The twin is advisory only — it does not modify official capability scores. "
        "If no twin exists yet, use POST /me/refresh to build one."
    ),
    responses={
        404: {"description": "No twin built yet for this learner"},
    },
    tags=["AI"],
)
async def get_my_twin(
    current_user: LearnerDep,
    db: DatabaseDep,
) -> CapabilityTwinResponse:
    service = TwinService(db)
    try:
        twin = await service.get_current(current_user.id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    if twin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No twin found for this learner. "
                "Use POST /api/v1/ai/twin/me/refresh to build one."
            ),
        )

    return _twin_to_response(twin)


# ==========================================================
# Learner: build / rebuild own twin
# ==========================================================

@router.post(
    "/me/refresh",
    response_model=TwinRefreshResponse,
    status_code=status.HTTP_200_OK,
    summary="Build or refresh my Capability Digital Twin",
    description=(
        "Computes a fresh twin from the learner's current capability data "
        "and persists it. Previous snapshots are retained for history. "
        "Returns the newly computed twin."
    ),
    tags=["AI"],
)
async def refresh_my_twin(
    current_user: LearnerDep,
    db: DatabaseDep,
) -> TwinRefreshResponse:
    service = TwinService(db)
    try:
        twin = await service.build_and_save(current_user.id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    return TwinRefreshResponse(
        message="Capability Digital Twin built successfully.",
        twin=_twin_to_response(twin),
    )


# ==========================================================
# Manager / Admin: read another learner's twin
# ==========================================================

@router.get(
    "/users/{user_id}",
    response_model=CapabilityTwinResponse,
    summary="Get a learner's Capability Digital Twin (manager/admin)",
    description=(
        "Returns the current Capability Digital Twin for the specified learner. "
        "Requires manager or admin role. "
        "The twin is advisory only."
    ),
    responses={
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found or no twin built yet"},
    },
    tags=["AI"],
)
async def get_user_twin(
    user_id: str,
    current_user: ManagerDep,
    db: DatabaseDep,
) -> CapabilityTwinResponse:
    service = TwinService(db)
    try:
        twin = await service.get_current(user_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    if twin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"No twin found for user {user_id}. "
                "The learner must build their twin first."
            ),
        )

    return _twin_to_response(twin)
