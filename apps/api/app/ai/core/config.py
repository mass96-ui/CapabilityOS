"""
AI module configuration constants.

Separated from the main CapabilityOS config to keep AI concerns isolated.
All thresholds are documented with their intent.
"""
from __future__ import annotations

# ==========================================================
# Versioning
#
# algorithm_version: identifies the gap/freshness/trajectory
#   computation logic. Increment when the analysis rules change
#   so stored twins can be identified as computed by which version.
#
# twin_schema_version: identifies the JSON structure stored in
#   twin_data_json. Increment when the schema shape changes.
# ==========================================================

ALGORITHM_VERSION: str = "1.0"
TWIN_SCHEMA_VERSION: str = "1"


# ==========================================================
# Evidence Freshness Thresholds (days)
#
# These thresholds classify how recently a capability was
# last assessed, for DISPLAY purposes in the twin only.
#
# They are intentionally different from CapabilityScoringService's
# 180-day exponential decay half-life, which is a scoring weight.
# Freshness in the twin is a human-readable recency indicator,
# not a change to scoring policy.
#
# Thresholds chosen to reflect realistic re-assessment cadence:
#   fresh  : assessed within the last 3 months
#   aging  : 3–6 months ago — worth noting but not critical
#   stale  : over 6 months ago — worth flagging for re-assessment
# ==========================================================

FRESHNESS_FRESH_DAYS: int = 90    # < 90 days → fresh
FRESHNESS_AGING_DAYS: int = 180   # 90–180 days → aging
# > 180 days → stale


# ==========================================================
# Trajectory Analysis
#
# Minimum number of CapabilityScoreHistory entries required
# to classify trajectory. Fewer entries → "insufficient_data".
# A meaningful delta threshold avoids classifying noise as
# a trend.
# ==========================================================

TRAJECTORY_MIN_ENTRIES: int = 2
TRAJECTORY_IMPROVING_DELTA: float = 5.0   # score improved by > 5 points
TRAJECTORY_DECLINING_DELTA: float = 5.0   # score declined by > 5 points


# ==========================================================
# Twin Cache
#
# Seconds after which the twin is considered stale and the
# learner should be prompted to refresh.
# ==========================================================

TWIN_SUGGESTED_REBUILD_SECONDS: int = 3600  # 1 hour
