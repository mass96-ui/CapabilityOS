# CapabilityOS Delivery Status

**Snapshot date:** 2026-12-02  
**Deadline:** 2026-12-30  
**Snapshot base:** GitHub `main` at `b2e4ecdafcea241016379ba3e5670094b97e1b39`

## Current state

- The application has authentication and role dependencies, learner assessment attempts and evidence, capability scoring, project flows, and learner dashboard/passport pages.
- The assessment workflow test covers learner ownership, answer-key redaction before submission, rule-based evidence creation, and the requirement that assessment evidence does not automatically verify a capability.
- PR #18 is merged. Post-merge CI run [46818247478](https://github.com/mass96-ui/CapabilityOS/actions/runs/46818247478) passed frontend quality (including the production dependency audit, lint, typecheck, tests, and build), backend tests/lint, and both container builds.
- A fresh `pip-audit` of `main`'s API requirements found 11 advisory records across 5 packages, including critical Python-JOSE and high ECDSA advisories. PR #20 replaced the affected JWT library, updated fixed package pins, added the missing `asyncpg` driver, and added a backend audit gate. It merged as `932b19a`; final PR CI run [46822336679](https://github.com/mass96-ui/CapabilityOS/actions/runs/46822336679) and post-merge `main` run [46822679679](https://github.com/mass96-ui/CapabilityOS/actions/runs/46822679679) passed frontend quality, backend tests/lint, and container builds. `pip-audit` on the updated requirements reports no known vulnerabilities.
- PR #22 fixed the API runtime image by copying in its Python environment, running as UID/GID 10001, and adding readiness and graceful-shutdown checks. Its CI run [46824672000](https://github.com/mass96-ui/CapabilityOS/actions/runs/46824672000) passed the image smoke test; post-merge `main` run [46825026609](https://github.com/mass96-ui/CapabilityOS/actions/runs/46825026609) passed frontend quality, backend tests/lint, and container builds including the smoke test.
- PR #24 replaced the baseline's 37 raw `DATETIME` declarations with PostgreSQL-compatible `TIMESTAMP WITH TIME ZONE`, matching the timezone-aware SQLAlchemy models. CI validated a fresh PostgreSQL migration, all generated timestamp-column types, and upgrading a pre-change SQLite database from the baseline while preserving a seeded row. All PR checks passed in run [46827206078](https://github.com/mass96-ui/CapabilityOS/actions/runs/46827206078); it merged as `4dcdc623`. Post-merge `main` run [46827560744](https://github.com/mass96-ui/CapabilityOS/actions/runs/46827560744) passed.
- PR #26 adds a verified-capability intelligence MVP: authenticated learner capability insights, human-verification-gated project matching, deterministic adaptive recommendations, and explainable assessment-rubric feedback. It preserves scoring formulas and leaves assessment evidence unverified. No migration or dependency changes. Local focused API tests passed (14), Ruff passed, and frontend Biome lint/typecheck/build passed. CI run [46833086808](https://github.com/mass96-ui/CapabilityOS/actions/runs/46833086808) passed backend tests/lint, frontend quality, migration validation, and container builds. The branch does not integrate an AI provider or inspect submitted code/artifacts; this limitation is stated in the UI and PR.

## Known defects and security visibility

- **PostgreSQL fresh-database startup is validated in CI.** Main's baseline now uses timezone-aware timestamp types, and its migration job builds a fresh PostgreSQL schema and verifies all `*_at` columns.
- **Existing PostgreSQL database compatibility remains unverified.** CI upgrades a disposable SQLite database from the pre-change baseline and confirms data is preserved, but no representative existing PostgreSQL database was available. This is not a production-data migration test.
- Main's CI now includes frontend quality, backend tests/lint, container builds with an API runtime smoke test, a backend Python dependency audit, fresh-PostgreSQL migration/type checks, and existing-SQLite upgrade/data-preservation checks.
- No open repository issues were returned. The Dependabot alerts API reports alerts are disabled, so this is not evidence that the repository has no vulnerabilities. Main's frontend production audit passed its configured high-severity threshold; the backend audit findings above are from a fresh scan.
- Assessment ownership, learner/manager access to assessment-bank writes, and answer-key withholding have focused tests. Full authenticated browser journeys, OTP/email delivery, and the complete learner/manager/admin/CEO endpoint matrix remain unverified.

## Migrations

The current revision chain is a single head:

`21b2ae104f6f` (baseline) → `f7df2db5708d` → `a1b2c3d4e5f6` → `b2c3d4e5f6a7` → `c3d4e5f6a7b8` (head)

The baseline on `main` uses raw SQL with `TIMESTAMP WITH TIME ZONE` for all 37 date/time columns. PR #24's CI validated fresh PostgreSQL migration and timezone-aware column types, plus a SQLite database created from the pre-change baseline and upgraded to head with a seeded row preserved. No existing PostgreSQL database/schema was available for an upgrade test; production-data compatibility remains unverified.

## Open pull requests and decisions

| PR | Current finding | Decision |
|---|---|---|
| [#3](https://github.com/mass96-ui/CapabilityOS/pull/3) | Open on head `ddf4297` against base `4c24702`; it predates current `main`. | Keep open; do not merge wholesale. The safe timezone-aware baseline fix and migration CI are now on `main` via PR #24. Review any remaining PR #3 changes individually before promotion. |
| [#9](https://github.com/mass96-ui/CapabilityOS/pull/9) | Node 25 update fails the production web-image build. | Do not merge; retain branch. |
| [#10](https://github.com/mass96-ui/CapabilityOS/pull/10) | Grouped dependency update fails frozen-lockfile installation and web-image build. | Do not merge; split/recreate only compatible updates. |
| [#11](https://github.com/mass96-ui/CapabilityOS/pull/11) | Tailwind 4 update fails the frontend production build. | Do not merge; defer major upgrade. |
| [#12](https://github.com/mass96-ui/CapabilityOS/pull/12) | TypeScript 7 update fails typecheck. | Do not merge; defer major upgrade. |
| [#14](https://github.com/mass96-ui/CapabilityOS/pull/14) | `@types/node` 26 update passed the checks then configured, but predates current container-build CI. | Re-run current CI and review compatibility before considering it. |
| [#15](https://github.com/mass96-ui/CapabilityOS/pull/15) | React/ReactDOM update fails the frontend production build. | Do not merge until versions are aligned and CI passes. |
| [#26](https://github.com/mass96-ui/CapabilityOS/pull/26) | Verified capability intelligence MVP; all checks passed on run [46833086808](https://github.com/mass96-ui/CapabilityOS/actions/runs/46833086808). | Merge after the status-document update passes its CI run. |
PR #5 was closed as superseded by #6/#7; PR #8 was closed after its Python 3.15 image failed. PRs #6, #7, #16, #17, #18, #19, #20, #21, and #22 are merged.

## Unmerged branch work

- `copilot/learner-dashboard-ux` has 5 commits not reachable from `main` and is 14 commits behind. Its diff contains a dashboard refactor, helper tests, and a validation workflow; review before promoting.
- `ci-production-hardening` (PR #3) has 9 commits not reachable from `main`.
- `feat/verified-capability-intelligence` contains the focused PR #26 work and is based on the recorded `main` snapshot.
- These ancestry counts do not prove that every commit contains unique code. No branches were deleted.
- No Twin-related code or references were found across the fetched remote branches. There is no existing implementation in the current GitHub snapshot to integrate; do not invent or recreate it.

## Remaining MVP work and deadline risk

1. Merge PR #26 after its documentation-update CI run, then verify post-merge `main` CI.
2. If a representative existing PostgreSQL database becomes available, validate its upgrade path; current CI covers fresh PostgreSQL and existing SQLite only.
3. Complete authenticated browser journeys and the full role-based endpoint matrix.
4. Review the unmerged dashboard branch and resolve dependency updates individually, based on actual compatibility checks.
5. Integrate Capability Digital Twin Phase 0/1 only if its approved source is added to the repository; no Phase 2 work is in scope.

**Deadline risk: High.** Main CI is green and the API runtime image is smoke-tested, but PostgreSQL migration compatibility against an existing database and authenticated end-to-end flows remain unverified; multiple dependency PRs fail compatibility checks. A representative existing PostgreSQL schema is still needed for a reliable upgrade-path validation.
