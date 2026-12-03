"""AI module health endpoint."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.ai.core.config import ALGORITHM_VERSION, TWIN_SCHEMA_VERSION

router = APIRouter()


class AIHealthResponse(BaseModel):
    status: str
    module: str
    algorithm_version: str
    twin_schema_version: str
    features_active: list[str]


@router.get(
    "/health",
    response_model=AIHealthResponse,
    summary="AI module health check",
    tags=["AI"],
)
async def ai_health() -> AIHealthResponse:
    """
    Returns AI module status and active feature list.
    No authentication required (matches existing /v1/health behaviour).
    """
    return AIHealthResponse(
        status="ok",
        module="capability-intelligence",
        algorithm_version=ALGORITHM_VERSION,
        twin_schema_version=TWIN_SCHEMA_VERSION,
        features_active=["capability_digital_twin"],
    )
