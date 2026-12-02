from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import CurrentUserDep, DatabaseDep, ManagerDep
from app.schemas.user_capability import (
    UserCapabilityCreate,
    UserCapabilityResponse,
)
from app.services.user_capability import UserCapabilityService

router = APIRouter()


@router.get(
    "/{user_id}/capabilities",
    response_model=list[UserCapabilityResponse],
)
async def get_user_capabilities(
    user_id: str,
    current_user: CurrentUserDep,
    session: DatabaseDep,
):
    is_manager = (
        current_user.is_superuser
        or current_user.role in {"admin", "manager"}
    )
    if user_id != current_user.id and not is_manager:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this capability profile.",
        )

    service = UserCapabilityService(session)

    return await service.get_user_capabilities(
        user_id
    )


@router.post(
    "/{user_id}/capabilities",
    response_model=UserCapabilityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_user_capability(
    user_id: str,
    payload: UserCapabilityCreate,
    current_user: ManagerDep,
    session: DatabaseDep,
):

    service = UserCapabilityService(session)

    try:

        return await service.create(
            user_id=user_id,
            capability_id=payload.capability_id,
            proficiency_level=payload.proficiency_level,
            score=payload.score,
            confidence=payload.confidence,
            verified=payload.verified,
        )

    except ValueError as exc:

        message = str(exc)

        if "already has" in message:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
        )
