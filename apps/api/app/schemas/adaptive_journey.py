from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class JourneyAssessment(BaseModel):
    id: str
    title: str
    difficulty: str


class JourneyProject(BaseModel):
    id: str
    name: str


class JourneyRecommendation(BaseModel):
    capability_id: str
    capability_name: str
    verified_level: int | None
    target_level: int
    gap: int
    priority_score: float = Field(ge=0)
    assessments: list[JourneyAssessment]
    projects: list[JourneyProject]
    rationale: list[str]


class AdaptiveJourneyResponse(BaseModel):
    recommendation_method: Literal["verified_gap_rules"] = "verified_gap_rules"
    limitation: str
    recommendations: list[JourneyRecommendation]
