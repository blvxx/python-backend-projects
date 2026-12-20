# Python Backend Projects — development plan

**Plan date:** 2026-12-20

## P0 — predictable verification
- [x] Add a root verification script that creates a temporary, project-specific virtual environment and runs each child's offline checks without sharing requirements.
- [x] Maintain separate CI workflows for each child and document their independent verification commands.
- [ ] Check all .env.example files and ensure no real secrets or IDs are present.
- [ ] Sync root README status with each child README and latest CI evidence.

## P1 — backend reliability
- [ ] Business Assistant: add explicit API contract/version tests and tenant-isolation negative cases.
- [x] Support Triage: restrict diagnostic checks to the retrieved runbook allowlist; reject unknown/rephrased suggestions and force escalation.
- [x] Support Triage: constrain structured confidence, text lengths and list sizes; add boundary tests.
- [ ] Support Triage: expand retrieval fixtures, stale-document handling, refusal cases and invalid evidence references.
- [ ] Telegram Assistant: retain database-backed retry, dead-letter, outbox, backup/restore and multi-instance tests.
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
