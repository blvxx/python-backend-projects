# Copilot Instructions — Python Backend Projects

Read AGENTS.md and the selected child project's README, docs, pyproject/requirements, tests and workflow before editing. This repository aggregates independent services; do not create a shared root runtime or install every child dependency together.

## Architecture and safety
- Keep the selected child project isolated and make only scoped cross-project changes.
- Use synthetic invoices, tenants, Telegram IDs and runbook evidence.
- AI Support Triage: preserve retrieved-evidence allowlists, structured output validation and mandatory human approval. A generated answer or suggested action is not execution authority.
- SME AI Business Assistant: deterministic routing is the default; optional LLM intent planning has no tools and cannot access business records. The backend independently enforces read-only skills and tenant scope.
- Telegram Business Assistant: preserve access checks, idempotent event handling, transactional outbox and documented delivery semantics.
- Do not claim live deployment, live model accuracy or production adoption without recorded evidence.
- Secrets belong in local environment/configuration, never source, fixtures or logs.

## Verification
Use the tests and commands from the selected child README and its CI workflow. Prefer fake/offline provider tests; live API evaluations must be explicit, bounded and opt-in.
