# Python Backend Projects — project audit

**Audit date:** 2026-12-18

## Current shape
An aggregator of three independent backend/AI projects: an SME business assistant case study, an AI support triage agent and a Telegram lead-capture assistant. Each child has its own code, dependency set, tests and README.

## Strengths
- The projects demonstrate different backend problem classes instead of one oversized monolith.
- Business assistant keeps deterministic routing as the default and limits the optional LLM planner to structured intent extraction.
- Support triage validates cited evidence and requires human approval for external/operational actions.
- Telegram assistant includes PostgreSQL/Redis, replay-safe message identity and transactional outbox design.
- Deployment and live-provider limitations are explicitly disclosed.

## Gaps and risks
1. There is no single root command that guarantees all child projects are installed and tested independently.
2. Live model accuracy/latency/spend evidence is not claimed; keep that distinction.
3. Support triage originally used a deny-pattern to filter operational actions. The current allowlist now restricts checks to the exact read-only statements in retrieved runbooks, with unknown phrasing removed and escalated.
4. Telegram's current shared runtime is CI validated but not represented as a public hosted service.
5. Health endpoints, configuration and packaging patterns differ by child project; Telegram webhook URL, route and secret validation are now hardened with boundary tests.
6. Root README summaries can become stale when child project status changes.

## Priority
Add a reliable per-project verification matrix, keep safety boundaries intact and only then consider a shared development script or reusable component.
