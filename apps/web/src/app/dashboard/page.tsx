"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  type EngineeringPassport,
  type UserCapability,
  fetchPassport,
  fetchUserCapabilities,
} from "../../lib/api";
import { useAuth } from "../../lib/auth-context";
import {
  formatDashboardDate,
  getDashboardRecords,
  getSafeAssessmentStatus,
  getSafeCapabilityScore,
  getSafePercentage,
  getSafeProficiency,
  getSafeText,
} from "./dashboard-data";

export default function DashboardPage() {
  const router = useRouter();
  const { user, isLoading, logout } = useAuth();

  const [userCapabilities, setUserCapabilities] = useState<UserCapability[] | null>(null);
  const [passport, setPassport] = useState<EngineeringPassport | null>(null);
  const [loadingData, setLoadingData] = useState(true);
  const [hasError, setHasError] = useState(false);

  const requestId = useRef(0);

  useEffect(() => {
    if (!isLoading && !user) {
      router.replace("/login");
    }
  }, [isLoading, user, router]);

  const loadDashboard = useCallback(async () => {
    if (!user) return;

    const currentRequestId = ++requestId.current;

    setLoadingData(true);
    setHasError(false);

    const [capsResult, passportResult] = await Promise.allSettled([
      fetchUserCapabilities(user.id),
      fetchPassport(),
    ]);

    if (currentRequestId !== requestId.current) return;

    let failed = false;
    if (capsResult.status === "fulfilled" && Array.isArray(capsResult.value)) {
      setUserCapabilities(capsResult.value);
    } else {
      setUserCapabilities(null);
      failed = true;
    }

    if (passportResult.status === "fulfilled" && passportResult.value != null) {
      setPassport(passportResult.value);
    } else {
      setPassport(null);
      failed = true;
    }

    setHasError(failed);
    setLoadingData(false);
  }, [user]);

  useEffect(() => {
    if (!user) {
      setLoadingData(false);
      return;
    }

    void loadDashboard();

    return () => {
      requestId.current += 1;
    };
  }, [user, loadDashboard]);

  const handleLogout = () => {
    logout();
    router.replace("/login");
  };

  if (isLoading || (user && loadingData)) {
    return (
      <main
        className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-300"
        aria-busy="true"
        aria-live="polite"
      >
        <div className="flex items-center space-x-3">
          <div className="w-5 h-5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
          <span>Loading learner workspace...</span>
        </div>
      </main>
    );
  }

  if (!user) {
    return null;
  }

  const passportCapabilities = getDashboardRecords<EngineeringPassport["capabilities"][number]>(
    passport?.capabilities,
  );
  const assessmentHistory = getDashboardRecords<EngineeringPassport["assessment_history"][number]>(
    passport?.assessment_history,
  );
  const projects = getDashboardRecords<EngineeringPassport["project_experience"][number]>(
    passport?.project_experience,
  );
  const displayName = getSafeText(user.first_name) ?? getSafeText(user.username) ?? "learner";

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <Link
            href="/"
            className="text-xl font-bold bg-gradient-to-r from-blue-400 to-indigo-300 bg-clip-text text-transparent"
          >
            CapabilityOS
          </Link>

          <span className="text-xs px-2.5 py-1 bg-indigo-950 border border-indigo-800 text-indigo-300 rounded-full font-medium">
            Learner Workspace
          </span>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="px-4 py-2 bg-slate-800 hover:bg-slate-700 active:bg-slate-900 border border-slate-700 text-slate-200 text-sm font-medium rounded-xl transition-all cursor-pointer"
        >
          Sign Out
        </button>
      </header>

      <div className="flex-1 max-w-5xl w-full mx-auto p-6 md:p-10 space-y-8">
        <div className="bg-gradient-to-r from-indigo-900/40 via-slate-900 to-slate-900 border border-indigo-900/50 rounded-2xl p-6 sm:p-8 shadow-xl">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
            Welcome back, {displayName}!
          </h1>
          <p className="text-slate-400 mt-2 max-w-2xl">
            Track your capabilities, review assessment history, and build your Engineering Passport.
          </p>
        </div>

        {hasError && (
          <div
            role="alert"
            className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 bg-amber-950/50 border border-amber-800 rounded-xl text-amber-200 text-sm"
          >
            <span>
              Some dashboard information is unavailable. Your displayed information may be
              incomplete.
            </span>
            <button
              type="button"
              onClick={() => void loadDashboard()}
              className="self-start sm:self-auto rounded-lg border border-amber-700 px-3 py-2 hover:bg-amber-900/50 focus:outline-none focus:ring-2 focus:ring-amber-300"
            >
              Retry
            </button>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
          <Link
            href="/capabilities"
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 hover:border-indigo-700 transition-all"
          >
            <h2 className="text-lg font-semibold text-white">Capabilities</h2>
            <p className="text-slate-400 text-sm mt-1">
              {userCapabilities === null
                ? "Capability information unavailable"
                : `${userCapabilities.length} capabilities tracked`}
            </p>
            <span className="text-indigo-400 text-sm font-medium mt-4 block">
              View Capabilities →
            </span>
          </Link>

          <Link
            href="/assessments"
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 hover:border-indigo-700 transition-all"
          >
            <h2 className="text-lg font-semibold text-white">Assessments</h2>
            <p className="text-slate-400 text-sm mt-1">Discover and take assessments</p>
            <span className="text-indigo-400 text-sm font-medium mt-4 block">
              Find Assessments →
            </span>
          </Link>

          <Link
            href="/passport"
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 hover:border-indigo-700 transition-all"
          >
            <h2 className="text-lg font-semibold text-white">Engineering Passport</h2>
            <p className="text-slate-400 text-sm mt-1">View your verified capability profile</p>
            <span className="text-indigo-400 text-sm font-medium mt-4 block">View Passport →</span>
          </Link>

          <Link
            href="/journey"
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 hover:border-indigo-700 transition-all"
          >
            <h2 className="text-lg font-semibold text-white">Adaptive Journey</h2>
            <p className="text-slate-400 text-sm mt-1">
              Find a practical next step for verified skill gaps
            </p>
            <span className="text-indigo-400 text-sm font-medium mt-4 block">
              View Recommendations →
            </span>
          </Link>
        </div>

        <section
          aria-labelledby="capability-progress-heading"
          className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 sm:p-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <h2 id="capability-progress-heading" className="text-xl font-semibold text-white">
              Capability progress
            </h2>
            <Link
              href="/capabilities"
              className="text-sm font-medium text-indigo-300 hover:text-indigo-200"
            >
              View capabilities →
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl bg-slate-950/50 border border-slate-800 p-4">
              <p className="text-sm text-slate-400">Learner capability records</p>
              <p className="mt-1 text-2xl font-bold text-white">
                {userCapabilities === null ? "—" : userCapabilities.length}
              </p>
            </div>
            {passportCapabilities.length === 0 ? (
              <div className="rounded-xl bg-slate-950/50 border border-slate-800 p-4 text-sm text-slate-400">
                {passport
                  ? "No proficiency details are present in your Engineering Passport."
                  : "Passport proficiency details are unavailable."}
              </div>
            ) : (
              <div className="space-y-4 rounded-xl bg-slate-950/50 border border-slate-800 p-4">
                <p className="text-sm text-slate-400">Engineering Passport proficiency</p>
                {passportCapabilities.slice(0, 3).map((capability, index) => {
                  const name = getSafeText(capability?.name) ?? "Capability name unavailable";
                  const level = getSafeProficiency(capability?.proficiency_level);
                  const score = getSafeCapabilityScore(capability?.score);
                  const date = formatDashboardDate(capability?.last_assessed_at);
                  return (
                    <div key={`${getSafeText(capability?.id) ?? "capability"}-${index}`}>
                      <div className="flex justify-between gap-2 text-sm">
                        <span className="text-slate-200">{name}</span>
                        <span className="text-indigo-300">
                          {level === null ? "Level unavailable" : `Level ${level}/4`}
                        </span>
                      </div>
                      {level !== null && (
                        <div aria-hidden="true" className="mt-2 h-2 rounded-full bg-slate-800">
                          <div
                            className="h-2 rounded-full bg-indigo-500"
                            style={{ width: `${(level / 4) * 100}%` }}
                          />
                        </div>
                      )}
                      <p className="mt-1 text-xs text-slate-500">
                        {score === null ? "Score unavailable" : `Score ${score.toFixed(1)} / 100`}
                        {date ? ` · Assessed ${date}` : ""}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <section
            aria-labelledby="assessment-history-heading"
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 sm:p-6"
          >
            <div className="flex justify-between gap-3 mb-4">
              <h2 id="assessment-history-heading" className="text-lg font-semibold text-white">
                Assessment history
              </h2>
              <Link href="/assessments" className="text-sm text-indigo-300 hover:text-indigo-200">
                Explore →
              </Link>
            </div>
            {assessmentHistory.length === 0 ? (
              <p className="text-sm text-slate-400">
                {passport
                  ? "No assessment history is available in your passport yet."
                  : "Assessment history is unavailable."}
              </p>
            ) : (
              <ul className="divide-y divide-slate-800">
                {assessmentHistory.slice(0, 3).map((item, index) => {
                  const title =
                    getSafeText(item?.assessment_title) ?? "Assessment title unavailable";
                  const percentage = getSafePercentage(item?.percentage);
                  const date = formatDashboardDate(item?.submitted_at);
                  return (
                    <li
                      key={`${getSafeText(item?.attempt_id) ?? getSafeText(item?.assessment_id) ?? "assessment"}-${index}`}
                      className="py-3"
                    >
                      <p className="font-medium text-slate-200 break-words">{title}</p>
                      <p className="mt-1 text-xs text-slate-400">
                        {getSafeAssessmentStatus(item?.status)}
                        {date ? ` · ${date}` : ""}
                        {percentage !== null ? ` · ${percentage.toFixed(0)}%` : ""}
                      </p>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
          <section
            aria-labelledby="passport-summary-heading"
            className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 sm:p-6"
          >
            <h2 id="passport-summary-heading" className="text-lg font-semibold text-white">
              Engineering Passport
            </h2>
            <p className="text-sm text-slate-400 mt-2">
              {passport
                ? `${passportCapabilities.length} passport capability records · ${projects.length} project experiences`
                : "Passport details are unavailable."}
            </p>
            <Link
              href="/passport"
              className="inline-flex mt-4 text-sm font-semibold text-indigo-300 hover:text-indigo-200"
            >
              View Engineering Passport →
            </Link>
          </section>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 md:p-8 space-y-6">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <h2 className="text-lg font-semibold text-slate-200">Authenticated Learner Profile</h2>
            <span className="inline-flex items-center px-3 py-1 bg-emerald-950 border border-emerald-800 text-emerald-300 text-xs font-semibold rounded-full">
              <span className="w-2 h-2 bg-emerald-400 rounded-full mr-2 animate-pulse" />
              Active Account
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block mb-1">
                Full Name
              </span>
              <span className="text-slate-100 font-medium">
                {getSafeText(user.first_name) ?? "Name unavailable"}{" "}
                {getSafeText(user.last_name) ?? ""}
              </span>
            </div>
            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block mb-1">
                Username
              </span>
              <span className="text-indigo-300 font-mono font-medium">
                @{getSafeText(user.username) ?? "unavailable"}
              </span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4">
          <Link href="/profile" className="text-indigo-400 hover:text-indigo-300 font-medium">
            Update Profile →
          </Link>
          <Link href="/" className="text-indigo-400 hover:text-indigo-300 font-medium">
            ← Back to Home
          </Link>
        </div>
      </div>
    </main>
  );
}
