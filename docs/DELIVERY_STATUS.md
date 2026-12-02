# CapabilityOS Delivery Status

**Snapshot date:** 2026-12-02  
**Deadline:** 2026-12-30  
**Source of truth:** GitHub `main`, commit `0d51648992f529d9e340502192495ee3793b3336`

## Current state

- The application has authentication and role dependencies, learner assessment attempts and evidence, capability scoring, project flows, and learner dashboard/passport pages.
- The assessment workflow test covers learner ownership, answer-key redaction before submission, rule-based evidence creation, and the requirement that assessment evidence does not automatically verify a capability.
- PR #18 is merged. Post-merge CI run [46818247478](https://github.com/mass96-ui/CapabilityOS/actions/runs/46818247478) passed frontend quality (including the production dependency audit, lint, typecheck, tests, and build), backend tests/lint, and both container builds.
- A fresh `pip-audit` of `main`'s API requirements found 11 advisory records across 5 packages, including critical Python-JOSE and high ECDSA advisories. PR #20 replaces the affected JWT library, updates fixed package pins, adds the missing `asyncpg` driver, and adds a backend audit gate. Its updated CI is pending; `pip-audit` on the updated requirements reports no known vulnerabilities.

## Known defects and security visibility

- **PostgreSQL startup is not yet validated.** Docker Compose configures `postgresql+asyncpg`, while `main` did not include `asyncpg` in the API requirements; PR #20 addresses that missing driver. The baseline Alembic revision also contains raw `DATETIME` declarations (37 occurrences), which are not PostgreSQL timestamp types. The API runs `alembic upgrade head` during development startup. Do not claim the PostgreSQL path works until fresh-database migration checks pass.
- **Existing-database compatibility is unknown.** There is no available PostgreSQL instance or verified production schema to test an upgrade against. Do not rewrite an applied baseline or merge PR #3's migration changes until both fresh and existing-database paths can be validated.
- Main's CI currently has frontend quality, backend tests/lint, and container-build jobs, but no database-migration job or backend Python dependency audit. PR #20 proposes the backend audit gate.
- No open repository issues were returned. The Dependabot alerts API reports alerts are disabled, so this is not evidence that the repository has no vulnerabilities. Main's frontend production audit passed its configured high-severity threshold; the backend audit findings above are from a fresh scan.
- Assessment ownership, learner/manager access to assessment-bank writes, and answer-key withholding have focused tests. Full authenticated browser journeys, OTP/email delivery, and the complete learner/manager/admin/CEO endpoint matrix remain unverified.

## Migrations

The current revision chain is a single head:

`21b2ae104f6f` (baseline) → `f7df2db5708d` → `a1b2c3d4e5f6` → `b2c3d4e5f6a7` → `c3d4e5f6a7b8` (head)

The baseline uses raw SQL with `DATETIME`; no migration was run as part of this snapshot. PR #3 modifies that baseline and is conflicting with current `main`.

## Open pull requests and decisions

| PR | Current finding | Decision |
|---|---|---|
| [#3](https://github.com/mass96-ui/CapabilityOS/pull/3) | Conflicts with `main`; includes baseline migration changes. Its green checks are from an older base. Its branch has 9 commits not reachable from `main`. | Keep open; do not merge wholesale. Extract only safe changes after current-base validation. |
| [#9](https://github.com/mass96-ui/CapabilityOS/pull/9) | Node 25 update fails the production web-image build. | Do not merge; retain branch. |
| [#10](https://github.com/mass96-ui/CapabilityOS/pull/10) | Grouped dependency update fails frozen-lockfile installation and web-image build. | Do not merge; split/recreate only compatible updates. |
| [#11](https://github.com/mass96-ui/CapabilityOS/pull/11) | Tailwind 4 update fails the frontend production build. | Do not merge; defer major upgrade. |
| [#12](https://github.com/mass96-ui/CapabilityOS/pull/12) | TypeScript 7 update fails typecheck. | Do not merge; defer major upgrade. |
| [#14](https://github.com/mass96-ui/CapabilityOS/pull/14) | `@types/node` 26 update passed the checks then configured, but predates current container-build CI. | Re-run current CI and review compatibility before considering it. |
| [#15](https://github.com/mass96-ui/CapabilityOS/pull/15) | React/ReactDOM update fails the frontend production build. | Do not merge until versions are aligned and CI passes. |
| [#20](https://github.com/mass96-ui/CapabilityOS/pull/20) | Replaces the flagged JWT library with PyJWT 2.15.1, updates vulnerable pins, adds `asyncpg`, and adds a backend `pip-audit` CI gate. Updated CI is pending; the updated requirements audit found no known vulnerabilities. | Review after current-head checks; migration portability remains unresolved. |
| [#21](https://github.com/mass96-ui/CapabilityOS/pull/21) | This documentation snapshot. | Keep CI and review status on the live PR; do not duplicate it here. |

PR #5 was closed as superseded by #6/#7; PR #8 was closed after its Python 3.15 image failed. PRs #6, #7, #16, #17, #18, and #19 are merged.

## Unmerged branch work

- `copilot/learner-dashboard-ux` has 5 commits not reachable from `main` and is 14 commits behind. Its diff contains a dashboard refactor, helper tests, and a validation workflow; review before promoting.
- `ci-production-hardening` (PR #3) has 9 commits not reachable from `main`.
- These ancestry counts do not prove that every commit contains unique code. No branches were deleted.
- No Twin-related code or references were found across the fetched remote branches. There is no existing implementation in the current GitHub snapshot to integrate; do not invent or recreate it.

## Remaining MVP work and deadline risk

1. Validate the Docker Compose PostgreSQL path using a fresh PostgreSQL database and a representative existing database before changing migration history.
2. Add migration checks to CI and complete authenticated API/browser journeys and role-based endpoint coverage.
3. Review the unmerged dashboard branch and resolve dependency updates individually, based on actual compatibility checks.
4. Integrate Capability Digital Twin Phase 0/1 only if its approved source is added to the repository; no Phase 2 work is in scope.

**Deadline risk: High.** The main CI suite is green, but PostgreSQL startup/migrations and authenticated end-to-end flows are not verified; multiple dependency PRs fail compatibility checks. No external credentials are currently required to address the documented code and CI work.
