"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useEffect, useState } from "react";
import { type AdaptiveJourneyResponse, fetchAdaptiveJourney } from "../../lib/api";
import { useAuth } from "../../lib/auth-context";

export default function JourneyPage() {
  const router = useRouter();
  const { user, isLoading: authLoading } = useAuth();
  const [journey, setJourney] = useState<AdaptiveJourneyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/login");
      return;
    }
    if (!user) return;

    fetchAdaptiveJourney()
      .then(setJourney)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load recommendations.");
      })
      .finally(() => setLoading(false));
  }, [authLoading, user, router]);

  if (authLoading || loading) {
    return (
      <main className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-300">
        <p>Loading your engineering journey...</p>
      </main>
    );
  }

  if (!user) return null;

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/50 px-6 py-4 flex items-center justify-between">
        <Link href="/dashboard" className="text-xl font-bold text-white">
          CapabilityOS
        </Link>
        <Link href="/dashboard" className="text-sm text-indigo-300 hover:text-indigo-200">
          Back to Dashboard
        </Link>
      </header>

      <div className="max-w-4xl mx-auto p-6 md:p-10 space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-white">Adaptive Engineering Journey</h1>
          <p className="text-slate-400 mt-2">
            Practice steps are prioritized from open project requirements and manager-verified
            capability levels.
          </p>
        </div>

        {error && (
          <div className="p-4 bg-red-950/60 border border-red-800 rounded-xl text-red-300 text-sm">
            {error}
          </div>
        )}

        {journey?.recommendations.length === 0 && !error && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-8 text-center">
            <h2 className="text-lg font-semibold text-white">No targeted gaps yet</h2>
            <p className="text-slate-400 text-sm mt-2">
              Open projects with capability requirements will create tailored recommendations.
            </p>
            <Link
              href="/projects"
              className="inline-block mt-4 text-indigo-300 hover:text-indigo-200"
            >
              Explore projects →
            </Link>
          </div>
        )}

        {journey?.recommendations.map((recommendation) => (
          <article
            key={recommendation.capability_id}
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 space-y-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-xl font-semibold text-white">
                  {recommendation.capability_name}
                </h2>
                <p className="text-sm text-slate-400 mt-1">
                  Verified level: {recommendation.verified_level ?? "Not verified"} · Target:{" "}
                  {recommendation.target_level}/5 · Gap: {recommendation.gap}
                </p>
              </div>
              <span className="text-xs px-2.5 py-1 bg-indigo-950 border border-indigo-800 text-indigo-300 rounded-full">
                Priority {recommendation.priority_score.toFixed(1)}
              </span>
            </div>

            <ul className="list-disc pl-5 text-sm text-slate-400 space-y-1">
              {recommendation.rationale.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>

            {recommendation.assessments.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-slate-200">Practice assessment</h3>
                <div className="flex flex-wrap gap-2 mt-2">
                  {recommendation.assessments.map((assessment) => (
                    <Link
                      key={assessment.id}
                      href={`/assessments/${assessment.id}/attempt`}
                      className="px-3 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-sm text-white"
                    >
                      {assessment.title} · {assessment.difficulty}
                    </Link>
                  ))}
                </div>
              </div>
            )}

            {recommendation.projects.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-slate-200">Relevant open projects</h3>
                <div className="flex flex-wrap gap-2 mt-2">
                  {recommendation.projects.map((project) => (
                    <Link
                      key={project.id}
                      href={`/projects/${project.id}`}
                      className="px-3 py-2 border border-slate-700 hover:border-indigo-600 rounded-lg text-sm text-slate-200"
                    >
                      {project.name}
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </article>
        ))}

        {journey && <p className="text-xs text-slate-500">{journey.limitation}</p>}
      </div>
    </main>
  );
}
