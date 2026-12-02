# CapabilityOS MVP Completion Status

Updated: 2026-12-02. Code baseline: `7a4ea0cf424fc34f171b48057c536bdee23f41af`; status PR #31 merged to `main` at `183d3dd43d4874b1df58226d18f80a9dd3412499`.

## Completed

- PR [#3](https://github.com/mass96-ui/CapabilityOS/pull/3) merged without rewriting its head. Post-merge CI [46840429306](https://github.com/mass96-ui/CapabilityOS/actions/runs/46840429306) passed frontend quality, backend tests/lint, database migration checks, and container builds/runtime smoke test.
- PRs [#28](https://github.com/mass96-ui/CapabilityOS/pull/28) and [#29](https://github.com/mass96-ui/CapabilityOS/pull/29) merged; production web images accept an explicit API URL, and delivery status is tracked here.
- PR [#30](https://github.com/mass96-ui/CapabilityOS/pull/30) merged the dashboard and authorization/browser-journey work. PR CI [46846120543](https://github.com/mass96-ui/CapabilityOS/actions/runs/46846120543) and post-merge `main` CI [46846529320](https://github.com/mass96-ui/CapabilityOS/actions/runs/46846529320) passed all required checks.
- PR [#31](https://github.com/mass96-ui/CapabilityOS/pull/31) merged these status updates at `183d3dd`; CI [46847450823](https://github.com/mass96-ui/CapabilityOS/actions/runs/46847450823) passed after the docs-only merge.
- Dashboard UX changes were selectively ported from the stale `copilot/learner-dashboard-ux` branch. Its 5-commit, 60-behind branch and failing custom CI were not merged. The port keeps the Adaptive Journey/Profile links and improves partial-load errors and data display.
- Backend authorization now rejects unrecognized roles; registration rejects client-supplied privilege fields. Assessment-bank API tests cover learner rejection and manager/admin/platform-superuser access. CEO/platform admin maps to `is_superuser`; there is no separate CEO role.
- Added SMTP transport unit coverage and browser journeys for learner registration → email OTP verification → dashboard, learner manager-route denial, and manager/admin/platform-superuser manager-workspace access.

## Verification

- Backend: `90 passed` against a newly created disposable SQLite database; no existing database was used. Ruff passed on changed Python files.
- Web: `10` unit tests passed; Biome lint and TypeScript typecheck passed.
- Browser: `5` Playwright journeys passed locally using mocked API responses. SMTP delivery is tested with a mocked SMTP transport, not a live mail account.
- Production web build succeeded. Next.js emitted an optional ESLint-package warning; the build completed successfully.
- Migration chain has one head, `c3d4e5f6a7b8`. Main CI validates fresh PostgreSQL migration and a data-preserving SQLite upgrade; no migration was added in this work.
- Post-merge CI [46847450823](https://github.com/mass96-ui/CapabilityOS/actions/runs/46847450823) passed on the status-update merge commit `183d3dd`; PR #30's application changes and CI remain covered by [46846120543](https://github.com/mass96-ui/CapabilityOS/actions/runs/46846120543).

## Remaining work and blockers

- The application is **not deployed**. No production hosting project, deployment environment, repository actions variables/secrets, or public frontend/API URLs are configured.
- Production PostgreSQL and SMTP credentials must be configured in an authorized host's secret store. Do not send secrets in chat or commit them.
- Live HTTPS, OTP delivery, production migration, and learner/role smoke tests remain blocked until a host and secrets are available.
- Open Dependabot PRs: [#9](https://github.com/mass96-ui/CapabilityOS/pull/9), [#10](https://github.com/mass96-ui/CapabilityOS/pull/10), [#11](https://github.com/mass96-ui/CapabilityOS/pull/11), [#12](https://github.com/mass96-ui/CapabilityOS/pull/12), [#14](https://github.com/mass96-ui/CapabilityOS/pull/14), and [#15](https://github.com/mass96-ui/CapabilityOS/pull/15). No dependency PR was changed here.
- No Capability Digital Twin implementation is present on current `main`; this work did not invent or recreate one. The admin app remains a scaffold.

## Next action

Authorize/connect the production hosting project with managed PostgreSQL and SMTP secrets; then deploy the existing containers, apply migrations, and run public HTTPS authentication and role-boundary smoke tests.
