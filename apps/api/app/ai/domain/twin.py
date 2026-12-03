"""
Pure Python dataclasses for the Capability Digital Twin domain.

No FastAPI, no SQLAlchemy imports here.
These types are the contract between the TwinService and the API layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

# ==========================================================
# Enumerations using existing CapabilityOS vocabulary
# ==========================================================


class EvidenceFreshness(str, Enum):
    """
    Display classification of how recently a capability was assessed.

    This is for human-readable informational display in the twin only.
    It does NOT affect official capability scores. CapabilityScoringService
    uses its own exponential recency decay for scoring weight.
    """
    FRESH = "fresh"               # assessed within 90 days
    AGING = "aging"               # assessed 90–180 days ago
    STALE = "stale"               # assessed > 180 days ago
    NEVER_ASSESSED = "never_assessed"


class Trajectory(str, Enum):
    """Direction of capability score change over recent evaluations."""
    IMPROVING = "improving"
    STABLE = "stable"
    DECLINING = "declining"
    INSUFFICIENT_DATA = "insufficient_data"


class GapPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ==========================================================
# Per-capability item in the twin
# ==========================================================


@dataclass(frozen=True)
class TwinCapabilityItem:
    """
    AI-computed view of a single capability from the user's profile.

    Fields map directly to existing CapabilityOS domain values —
    no new scoring formula is applied.
    """
    capability_id: str
    capability_name: str
    capability_slug: str
    category: str

    # From UserCapability — official score, not recomputed
    proficiency_level: int         # 1–4 (emerging/developing/proficient/advanced)
    proficiency_label: str         # "emerging" | "developing" | "proficient" | "advanced"
    score: float                   # 0–100 from official scoring
    confidence: float              # 0–1
    verified: bool
    last_assessed_at: datetime | None

    # Computed by TwinService (display only)
    evidence_freshness: EvidenceFreshness
    evidence_freshness_days: int | None   # None if never assessed
    evidence_freshness_note: str

    trajectory: Trajectory
    trajectory_basis: str          # e.g. "last 3 evaluations" or "insufficient data (1 entry)"

    is_gap: bool
    gap_reason: str | None
    gap_priority: GapPriority | None


# ==========================================================
# Summary statistics
# ==========================================================


@dataclass(frozen=True)
class TwinSummary:
    total_capabilities: int
    gap_count: int
    stale_count: int
    proficiency_distribution: dict[str, int]  # e.g. {"emerging":1, "developing":2, ...}


# ==========================================================
# Root twin dataclass
# ==========================================================


@dataclass(frozen=True)
class CapabilityTwin:
    """
    Complete capability twin for a user.

    Advisory only. All official scores come from UserCapability.
    This twin adds gap analysis, freshness classification and trajectory.
    """
    twin_id: str
    user_id: str
    algorithm_version: str
    twin_schema_version: str
    computed_at: datetime

    disclaimer: str
    summary: TwinSummary

    capabilities: list[TwinCapabilityItem] = field(default_factory=list)
    gaps: list[TwinCapabilityItem] = field(default_factory=list)
