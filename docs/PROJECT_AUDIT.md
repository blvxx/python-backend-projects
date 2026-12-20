# Python Backend Projects — project audit

**Audit date:** 2026-12-20

## Current shape
An aggregator of three independent backend/AI projects: an SME business assistant case study, an AI support triage agent and a Telegram lead-capture assistant. Each child has its own code, dependency set, tests and README.

## Strengths
- The projects demonstrate different backend problem classes instead of one oversized monolith.
- Business assistant keeps deterministic routing as the default and limits the optional LLM planner to structured intent extraction. Its generated OpenAPI contract now matches the documented Bearer scheme and versioned endpoint; alpha/beta data isolation and planner-input minimisation have negative/positive tests.
- Support triage validates cited evidence, excludes unreviewed/expired runbooks, returns a structured refusal fallback and requires human approval for external/operational actions.
- Telegram assistant includes PostgreSQL/Redis, replay-safe message identity and transactional outbox design. PostgreSQL CI now verifies expired-lease reclamation, stale-worker fencing, retry backoff and dead-letter state in addition to concurrent replay and SKIP LOCKED distribution.
- Deployment and live-provider limitations are explicitly disclosed.

## Gaps and risks
1. A root verification helper now installs and tests each child in a separate temporary environment; service-backed PostgreSQL/Redis integration remains in the child-specific CI workflows.
2. Live model accuracy/latency/spend evidence is not claimed; keep that distinction.
3. Support triage originally used a deny-pattern to filter operational actions. The current allowlist now restricts checks to the exact read-only statements in retrieved runbooks, with unknown phrasing removed and escalated.
4. Telegram's current shared runtime is CI validated but not represented as a public hosted service.
5. Health endpoints, configuration and packaging patterns differ by child project; Telegram webhook URL, route and secret validation are now hardened with boundary tests.
6. Root README summaries can become stale when child project status changes.

## Priority
Keep per-project verification reliable, complete the remaining Business Assistant tenant-isolation/API contract tests, expand support-triage retrieval/refusal coverage and retain explicit hosted-deployment boundaries.
