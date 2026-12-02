# CapabilityOS Delivery Status

**Snapshot date:** 2026-12-02  
**Deadline:** 2026-12-30  
**Code baseline:** `7a4ea0cf424fc34f171b48057c536bdee23f41af`

**Status-doc merge on `main`:** `183d3dd43d4874b1df58226d18f80a9dd3412499`

## Current baseline

- PR [#3](https://github.com/mass96-ui/CapabilityOS/pull/3) merged at `8f6d77c`, preserving its original head. Main CI [46840429306](https://github.com/mass96-ui/CapabilityOS/actions/runs/46840429306) passed frontend quality (including dependency audit, lint, typecheck, unit tests, and build), backend tests/lint/dependency audit, PostgreSQL migration checks, container builds, and API runtime smoke testing.
- PRs [#28](https://github.com/mass96-ui/CapabilityOS/pull/28) and [#29](https://github.com/mass96-ui/CapabilityOS/pull/29) are merged. The web image accepts a build-time API URL; deployment status is recorded in `COMPLETION_STATUS.md`.
- Focused PR [#30](https://github.com/mass96-ui/CapabilityOS/pull/30) merged at `7a4ea0c`. Its CI [46846120543](https://github.com/mass96-ui/CapabilityOS/actions/runs/46846120543) and post-merge main CI [46846529320](https://github.com/mass96-ui/CapabilityOS/actions/runs/46846529320) passed frontend, backend, migration, and container checks.
- Status PR [#31](https://github.com/mass96-ui/CapabilityOS/pull/31) merged at `183d3dd`; post-merge CI [46847450823](https://github.com/mass96-ui/CapabilityOS/actions/runs/46847450823) passed.
- Main includes authentication and role dependencies, assessment attempts/answers/evidence, capability scoring, project flows, learner dashboard/passport pages, verified-evidence-gated intelligence, and production container/migration validation.
- Assessment evidence remains rule-based and unverified by default. AI/deterministic recommendations do not change authoritative capability scoring.

## Authorization and user journeys

- Roles stored by the application are learner, manager, and admin. `is_superuser` provides platform-wide administration and is the current CEO/platform-admin representation; no separate CEO role exists.
- Registration explicitly creates unverified, non-superuser accounts and rejects privilege fields from client requests. Learners cannot write the assessment bank; managers, admins, and platform superusers can. Assessment attempt ownership is derived from the authenticated user.
- PR #30 tightens unknown-role rejection, allows admins as well as managers/superusers into the existing manager workspace, and adds focused registration, assessment-bank, and email transport tests.
- Local verification: backend `90 passed` against a disposable SQLite database, changed-file Ruff passed; web `10 passed`, Biome lint and TypeScript typecheck passed; production web build succeeded; all `5` Playwright browser journeys passed. E2E API calls and SMTP are mocked, so this is not production authentication or live-mail verification.
- The backend suite used a disposable SQLite database; no production or pre-existing local database was used.

## Dashboard branch decision

- `copilot/learner-dashboard-ux` is diverged: 5 commits ahead and 60 behind `main`. Its latest custom workflow run [43549413606](https://github.com/mass96-ui/CapabilityOS/actions/runs/43549413606) failed. It is not safe to merge wholesale.
- Useful dashboard display/error-handling improvements and helper tests were ported and merged in PR #30. Existing Adaptive Journey and Engineering Passport access remain intact. The branch-specific workflow was not copied; repository CI now covers the browser journeys.

## Migrations and data safety

The migration graph has one head:

`21b2ae104f6f` → `f7df2db5708d` → `a1b2c3d4e5f6` → `b2c3d4e5f6a7` → `c3d4e5f6a7b8` (head)

Main CI applies the chain to fresh PostgreSQL, verifies timezone-aware timestamp columns, upgrades a pre-change SQLite database while preserving a seeded row, and checks for a single migration head. No migration was introduced in this branch. Existing production PostgreSQL compatibility remains unverified because no production database was available.

## Open pull requests

Open PRs are Dependabot updates [#9](https://github.com/mass96-ui/CapabilityOS/pull/9), [#10](https://github.com/mass96-ui/CapabilityOS/pull/10), [#11](https://github.com/mass96-ui/CapabilityOS/pull/11), [#12](https://github.com/mass96-ui/CapabilityOS/pull/12), [#14](https://github.com/mass96-ui/CapabilityOS/pull/14), and [#15](https://github.com/mass96-ui/CapabilityOS/pull/15). They were not changed during this task; review each against current CI and compatibility before merging.

## Deployment status and blockers

- **Not deployed.** The repository has local Docker Compose configuration but no production hosting-provider configuration. GitHub currently has no deployment environments, Actions variables, or Actions secrets configured for this repository.
- Production `DATABASE_URL`, secret keys, `SMTP_HOST`/credentials, `CORS_ORIGINS`, `TRUSTED_HOSTS`, and public web/API HTTPS URLs must be configured in the selected host's secret/config store. SMTP defaults to localhost in `.env.example`.
- No public URLs exist to smoke test. Production database migration, live OTP email, login, and role-boundary checks remain blocked until an authorized hosting project and its managed PostgreSQL/SMTP configuration are connected. Never send credentials in chat.
- The admin app remains a scaffold. No Capability Digital Twin implementation is present on current `main`; no Phase 2 work was started.

## Immediate next action

Authorize/connect a production hosting project with managed PostgreSQL and SMTP secrets, then deploy the existing containers, apply migrations, and run public HTTPS authentication, learner, and role-boundary smoke tests. Merge this focused branch only after its CI checks pass.
