# Contributing

This repository contains independent backend projects and analysis cases. Work on one child project at a time.

1. Read AGENTS.md, the root README and the selected child project's README/docs.
2. Install dependencies only from the selected child project; do not merge unrelated requirements.
3. Add deterministic tests for API behavior, state transitions, permissions and failure paths.
4. Use synthetic tenant, invoice, customer and Telegram data only.
5. Keep AI output constrained by explicit schemas, evidence validation and human approval.
6. Preserve Telegram idempotency, access checks and transactional outbox behavior.
7. Update documentation and test evidence only after the relevant project checks pass.
8. Never commit tokens, real Telegram IDs, customer records, databases or local environment files.
