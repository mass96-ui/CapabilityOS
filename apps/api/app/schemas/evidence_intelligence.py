from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class EvidenceIntelligenceItem(BaseModel):
    capability_id: str
    capability_name: str
    evidence_count: int
    relevance_ratio: float = Field(ge=0, le=1)
    quality_score: float = Field(ge=0, le=1)
    completeness_ratio: float = Field(ge=0, le=1)
    credibility: Literal[
        "manager_verified",
        "automated_unverified",
        "unverified",
    ]
    verified: bool
    evidence_types: list[str]
    evaluator_types: list[str]
    insights: list[str]


class EvidenceIntelligenceResponse(BaseModel):
    analysis_method: Literal["deterministic_rules"] = "deterministic_rules"
    limitation: str
    items: list[EvidenceIntelligenceItem]
