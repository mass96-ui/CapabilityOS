# CapabilityOS — Four AI Systems Implementation Brief

> Scope: implement the four AI systems below. The Capability Digital Twin is explicitly OUT OF SCOPE.
> Target: production-ready, evidence-first AI engineering platform.
> Base: current `main`; do not merge historical branches or overwrite existing working services.

## Mission

Build four cooperating AI capabilities as modular backend subsystems:

1. Evidence Intelligence Engine
2. AI Engineering Performance Evaluator
3. Adaptive Engineering Journey
4. AI-powered Industry Matching

These are not four disconnected chatbots. They form a controlled pipeline:

```text
Authoritative Evidence
      ↓
Evidence Intelligence (classify, assess quality, expose gaps)
      ↓
Human-approved / trusted evidence
      ↓
Existing capability measurement + proficiency policy
      ↓
Performance evaluation (rubric-based, explainable)
      ↓
Adaptive journey recommendations
      ↓
Industry/project matching
```

The existing domain pipeline remains authoritative:
`Attempt → Response → Evidence → Measurement → Scoring Policy → Estimate → UserCapability → ScoreHistory`.

## Mandatory architecture and safety rules

- First inspect the actual current `main` code, models, schemas, repositories, services, API router registration, tests, Alembic graph, and authorization dependencies. Do not rely on old project reports or assume paths.
- Reuse existing `AssessmentEvidence`, project/requirement models, `EngineeringPassportService`, `CapabilityScoringService`, `CapabilityEvaluationService`, and `ProficiencyPolicy` where applicable. Confirm exact APIs before coding.
- Do not duplicate or replace authoritative scoring, proficiency policy, capability persistence, evidence storage, or passport logic.
- AI output is advisory/untrusted by default. It must never directly set `UserCapability.verified`, modify scores, create authoritative evidence, or write score history.
- Evidence generated or interpreted by AI must be stored separately as a proposal/analysis until an authorized human explicitly accepts it through an auditable action. Preserve source IDs, evaluator/provider, model/version, prompt/policy version, timestamps, confidence, and rationale where persistence is justified.
- Enforce tenant/user ownership and role authorization on every endpoint. Learners can access only their own private records. Manager/admin access must follow existing dependencies and scope rules. Never trust a user_id supplied by the client when the current principal can determine it.
- Validate all model outputs with strict Pydantic schemas; reject malformed, out-of-range, unsupported, or ungrounded claims. Treat uploaded text, code, project descriptions, and retrieved content as untrusted input; defend against prompt injection and data exfiltration.
- No secrets, API keys, prompts containing private data, or raw sensitive content in logs.
- No new ML/vector database/LangChain/LangGraph/MCP dependencies in this phase. Do not add a provider SDK unless justified and approved by existing configuration patterns. Define a provider-neutral interface and deterministic test fake; the platform must still start and test without an external LLM key.
- No new migration until the current migration graph and actual schema are inspected. Prefer existing tables/read models where sufficient. Any required migration must be additive, reversible where practical, SQLite + PostgreSQL compatible, and tested from a fresh database and an existing database containing data.
- Keep modules small, explicit, typed, async-compatible with the existing FastAPI/SQLAlchemy patterns. No giant service, no speculative microservices, no duplicated repository abstractions.
- Do not modify protected User, Capability, UserCapability, Assessment, or authoritative scoring behavior without a separate explicit justification and tests.
- Do not implement the Digital Twin or Phase 2 of it.

## System 1 — Evidence Intelligence Engine

Purpose: help the platform understand the strength and coverage of evidence without pretending that an AI opinion is verified truth.

Minimum behavior:
- Read authorized evidence and linked source metadata.
- Classify evidence source/type and map it to existing capability IDs only when supported by the repository's capability catalogue.
- Produce structured analysis: relevance, completeness, specificity, recency, provenance, confidence, contradictions, missing proof, and concise rationale.
- Cite exact source/evidence IDs for every claim; never invent evidence or capability IDs.
- Identify duplicate, stale, contradictory, low-quality, or insufficient evidence.
- Separate observed facts from inferred conclusions.
- Return an advisory result with explicit limitations and human-review state.
- Never alter the source evidence or authoritative capability score.
- Add unit and integration tests for ownership isolation, malformed AI output, prompt injection, unsupported capability IDs, duplicates, empty evidence, and deterministic fallback.

## System 2 — AI Engineering Performance Evaluator

Purpose: evaluate practical engineering work consistently against explicit rubrics, not generic LLM opinions.

Minimum behavior:
- Accept a task/project submission plus an authorized, versioned rubric and relevant evidence references.
- Evaluate only criteria supported by supplied artifacts; distinguish observed facts, deductions, and unknowns.
- Return criterion-level scores, evidence citations, rationale, confidence, risks, and actionable feedback.
- Support dimensions such as correctness, problem solving, code quality, testing, reliability, security, documentation, and collaboration only when present in the rubric.
- Flag missing artifacts and abstain rather than hallucinate.
- Store AI evaluation as provisional/advisory; require human acceptance before it can become authoritative performance evidence.
- Keep rubric version and evaluator/model metadata for reproducibility.
- Test scoring bounds, missing evidence, prompt injection, deterministic output validation, authorization, and the human-approval boundary.

## System 3 — Adaptive Engineering Journey

Purpose: recommend the next best engineering action using verified capability state and evidence gaps.

Minimum behavior:
- Read the existing Engineering Passport/capability state and accepted evidence; do not calculate a competing score.
- Identify gaps against explicit target roles, project requirements, or capability goals.
- Recommend a small prioritized sequence of missions, assessments, tasks, or projects using resources that actually exist in the platform. Do not invent unavailable content.
- Explain why each recommendation is relevant, what evidence would demonstrate progress, expected difficulty, prerequisites, and a measurable completion condition.
- Respect learner preferences only when already represented in trusted profile data; do not infer sensitive traits.
- Avoid loops and repetitive recommendations; track recommendation status only if persistence is necessary.
- Recommendations must be advisory and must not unlock restricted projects or assessments automatically. Existing authorization/unlock policy remains authoritative.
- Test empty profiles, no available content, prerequisite gaps, stale evidence, repeated recommendations, ownership, and deterministic fallback.

## System 4 — AI-powered Industry Matching

Purpose: recommend suitable real project/opportunity candidates based on verified capability evidence and explicit requirements.

Minimum behavior:
- Read existing project/opportunity records and their explicit required capabilities, minimum proficiency, importance, and required/optional flags.
- Compare requirements with authoritative Engineering Passport/capability state. Treat unverified or AI-proposed evidence as lower-trust or exclude it according to a documented policy.
- Return explainable fit by requirement: satisfied, partial, missing, evidence freshness, confidence, and exact supporting source IDs.
- Explain strengths, gaps, and what evidence would improve fit.
- Never claim a person is qualified when mandatory requirements are missing; never fabricate roles, companies, projects, vacancies, or hiring outcomes.
- Do not automatically assign teams, expose private learner data to companies, or make employment decisions. Matching is recommendation-only and must respect consent and manager approval.
- Add ranking determinism, tie-breaking, privacy/consent, mandatory requirement, missing data, and authorization tests.

## Delivery plan — one vertical slice at a time

### Step 0: Repository reconnaissance (required before implementation)
- Produce a short report of the actual current main architecture, relevant existing code, auth dependencies, project/requirement models, migration heads, test commands, and gaps.
- Search for any existing partial implementations of these four systems and reuse or reconcile them; do not duplicate.
- Confirm whether the reported Digital Twin work exists in main; leave it untouched regardless.
- Do not change code in this step.

### Step 1: Shared AI foundation + Evidence Intelligence Engine
- Introduce only the smallest provider-neutral interface and strict output schemas needed.
- Implement the Evidence Intelligence vertical slice, tests, API, and authorization.
- No real external provider required; use deterministic fake in tests and safe unavailable-provider behavior in runtime.

### Step 2: AI Engineering Performance Evaluator
- Build on the shared interface and evidence-reference contract.
- Add rubric-based evaluation and human acceptance boundary.

### Step 3: Adaptive Engineering Journey
- Consume authoritative passport/capability state and available platform activities.
- Add explainable recommendations without changing unlock policy.

### Step 4: Industry Matching
- Consume existing project requirements and authoritative capability state.
- Add privacy-safe, explainable, recommendation-only ranking.

Each step must be a separate focused PR from up-to-date `main` (or a reviewed integration base), with no unrelated dependency, CI, migration, or frontend refactor bundled in.

## Required verification for every step

- Focused unit tests and API integration tests.
- Full backend test suite.
- Ruff/lint and type checks configured by the repository.
- Import/startup check with no external AI credentials.
- SQLite tests and PostgreSQL migration tests if schema changes.
- Authorization tests for anonymous, learner self, learner cross-user, manager, admin, and unauthorized roles as applicable.
- `git diff --check`; verify no secrets or sensitive payloads.
- CI must pass on the PR head. Report exact commands and results; never claim tests were run if they were not.
- Include changed files, migration impact, security review, known limitations, and rollback notes in the PR description.

## Definition of done

A system is not complete merely because its classes or endpoints exist. It must be wired into the real application, authorized, tested end-to-end with realistic records, observable without leaking private data, documented, and usable without a paid/external LLM key in test mode.

At completion, update `PROJECT_PROGRESS.md` with evidence-backed status. Do not mark planned work complete based only on code presence.

## First coding-agent instruction

Start with Step 0 reconnaissance and return the report. Then implement Step 1 only. Do not attempt all four systems in one large change. Open a draft PR for Step 1, run all available checks, fix failures caused by the change, and stop before merging. Do not touch `main` directly.
