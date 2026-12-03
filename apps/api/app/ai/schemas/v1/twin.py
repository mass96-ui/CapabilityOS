"""
Pydantic response schemas for the Capability Digital Twin (schema version 1).

All fields that originate from official platform records (score,
proficiency_level, confidence, verified) are labelled with their source
so callers understand they are read-only projections, not AI-generated values.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class TwinCapabilitySchema(BaseModel):
    """Per-capability item in the twin. Official scores are projections only."""

    capability_id: str
    capability_name: str
    capability_slug: str
    category: str

    # --- Official platform values (read from UserCapability) ---
    proficiency_level: int = Field(
        description="Official proficiency level (1=emerging, 2=developing, 3=proficient, 4=advanced)"
    )
    proficiency_label: str = Field(
        description="Human label matching the official proficiency scale"
    )
    score: float = Field(description="Official score 0–100 from CapabilityScoringService")
    confidence: float = Field(description="Official confidence 0–1")
    verified: bool
    last_assessed_at: datetime | None

    # --- AI-computed display fields ---
    evidence_freshness: str = Field(
        description=(
            "Display classification of recency: fresh (<90d), aging (90–180d), "
            "stale (>180d), never_assessed. "
            "Does not affect official scoring."
        )
    )
    evidence_freshness_days: int | None
    evidence_freshness_note: str

    trajectory: str = Field(
        description="improving | stable | declining | insufficient_data"
    )
    trajectory_basis: str

    is_gap: bool
    gap_reason: str | None
    gap_priority: str | None = Field(
        description="high | medium | low | null"
    )

    model_config = {"from_attributes": True}


class TwinSummarySchema(BaseModel):
    total_capabilities: int
    gap_count: int
    stale_count: int
    proficiency_distribution: dict[str, int] = Field(
        description="Count per proficiency label: emerging, developing, proficient, advanced"
    )


class CapabilityTwinResponse(BaseModel):
    """
    Full Capability Digital Twin response.

    twin_id:             Unique ID of this snapshot.
    algorithm_version:   Version of the gap/freshness/trajectory computation logic.
    twin_schema_version: Version of this JSON structure.
    computed_at:         When this twin was built.
    disclaimer:          Mandatory advisory notice.
    summary:             High-level counts.
    capabilities:        All capabilities with display enrichment.
    gaps:                Subset of capabilities identified as development gaps,
                         sorted high → medium → low priority.
    """

    twin_id: str
    user_id: str
    algorithm_version: str
    twin_schema_version: str
    computed_at: datetime
    disclaimer: str
    summary: TwinSummarySchema
    capabilities: list[TwinCapabilitySchema]
    gaps: list[TwinCapabilitySchema]

    model_config = {"from_attributes": True}


class TwinNotFoundResponse(BaseModel):
    """Returned when no twin has been built yet for the user."""

    detail: Literal["No twin found. Use POST /api/v1/ai/twin/me/refresh to build one."]


class TwinRefreshResponse(BaseModel):
    """Returned after a successful twin rebuild."""

    message: str
    twin: CapabilityTwinResponse
