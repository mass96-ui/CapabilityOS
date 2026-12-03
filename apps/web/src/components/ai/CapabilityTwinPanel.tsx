"use client";

import { type ReactNode, useCallback, useEffect, useState } from "react";
import { type CapabilityTwin, type TwinCapability, buildMyTwin, fetchMyTwin } from "../../lib/api";

// ==========================================================
// Helpers
// ==========================================================

function freshnessColor(freshness: string): string {
  switch (freshness) {
    case "fresh":
      return "text-emerald-300 bg-emerald-950/60 border-emerald-800";
    case "aging":
      return "text-amber-300 bg-amber-950/60 border-amber-800";
    case "stale":
    case "never_assessed":
      return "text-red-300 bg-red-950/60 border-red-800";
    default:
      return "text-slate-300 bg-slate-800 border-slate-700";
  }
}

function freshnessLabel(freshness: string): string {
  switch (freshness) {
    case "fresh":
      return "Fresh";
    case "aging":
      return "Aging";
    case "stale":
      return "Stale";
    case "never_assessed":
      return "Not assessed";
    default:
      return freshness;
  }
}

function trajectoryIcon(trajectory: string): string {
  switch (trajectory) {
    case "improving":
      return "↑";
    case "declining":
      return "↓";
    case "stable":
      return "→";
    default:
      return "—";
  }
}

function trajectoryColor(trajectory: string): string {
  switch (trajectory) {
    case "improving":
      return "text-emerald-400";
    case "declining":
      return "text-red-400";
    default:
      return "text-slate-400";
  }
}

function priorityColor(priority: string | null): string {
  switch (priority) {
    case "high":
      return "text-red-300 bg-red-950/60 border-red-800";
    case "medium":
      return "text-amber-300 bg-amber-950/60 border-amber-800";
    case "low":
      return "text-blue-300 bg-blue-950/60 border-blue-800";
    default:
      return "text-slate-300 bg-slate-800 border-slate-700";
  }
}

function proficiencyBar(level: number): ReactNode {
  const steps = [1, 2, 3, 4];
  return (
    <div className="flex gap-0.5" title={`Level ${level}/4`}>
      {steps.map((step) => (
        <div
          key={step}
          className={`h-1.5 w-4 rounded-full ${step <= level ? "bg-indigo-400" : "bg-slate-700"}`}
        />
      ))}
    </div>
  );
}

// ==========================================================
// Sub-components
// ==========================================================

function PanelCard({
  title,
  description,
  actions,
  children,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold text-slate-200">{title}</h3>
          {description && <p className="text-xs text-slate-400 mt-0.5">{description}</p>}
        </div>
        {actions && <div className="shrink-0">{actions}</div>}
      </div>
      {children}
    </div>
  );
}

function DisclaimerBanner({ text }: { text: string }) {
  return (
    <div className="flex items-start gap-2 p-3 bg-indigo-950/50 border border-indigo-800/70 rounded-xl text-xs text-indigo-200">
      <span className="shrink-0 mt-0.5 text-indigo-400">ℹ</span>
      <span>{text}</span>
    </div>
  );
}

function SummaryBar({ twin }: { twin: CapabilityTwin }) {
  const dist = twin.summary.proficiency_distribution;
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      {(["emerging", "developing", "proficient", "advanced"] as const).map((label) => (
        <div
          key={label}
          className="bg-slate-950/60 border border-slate-800 rounded-xl p-3 text-center"
        >
          <p className="text-xl font-bold text-white">{dist[label] ?? 0}</p>
          <p className="text-xs text-slate-400 capitalize mt-0.5">{label}</p>
        </div>
      ))}
    </div>
  );
}

function GapCard({ cap }: { cap: TwinCapability }) {
  return (
    <div className="border border-slate-800 rounded-xl p-4 space-y-2 bg-slate-950/50">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-sm font-semibold text-slate-100">{cap.capability_name}</p>
          <p className="text-xs text-slate-400 capitalize">{cap.category}</p>
        </div>
        <span
          className={`shrink-0 text-xs font-medium px-2 py-0.5 rounded-full border capitalize ${priorityColor(cap.gap_priority)}`}
        >
          {cap.gap_priority ?? "—"}
        </span>
      </div>

      <div className="flex items-center gap-3">
        {proficiencyBar(cap.proficiency_level)}
        <span className="text-xs text-slate-400 capitalize">{cap.proficiency_label}</span>
      </div>

      {cap.gap_reason && (
        <p className="text-xs text-slate-300 leading-relaxed border-t border-slate-800 pt-2">
          {cap.gap_reason}
        </p>
      )}

      <div className="flex items-center gap-2 flex-wrap pt-1">
        <span
          className={`text-xs px-2 py-0.5 rounded-full border ${freshnessColor(cap.evidence_freshness)}`}
        >
          {freshnessLabel(cap.evidence_freshness)}
        </span>
        <span className={`text-xs font-medium ${trajectoryColor(cap.trajectory)}`}>
          {trajectoryIcon(cap.trajectory)} {cap.trajectory.replace("_", " ")}
        </span>
      </div>
    </div>
  );
}

function CapabilityRow({ cap }: { cap: TwinCapability }) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-slate-800 last:border-0">
      <div className="flex items-center gap-3 min-w-0">
        <div className="min-w-0">
          <p className="text-sm font-medium text-slate-200 truncate">{cap.capability_name}</p>
          <p className="text-xs text-slate-400 capitalize">{cap.category}</p>
        </div>
      </div>

      <div className="flex items-center gap-4 shrink-0">
        {proficiencyBar(cap.proficiency_level)}

        <span
          className={`text-xs px-2 py-0.5 rounded-full border ${freshnessColor(cap.evidence_freshness)}`}
        >
          {freshnessLabel(cap.evidence_freshness)}
        </span>

        <span
          className={`text-xs font-semibold w-6 text-center ${trajectoryColor(cap.trajectory)}`}
          title={cap.trajectory_basis}
        >
          {trajectoryIcon(cap.trajectory)}
        </span>
      </div>
    </div>
  );
}

// ==========================================================
// Main panel
// ==========================================================

export function CapabilityTwinPanel() {
  const [twin, setTwin] = useState<CapabilityTwin | null>(null);
  const [loading, setLoading] = useState(true);
  const [building, setBuilding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [noneYet, setNoneYet] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNoneYet(false);
    try {
      const data = await fetchMyTwin();
      setTwin(data);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      if (msg.includes("No twin found")) {
        setNoneYet(true);
      } else {
        setError(msg);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleBuild = async () => {
    setBuilding(true);
    setError(null);
    try {
      const res = await buildMyTwin();
      setTwin(res.twin);
      setNoneYet(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to build twin.");
    } finally {
      setBuilding(false);
    }
  };

  const computedAt = twin ? new Date(twin.computed_at).toLocaleString() : null;

  const refreshButton = (
    <button
      type="button"
      onClick={handleBuild}
      disabled={building}
      className="text-xs font-medium px-3 py-1.5 bg-indigo-600 text-white rounded-lg hover:bg-indigo-500 disabled:opacity-50 transition-colors"
    >
      {building ? "Building…" : twin ? "Refresh Twin" : "Build Twin"}
    </button>
  );

  if (loading) {
    return (
      <PanelCard title="Capability Digital Twin" description="AI-computed profile analysis">
        <div className="flex items-center gap-2 text-slate-400 text-sm">
          <span className="w-4 h-4 border-2 border-slate-500 border-t-transparent rounded-full animate-spin" />
          Loading…
        </div>
      </PanelCard>
    );
  }

  if (noneYet) {
    return (
      <PanelCard
        title="Capability Digital Twin"
        description="AI-computed profile analysis"
        actions={refreshButton}
      >
        <div className="space-y-3">
          <p className="text-sm text-slate-300">
            Your Capability Digital Twin hasn&apos;t been built yet. Click{" "}
            <strong className="text-white">Build Twin</strong> to generate a gap analysis and
            evidence freshness report from your current capability data.
          </p>
          <p className="text-xs text-slate-400">
            The twin is advisory and does not modify your official capability scores.
          </p>
          {error && <p className="text-xs text-red-400">{error}</p>}
        </div>
      </PanelCard>
    );
  }

  if (error || !twin) {
    return (
      <PanelCard
        title="Capability Digital Twin"
        description="AI-computed profile analysis"
        actions={refreshButton}
      >
        <p className="text-sm text-red-400">{error ?? "Could not load twin."}</p>
      </PanelCard>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header card */}
      <PanelCard
        title="Capability Digital Twin"
        description={`AI-computed twin · Last built ${computedAt}`}
        actions={refreshButton}
      >
        <div className="space-y-4">
          <DisclaimerBanner text={twin.disclaimer} />
          <SummaryBar twin={twin} />
          <div className="flex flex-wrap gap-4 text-sm text-slate-300">
            <span>
              <strong className="text-white">{twin.summary.total_capabilities}</strong> capabilities
              tracked
            </span>
            <span>
              <strong className="text-red-400">{twin.summary.gap_count}</strong> gap
              {twin.summary.gap_count !== 1 ? "s" : ""} identified
            </span>
            <span>
              <strong className="text-amber-400">{twin.summary.stale_count}</strong> with stale
              evidence
            </span>
          </div>
        </div>
      </PanelCard>

      {/* Gap analysis */}
      {twin.gaps.length > 0 && (
        <PanelCard
          title={`Development Gaps (${twin.gaps.length})`}
          description="Capabilities needing attention, sorted by priority"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {twin.gaps.map((gap) => (
              <GapCard key={gap.capability_id} cap={gap} />
            ))}
          </div>
        </PanelCard>
      )}

      {/* All capabilities */}
      {twin.capabilities.length > 0 && (
        <PanelCard
          title={`All Capabilities (${twin.capabilities.length})`}
          description="Evidence freshness and trajectory for each tracked capability"
        >
          <div className="text-xs text-slate-400 flex gap-6 mb-3 font-medium uppercase tracking-wider">
            <span className="ml-auto">Level</span>
            <span>Freshness</span>
            <span>Trend</span>
          </div>
          {twin.capabilities.map((cap) => (
            <CapabilityRow key={cap.capability_id} cap={cap} />
          ))}
        </PanelCard>
      )}

      {twin.capabilities.length === 0 && (
        <PanelCard title="All Capabilities" description="No capability data yet">
          <p className="text-sm text-slate-400">
            Complete assessments to build your capability profile. Your twin will show gap analysis
            and evidence freshness once data is available.
          </p>
        </PanelCard>
      )}

      {/* Meta footer */}
      <p className="text-xs text-slate-500 text-center">
        Algorithm v{twin.algorithm_version} · Schema v{twin.twin_schema_version} · Advisory only —
        official scores are in your Engineering Passport.
      </p>
    </div>
  );
}
