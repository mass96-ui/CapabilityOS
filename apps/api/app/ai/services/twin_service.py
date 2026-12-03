"""
Capability Digital Twin Service.

Builds an AI-computed capability twin from authoritative platform data.

Data sources (all read-only):
  - EngineeringPassportService — user capabilities, scores, history
  - CapabilityScoreHistoryRepository — trajectory data grouped by capability

No capability scores are modified.
No AssessmentEvidence records are created.
The official scoring pipeline (CapabilityScoringService,
CapabilityEvaluationService, ProficiencyPolicy) remains authoritative.

Evidence freshness in the twin is a display classification based on
last_assessed_at dates. It is intentionally different from the
180-day exponential decay used by CapabilityScoringService for
scoring weights.

Gap analysis uses the existing proficiency labels (emerging, developing,
proficient, advanced) with a human-readable reason for each gap.
Proficiency level 3 (proficient) is used as the development target
because it matches the platform's stated proficiency standard.
Stale evidence at proficient/advanced level is flagged as a review
recommendation, not reclassified as a gap.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.core.config import (
    ALGORITHM_VERSION,
    FRESHNESS_AGING_DAYS,
    FRESHNESS_FRESH_DAYS,
    TRAJECTORY_DECLINING_DELTA,
    TRAJECTORY_IMPROVING_DELTA,
    TRAJECTORY_MIN_ENTRIES,
    TWIN_SCHEMA_VERSION,
)
from app.ai.domain.twin import (
    CapabilityTwin,
    EvidenceFreshness,
    GapPriority,
    Trajectory,
    TwinCapabilityItem,
    TwinSummary,
)
from app.ai.models.digital_twin import AIDigitalTwin
from app.ai.repositories.digital_twin import AIDigitalTwinRepository
from app.core.exceptions import NotFoundError
from app.models.capability_score_history import CapabilityScoreHistory
from app.repositories.capability_score_history import (
    CapabilityScoreHistoryRepository,
)
from app.repositories.user import UserRepository
from app.services.passport import EngineeringPassportService

_PROFICIENCY_LABELS = {
    1: "emerging",
    2: "developing",
    3: "proficient",
    4: "advanced",
}

_TWIN_DISCLAIMER = (
    "This twin is computed from your verified capability data and is "
    "advisory only. Official capability scores and proficiency levels are "
    "determined by the CapabilityOS Evaluation Engine and are not modified "
    "by this analysis."
)


class TwinService:
    """
    Builds and retrieves Capability Digital Twins.

    Usage:
        service = TwinService(session)
        twin = await service.build_and_save(user_id="...")
        twin = await service.get_current(user_id="...")
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._passport_service = EngineeringPassportService(session)
        self._history_repo = CapabilityScoreHistoryRepository(session)
        self._user_repo = UserRepository(session)
        self._twin_repo = AIDigitalTwinRepository(session)

    # =========================================================
    # Public API
    # =========================================================

    async def build_and_save(self, user_id: str) -> CapabilityTwin:
        """
        Compute a fresh twin and persist it.

        Raises NotFoundError if the user does not exist.
        """
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"User {user_id!r} not found.")

        twin = await self._compute_twin(user_id)
        await self._persist(twin)
        return twin

    async def get_current(self, user_id: str) -> CapabilityTwin | None:
        """
        Return the latest persisted twin, or None if none exists.

        Does not recompute; use build_and_save to refresh.
        """
        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"User {user_id!r} not found.")

        record = await self._twin_repo.get_current(user_id)
        if record is None:
            return None

        return _deserialize_twin(record)

    # =========================================================
    # Private computation
    # =========================================================

    async def _compute_twin(self, user_id: str) -> CapabilityTwin:
        # 1. Load passport (capabilities + their current UserCapability data)
        passport = await self._passport_service.build_passport(user_id)

        # 2. Load all score history for the user, grouped by capability
        all_history: list[CapabilityScoreHistory] = (
            await self._history_repo.get_by_user(user_id)
        )
        history_by_cap: dict[str, list[CapabilityScoreHistory]] = {}
        for entry in all_history:
            history_by_cap.setdefault(entry.capability_id, []).append(entry)

        # 3. Compute per-capability items
        now = datetime.now(UTC)
        capability_items: list[TwinCapabilityItem] = []

        for cap in passport.capabilities:
            cap_history = sorted(
                history_by_cap.get(cap.id, []),
                key=lambda h: h.created_at,
            )

            freshness, freshness_days, freshness_note = _classify_freshness(
                cap.last_assessed_at, now
            )
            trajectory, trajectory_basis = _classify_trajectory(cap_history)
            is_gap, gap_reason, gap_priority = _analyze_gap(
                proficiency_level=cap.proficiency_level,
                confidence=cap.confidence,
                freshness=freshness,
                score=cap.score,
            )

            item = TwinCapabilityItem(
                capability_id=cap.id,
                capability_name=cap.name,
                capability_slug=cap.slug,
                category=cap.category,
                proficiency_level=cap.proficiency_level,
                proficiency_label=_PROFICIENCY_LABELS.get(
                    cap.proficiency_level, "emerging"
                ),
                score=cap.score,
                confidence=cap.confidence,
                verified=cap.verified,
                last_assessed_at=cap.last_assessed_at,
                evidence_freshness=freshness,
                evidence_freshness_days=freshness_days,
                evidence_freshness_note=freshness_note,
                trajectory=trajectory,
                trajectory_basis=trajectory_basis,
                is_gap=is_gap,
                gap_reason=gap_reason,
                gap_priority=gap_priority,
            )
            capability_items.append(item)

        gaps = [c for c in capability_items if c.is_gap]
        stale = [
            c for c in capability_items
            if c.evidence_freshness in (
                EvidenceFreshness.STALE,
                EvidenceFreshness.NEVER_ASSESSED,
            )
        ]

        distribution: dict[str, int] = {
            "emerging": 0,
            "developing": 0,
            "proficient": 0,
            "advanced": 0,
        }
        for item in capability_items:
            label = item.proficiency_label
            if label in distribution:
                distribution[label] += 1

        summary = TwinSummary(
            total_capabilities=len(capability_items),
            gap_count=len(gaps),
            stale_count=len(stale),
            proficiency_distribution=distribution,
        )

        # Sort gaps by priority: high → medium → low
        priority_order = {
            GapPriority.HIGH: 0,
            GapPriority.MEDIUM: 1,
            GapPriority.LOW: 2,
            None: 3,
        }
        sorted_gaps = sorted(
            gaps,
            key=lambda g: priority_order.get(g.gap_priority, 3),
        )

        return CapabilityTwin(
            twin_id=str(uuid4()),
            user_id=user_id,
            algorithm_version=ALGORITHM_VERSION,
            twin_schema_version=TWIN_SCHEMA_VERSION,
            computed_at=now,
            disclaimer=_TWIN_DISCLAIMER,
            summary=summary,
            capabilities=capability_items,
            gaps=sorted_gaps,
        )

    async def _persist(self, twin: CapabilityTwin) -> None:
        await self._twin_repo.save(
            user_id=twin.user_id,
            algorithm_version=twin.algorithm_version,
            twin_schema_version=twin.twin_schema_version,
            total_capabilities=twin.summary.total_capabilities,
            gap_count=twin.summary.gap_count,
            stale_count=twin.summary.stale_count,
            twin_data_json=_serialize_twin(twin),
        )


# =========================================================
# Freshness classification
# =========================================================

def _classify_freshness(
    last_assessed_at: datetime | None,
    now: datetime,
) -> tuple[EvidenceFreshness, int | None, str]:
    """
    Classify evidence freshness from last_assessed_at.

    Returns (freshness_enum, age_days_or_None, human_note).

    This is a display-only classification. It does not affect
    official capability scores.
    """
    if last_assessed_at is None:
        return (
            EvidenceFreshness.NEVER_ASSESSED,
            None,
            "No assessment history. Complete an assessment to establish evidence.",
        )

    if last_assessed_at.tzinfo is None:
        last_assessed_at = last_assessed_at.replace(tzinfo=UTC)

    age_days = int((now - last_assessed_at).total_seconds() / 86400)

    if age_days < FRESHNESS_FRESH_DAYS:
        return (
            EvidenceFreshness.FRESH,
            age_days,
            f"Assessed {age_days} day{'s' if age_days != 1 else ''} ago. Evidence is current.",
        )

    if age_days < FRESHNESS_AGING_DAYS:
        return (
            EvidenceFreshness.AGING,
            age_days,
            (
                f"Last assessed {age_days} days ago. Evidence is aging. "
                "Consider re-assessment to keep your profile current."
            ),
        )

    return (
        EvidenceFreshness.STALE,
        age_days,
        (
            f"Last assessed {age_days} days ago. Evidence is overdue for refresh. "
            "Re-assessment is recommended."
        ),
    )


# =========================================================
# Trajectory classification
# =========================================================

def _classify_trajectory(
    history: list[CapabilityScoreHistory],
) -> tuple[Trajectory, str]:
    """
    Classify score trajectory from ordered score history.

    Returns (trajectory_enum, human_basis_note).
    Requires at least TRAJECTORY_MIN_ENTRIES to classify; otherwise
    returns INSUFFICIENT_DATA.
    """
    if len(history) < TRAJECTORY_MIN_ENTRIES:
        count = len(history)
        return (
            Trajectory.INSUFFICIENT_DATA,
            (
                f"Insufficient data ({count} evaluation{'s' if count != 1 else ''}, "
                f"minimum {TRAJECTORY_MIN_ENTRIES} required)."
            ),
        )

    # Use last 3 entries sorted oldest→newest
    recent = history[-3:]
    earliest_score = recent[0].score
    latest_score = recent[-1].score
    delta = latest_score - earliest_score
    n = len(recent)

    if delta >= TRAJECTORY_IMPROVING_DELTA:
        return (
            Trajectory.IMPROVING,
            f"Score improved by {delta:.1f} points across last {n} evaluation{'s' if n != 1 else ''}.",
        )

    if delta <= -TRAJECTORY_DECLINING_DELTA:
        return (
            Trajectory.DECLINING,
            f"Score declined by {abs(delta):.1f} points across last {n} evaluation{'s' if n != 1 else ''}.",
        )

    return (
        Trajectory.STABLE,
        f"Score within ±5 points across last {n} evaluation{'s' if n != 1 else ''}.",
    )


# =========================================================
# Gap analysis
# =========================================================

def _analyze_gap(
    proficiency_level: int,
    confidence: float,
    freshness: EvidenceFreshness,
    score: float,
) -> tuple[bool, str | None, GapPriority | None]:
    """
    Identify whether a capability is a development gap.

    Uses existing proficiency labels (emerging=1, developing=2,
    proficient=3, advanced=4). Proficient (level 3) is the stated
    platform standard for demonstrated capability.

    Returns (is_gap, reason_or_None, priority_or_None).

    Proficient (3) and Advanced (4) capabilities with fresh evidence
    are not gaps. Stale evidence at proficient/advanced is flagged
    as a review recommendation (low priority), not reclassified.
    """
    if freshness == EvidenceFreshness.NEVER_ASSESSED:
        return (
            True,
            "No assessment evidence recorded for this capability.",
            GapPriority.HIGH,
        )

    if proficiency_level == 1:  # emerging
        if confidence < 0.4:
            return (
                True,
                (
                    f"Capability is at emerging level with low confidence "
                    f"({confidence:.0%}). Limited evidence has been collected. "
                    "More assessments are needed to establish a reliable profile."
                ),
                GapPriority.HIGH,
            )
        return (
            True,
            (
                "Capability is demonstrated at emerging level. "
                "Evidence of developing- or proficient-level performance "
                "is needed to reach the platform standard."
            ),
            GapPriority.MEDIUM,
        )

    if proficiency_level == 2:  # developing
        return (
            True,
            (
                "Capability is developing. Additional evidence of "
                "proficient-level performance would strengthen this profile."
            ),
            GapPriority.LOW,
        )

    # proficiency_level >= 3 (proficient / advanced)
    if freshness == EvidenceFreshness.STALE:
        label = _PROFICIENCY_LABELS.get(proficiency_level, "proficient")
        return (
            True,
            (
                f"Capability is at {label} level, but assessment evidence is overdue "
                "for refresh (last assessed > 180 days ago). Re-assessment is recommended "
                "to confirm current level."
            ),
            GapPriority.LOW,
        )

    # Proficient/advanced with fresh/aging evidence — not a gap
    return False, None, None


# =========================================================
# Serialization helpers
# =========================================================

def _serialize_twin(twin: CapabilityTwin) -> str:
    """Serialize a CapabilityTwin to JSON for storage."""

    def _convert(obj: Any) -> Any:
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "value"):  # Enum
            return obj.value
        if hasattr(obj, "__dataclass_fields__"):
            return {k: _convert(v) for k, v in asdict(obj).items()}
        if isinstance(obj, list):
            return [_convert(i) for i in obj]
        if isinstance(obj, dict):
            return {k: _convert(v) for k, v in obj.items()}
        return obj

    return json.dumps(_convert(asdict(twin)), default=str)


def _deserialize_twin(record: AIDigitalTwin) -> CapabilityTwin:
    """Reconstruct a CapabilityTwin from a persisted record."""
    data = json.loads(record.twin_data_json)

    def _parse_cap(d: dict) -> TwinCapabilityItem:
        return TwinCapabilityItem(
            capability_id=d["capability_id"],
            capability_name=d["capability_name"],
            capability_slug=d["capability_slug"],
            category=d["category"],
            proficiency_level=d["proficiency_level"],
            proficiency_label=d["proficiency_label"],
            score=d["score"],
            confidence=d["confidence"],
            verified=d["verified"],
            last_assessed_at=(
                datetime.fromisoformat(d["last_assessed_at"])
                if d.get("last_assessed_at")
                else None
            ),
            evidence_freshness=EvidenceFreshness(d["evidence_freshness"]),
            evidence_freshness_days=d.get("evidence_freshness_days"),
            evidence_freshness_note=d["evidence_freshness_note"],
            trajectory=Trajectory(d["trajectory"]),
            trajectory_basis=d["trajectory_basis"],
            is_gap=d["is_gap"],
            gap_reason=d.get("gap_reason"),
            gap_priority=(
                GapPriority(d["gap_priority"]) if d.get("gap_priority") else None
            ),
        )

    capabilities = [_parse_cap(c) for c in data.get("capabilities", [])]
    gaps = [_parse_cap(g) for g in data.get("gaps", [])]

    dist = data["summary"]["proficiency_distribution"]
    summary = TwinSummary(
        total_capabilities=data["summary"]["total_capabilities"],
        gap_count=data["summary"]["gap_count"],
        stale_count=data["summary"]["stale_count"],
        proficiency_distribution=dist,
    )

    return CapabilityTwin(
        twin_id=data["twin_id"],
        user_id=data["user_id"],
        algorithm_version=data["algorithm_version"],
        twin_schema_version=data["twin_schema_version"],
        computed_at=datetime.fromisoformat(data["computed_at"]),
        disclaimer=data["disclaimer"],
        summary=summary,
        capabilities=capabilities,
        gaps=gaps,
    )
