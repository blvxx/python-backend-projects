# AGENTS.md — Python Backend Projects

## First reads
Read the root README.md, then the README and docs inside the specific child project before editing. This repository aggregates three independent applications/case studies; it does not have one shared runtime or one universal dependency set.

## Child projects
- ai-business-assistant-product/: business-analysis artifacts plus a FastAPI prototype. Deterministic intent routing is the default; optional LLM planning is read-only and has no tools.
- ai-support-triage-agent/: retrieval-grounded LLM triage with strict structured output, evidence validation and mandatory human review.
- telegram-business-assistant/: aiogram bot with PostgreSQL/Redis shared runtime, durable notification outbox and a local SQLite fallback.

## Rules
- Work inside one child project unless a cross-project change is explicitly requested.
- Install dependencies from that child's requirements/pyproject; do not create a root venv/requirements file that mixes dependencies.
- Keep demo/customer data synthetic. Never add bot tokens, OpenAI keys, real Telegram IDs, customer enquiries or bank records.
- LLM input is untrusted. Preserve evidence allowlists, strict schemas, prompt-injection handling and human approval.
- Support-triage diagnostic checks must be allow-listed against the exact retrieved runbook checks; regex-only dangerous-word filters are not a sufficient read-only guarantee.
- The business assistant must execute only allow-listed read-only skills; an LLM plan cannot directly access data or perform writes.
- Telegram message processing must preserve idempotency, transactional outbox semantics, access checks and at-least-once delivery documentation.
- Do not claim a live hosted deployment or live model accuracy unless it was actually run and recorded.
- Any external provider call or deployment requires explicit scope and credentials handling review.

## Testing
Follow commands in the selected child project's README and the relevant workflow under .github/workflows/. Use offline/fake-provider tests by default; live API evaluations must be explicit, bounded and documented.

From the repository root, `python scripts/verify_projects.py --project all` creates a temporary virtual environment for each child and runs its offline checks without merging dependency sets. Use `--project business`, `--project triage` or `--project telegram` to verify one child. The script removes live API credentials and PostgreSQL/Redis service URLs from test subprocesses; service-backed integration tests remain the responsibility of the child-specific GitHub Actions workflows.
