# CapabilityOS MVP Completion Status

Updated: 2026-12-01

## Completed

- Learner assessment evidence workflow and assessment-bank authorization are on `main` (#4).
- Frontend production dependency advisories were remediated and the Next.js 15 builds pass (#6, merged as `9d762d2`).
- CI now enforces the protected frontend/backend checks, production audit/build, immutable action pins, and Dependabot updates (#7, merged as `00978a5`).
- CI now builds both production container images. The frontend image uses a production Next.js server and non-root runtime (#16).
- Learner pages now redirect signed-out users instead of remaining on a loading spinner; API requests have timeouts and refresh-token handling is covered by focused tests (#17).
- API readiness now verifies database connectivity and reports a sanitized 503 when unavailable; JWT configuration is restricted to HS256 (#19).
- Latest `main` CI passed at `afc4448eed3ee72f3175f4275dae53b403faf9ac`, including frontend audit/build, backend tests, and both container builds.
- Focused local tests passed: 16 API health/JWT tests against disposable SQLite and 3 frontend session/API tests; Ruff passed on the changed API files.
- PR #5 was closed as superseded; its useful dependency and CI changes are included in #6 and #7.

## Remaining

- PR #3 is open but cannot be safely merged as-is: it conflicts with current `main` and rewrites the baseline migration. Its migration changes need fresh- and existing-database validation before any extraction.
- Authenticated browser/API end-to-end behavior and live PostgreSQL migration upgrades remain unverified.
- PR #8 was closed after its Python 3.15 API image failed to build: pinned `httptools` and `pydantic-core` required native compilation. Current Python 3.12 API image builds successfully.

## Blockers

- Docker is unavailable locally; GitHub Actions successfully builds the images.
- No live PostgreSQL instance is available for existing-database migration validation.

## Relevant PRs and commits

- #4: merged learner evidence workflow and assessment-bank authorization.
- #6: merged dependency remediation, `9d762d2a898c30e2ea98282e2c10c15cc1aba51a`.
- #7: merged CI/supply-chain hardening.
- #16: merged production container builds and frontend Dockerfile fix, `24103594f7295876b39c409a30b7b3007280822b`.
- #17: merged learner session/loading fixes.
- #19: merged database readiness and JWT configuration safeguards; current `main`, `afc4448eed3ee72f3175f4275dae53b403faf9ac`.
- #3: open, stale/dirty against current `main`; migration safety unresolved.
- #5: closed as superseded by #6 and #7.
- #8: closed without merge after Python 3.15 API image build failure.

## Next action

Validate the authenticated learner assessment journey end-to-end, then extract only compatible non-migration hardening from PR #3. Keep its baseline migration changes blocked until both fresh- and existing-PostgreSQL paths can be tested.
