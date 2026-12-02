# CapabilityOS MVP Completion Status

Updated: 2026-12-02. Latest verified `main`: `9c6eec39f594d684b95056e74243ebdfb9dc2cfc`.

## Completed

- PR [#28](https://github.com/mass96-ui/CapabilityOS/pull/28) added a Docker build argument for the learner web app's `NEXT_PUBLIC_API_URL`, documented production image builds, and made CI build with an explicit API URL.
- PR CI [46837007195](https://github.com/mass96-ui/CapabilityOS/actions/runs/46837007195) and post-merge `main` CI [46837391305](https://github.com/mass96-ui/CapabilityOS/actions/runs/46837391305) passed backend tests/lint, frontend quality, database migrations, and container image builds.
- Local `pnpm --filter web build` succeeded with an explicit API URL; compiled browser chunks contained that URL. No database or scoring behavior changed.
- Existing verified-only capability intelligence from PR [#26](https://github.com/mass96-ui/CapabilityOS/pull/26) remains in `main`.

## Remaining work and blockers

- The application is **not deployed**. No production host, deployment configuration, GitHub deployment environment/secrets, or deployment records are available in this repository/session.
- Production PostgreSQL, HTTPS frontend/API URLs, and SMTP credentials are required. The API's default SMTP host is localhost, so email OTP cannot work in production until configured. Do not put credentials in the repository or chat.
- No live production database migration, registration/login, role-boundary, or learner-workflow smoke tests have been possible. CI migration and application checks pass.
- Open PRs remain #3 and Dependabot PRs #9, #10, #11, #12, #14, and #15; none were merged in this deployment pass.

## Next action

Connect an authorized production hosting project for this repository with managed PostgreSQL and SMTP configured in its secret store; then deploy the containers, apply migrations, and run public authentication/learner smoke tests.
