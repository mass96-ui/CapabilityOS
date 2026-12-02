# CapabilityOS Delivery Status

**Snapshot date:** 2026-12-02  
**Deadline:** 2026-12-30  
**Snapshot base:** GitHub `main` at `4c24702b2feb6b71a6da3f0246db732e2fe76789`

## Current state

- The application has authentication and role dependencies, learner assessment attempts and evidence, capability scoring, project flows, and learner dashboard/passport pages.
- The assessment workflow test covers learner ownership, answer-key redaction before submission, rule-based evidence creation, and the requirement that assessment evidence does not automatically verify a capability.
- PR #18 is merged. Post-merge CI run [46818247478](https://github.com/mass96-ui/CapabilityOS/actions/runs/46818247478) passed frontend quality (including the production dependency audit, lint, typecheck, tests, and build), backend tests/lint, and both container builds.
- A fresh `pip-audit` of `main`'s API requirements found 11 advisory records across 5 packages, including critical Python-JOSE and high ECDSA advisories. PR #20 replaced the affected JWT library, updated fixed package pins, added the missing `asyncpg` driver, and added a backend audit gate. It merged as `932b19a`; final PR CI run [46822336679](https://github.com/mass96-ui/CapabilityOS/actions/runs/46822336679) and post-merge `main` run [46822679679](https://github.com/mass96-ui/CapabilityOS/actions/runs/46822679679) passed frontend quality, backend tests/lint, and container builds. `pip-audit` on the updated requirements reports no known vulnerabilities.
- PR #22 fixed the API runtime image by copying in its Python environment, running as UID/GID 10001, and adding readiness and graceful-shutdown checks. Its CI run [46824672000](https://github.com/mass96-ui/CapabilityOS/actions/runs/46824672000) passed the image smoke test; post-merge `main` run [46825026609](https://github.com/mass96-ui/CapabilityOS/actions/runs/46825026609) passed frontend quality, backend tests/lint, and container builds including the smoke test.

## Known defects and security visibility

- **PostgreSQL startup on `main` is not yet validated.** Docker Compose configures `postgresql+asyncpg`; PR #20 added the driver. Main's baseline Alembic revision still contains raw `DATETIME` declarations (37 occurrences), which are not PostgreSQL timestamp types. PR #3's current head changed those to `TIMESTAMP`, and its fresh-PostgreSQL migration job passed in run [46823935747](https://github.com/mass96-ui/CapabilityOS/actions/runs/46823935747). That change is not on `main`; the PR check used base `932b19a`, before PR #22.
- **Existing-database compatibility remains unknown.** No representative existing PostgreSQL database/schema has been validated. Do not merge PR #3's baseline changes until both fresh-database and existing-database upgrade paths are verified.
- Main's CI includes frontend quality, backend tests/lint, container builds with an API runtime smoke test, and a backend Python dependency audit. It still has no PostgreSQL migration job.
- No open repository issues were returned. The Dependabot alerts API reports alerts are disabled, so this is not evidence that the repository has no vulnerabilities. Main's frontend production audit passed its configured high-severity threshold; the backend audit findings above are from a fresh scan.
- Assessment ownership, learner/manager access to assessment-bank writes, and answer-key withholding have focused tests. Full authenticated browser journeys, OTP/email delivery, and the complete learner/manager/admin/CEO endpoint matrix remain unverified.

## Migrations

The current revision chain is a single head:

`21b2ae104f6f` (baseline) → `f7df2db5708d` → `a1b2c3d4e5f6` → `b2c3d4e5f6a7` → `c3d4e5f6a7b8` (head)

The baseline on `main` uses raw SQL with `DATETIME`; no migration was run against PostgreSQL as part of this snapshot. PR #3 modifies that baseline to use `TIMESTAMP` and passes a fresh-PostgreSQL migration job, but the PR has not been validated against a representative existing database and its base predates PR #22.

## Open pull requests and decisions

| PR | Current finding | Decision |
|---|---|---|
| [#3](https://github.com/mass96-ui/CapabilityOS/pull/3) | Includes baseline `DATETIME`→`TIMESTAMP` changes and a fresh-PostgreSQL migration job. Checks passed on head `f8d5b15` against base `932b19a`; it has 9 commits not reachable from `main`. | Keep open; do not merge wholesale. Fresh migration checks pass on its branch, but existing-database compatibility and current-base checks remain outstanding. PR #22 separately extracted safe API runtime hardening. |
| [#9](https://github.com/mass96-ui/CapabilityOS/pull/9) | Node 25 update fails the production web-image build. | Do not merge; retain branch. |
| [#10](https://github.com/mass96-ui/CapabilityOS/pull/10) | Grouped dependency update fails frozen-lockfile installation and web-image build. | Do not merge; split/recreate only compatible updates. |
| [#11](https://github.com/mass96-ui/CapabilityOS/pull/11) | Tailwind 4 update fails the frontend production build. | Do not merge; defer major upgrade. |
| [#12](https://github.com/mass96-ui/CapabilityOS/pull/12) | TypeScript 7 update fails typecheck. | Do not merge; defer major upgrade. |
| [#14](https://github.com/mass96-ui/CapabilityOS/pull/14) | `@types/node` 26 update passed the checks then configured, but predates current container-build CI. | Re-run current CI and review compatibility before considering it. |
| [#15](https://github.com/mass96-ui/CapabilityOS/pull/15) | React/ReactDOM update fails the frontend production build. | Do not merge until versions are aligned and CI passes. |
PR #5 was closed as superseded by #6/#7; PR #8 was closed after its Python 3.15 image failed. PRs #6, #7, #16, #17, #18, #19, #20, #21, and #22 are merged.

## Unmerged branch work

- `copilot/learner-dashboard-ux` has 5 commits not reachable from `main` and is 14 commits behind. Its diff contains a dashboard refactor, helper tests, and a validation workflow; review before promoting.
- `ci-production-hardening` (PR #3) has 9 commits not reachable from `main`.
- These ancestry counts do not prove that every commit contains unique code. No branches were deleted.
- No Twin-related code or references were found across the fetched remote branches. There is no existing implementation in the current GitHub snapshot to integrate; do not invent or recreate it.

## Remaining MVP work and deadline risk

1. Validate the PostgreSQL migration path on current `main`, including a representative existing database, before changing migration history.
2. Add migration checks to CI and complete authenticated API/browser journeys and role-based endpoint coverage.
3. Review the unmerged dashboard branch and resolve dependency updates individually, based on actual compatibility checks.
4. Integrate Capability Digital Twin Phase 0/1 only if its approved source is added to the repository; no Phase 2 work is in scope.

**Deadline risk: High.** Main CI is green and the API runtime image is smoke-tested, but PostgreSQL migration compatibility against an existing database and authenticated end-to-end flows remain unverified; multiple dependency PRs fail compatibility checks. A representative existing PostgreSQL schema is still needed for a reliable upgrade-path validation.
