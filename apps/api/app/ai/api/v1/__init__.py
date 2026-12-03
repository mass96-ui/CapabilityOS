"""AI API v1 router — aggregates all AI feature routers."""
from fastapi import APIRouter

from app.ai.api.v1.health import router as ai_health_router
from app.ai.api.v1.twin import router as twin_router

ai_router = APIRouter()

ai_router.include_router(ai_health_router, prefix="/ai")
ai_router.include_router(twin_router, prefix="/ai/twin")
