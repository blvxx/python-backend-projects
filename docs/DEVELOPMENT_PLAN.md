# Python Backend Projects — development plan

**Plan date:** 2026-12-20

## P0 — predictable verification
- [x] Add a root verification script that creates a temporary, project-specific virtual environment and runs each child's offline checks without sharing requirements.
- [x] Maintain separate CI workflows for each child and document their independent verification commands.
- [x] Check all .env.example files; replace credential-shaped Telegram token sample with an unambiguously non-credential placeholder and confirm no real IDs/secrets remain.
- [x] Sync root and child README verification status with the 20 December 2026 CI runs.

## P1 — backend reliability
- [x] Business Assistant: verify the generated `/v1` API contract, named Bearer scheme, required date boundaries, demo-tenant schema and read-only response shape; add positive alpha/beta isolation and negative auth/planner-boundary tests.
- [x] Support Triage: restrict diagnostic checks to the retrieved runbook allowlist; reject unknown/rephrased suggestions and force escalation.
- [x] Support Triage: constrain structured confidence, text lengths and list sizes; add boundary tests.
- [x] Support Triage: add cross-runbook retrieval fixtures, review-expiry enforcement, refusal fallback, incomplete/transport failure handling and invalid evidence escalation.
- [x] Telegram Assistant: cover PostgreSQL outbox atomicity, concurrent replay, SKIP LOCKED distribution, expired-lease reclamation, stale-worker fencing, exponential retry/dead-letter, Redis FSM isolation, backup/restore and service-backed multi-instance tests.
- [x] Harden Telegram webhook origin/path/secret configuration and add positive/negative boundary tests.
- [ ] Add shared lightweight conventions for configuration, UTC timestamps, structured errors and logging without forcing shared runtime dependencies.

## P2 — live-provider evidence
- [ ] Create opt-in, cost-bounded live evaluation instructions for LLM projects.
- [ ] Record model identifier, prompt/data version, test set, metrics and failure cases when live runs occur.
- [ ] Do not place API keys or production business data in CI or fixtures.

## P3 — deployment readiness
- [ ] For Telegram, complete a documented host-level smoke, restart, backup and restore runbook before claiming a public deployment.
- [ ] For AI services, define auth, rate limits, data retention and operational logging before exposing public endpoints.

**Definition of done:** each child can be installed and tested independently, with clear evidence and no false production claims.
