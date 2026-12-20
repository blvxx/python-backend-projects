# Python Backend Projects — FastAPI, Integrations & Automation

> **Engineering context:** part of the [blvxx Independent Engineering lab](https://blvxx.github.io/portfolio/). This repository explores Python backend APIs, integrations, data persistence, automation and testable service behavior.


**Python · Backend APIs · Integrations · Automation**

This repository contains independently developed Python backend tools and integrations, focused on REST APIs, asynchronous workflows, data persistence, automation, reliability and testable service behavior. The [Python Backend Systems case study](https://blvxx.github.io/portfolio/case-studies.html#backend) connects the Telegram Assistant and AI Support Triage prototypes with their implementation and verification boundaries.

<!-- PROFILE_CARD_START -->
<!-- Approved original 400x400 visual card. Add at assets/profile-card.webp without cropping or resizing. -->
<!-- PROFILE_CARD_END -->

> **Supporting product-analysis case:** the [SME AI Business Assistant — Business Analysis Case Study](./ai-business-assistant-product) contains a complete set of product-analysis artefacts alongside the deterministic FastAPI prototype. It contains the business context, BRD/FRD, AS-IS / TO-BE flows, user stories, acceptance criteria, AI safety policy, requirements traceability, evaluation plan, backlog and API contract. The companion FastAPI demo uses deterministic routing and synthetic invoice data.


[GitHub profile](https://github.com/blvxx) · [Email](mailto:blvx8x@gmail.com) · [Telegram](https://t.me/blvlxx)

## Technical stack

- **Language and runtime:** Python, async programming.
- **Backend and APIs:** FastAPI, REST, HTTP, webhooks, request validation and structured responses.
- **Data:** PostgreSQL, SQL, Redis, data validation and persistence.
- **Bots and integrations:** aiogram, Telegram Bot API, external API integrations.
- **Engineering:** Docker, Docker Compose, Git, GitHub Actions, pytest, logging and error handling.
- **AI-assisted workflows:** retrieval from internal runbooks, structured triage, citation validation and human approval boundaries.

## AI product analysis case

### SME AI Business Assistant — Business Analyst case study

[Open project](./ai-business-assistant-product)

End-to-end product analysis for a fictional SME assistant: business context, BRD/FRD, user stories, acceptance criteria, AS-IS/TO-BE, dialogue scenarios, AI guardrails, requirements traceability, evaluation plan and prioritised backlog. Includes a deterministic FastAPI prototype with synthetic tenant-scoped invoice data.

The prototype uses deterministic intent routing by default and also includes an optional OpenAI Responses API intent planner. The model only classifies intent and extracts explicitly stated dates; it has no tools and cannot access business records. The backend independently blocks write requests and executes only allow-listed read-only skills. The integration is implemented in code, but a live credentialed model call and model-accuracy evaluation are not claimed as completed.

## Selected projects

The source projects are included in this repository with their code, configuration, tests and engineering documentation. Cross-disciplinary QA/integration examples remain linked from the dedicated QA portfolio.

### 1. Telegram Business Assistant

[Open source project](./telegram-business-assistant)

An asynchronous Telegram workflow built with Python and aiogram, PostgreSQL and Redis.

Engineering topics:
- Async message and callback handling.
- Persistent data and conversation state.
- Idempotency and safe processing of repeated events.
- Transactional outbox pattern for reliable notification workflows.
- Integration tests and operational checks.

[Successful CI run](https://github.com/blvxx/python-backend-projects/actions/workflows/telegram-business-assistant.yml)

### 2. AI Support Triage Agent

[Open source project](./ai-support-triage-agent)

A prototype for structured support triage with runbook retrieval and controlled AI assistance.

Engineering topics:
- Retrieval of relevant operational documentation.
- Structured triage output.
- Citation validation and unsupported-answer checks.
- Human approval boundaries for actions with operational impact.
- Evaluation and failure-case thinking.

### 3. FinTech QA Platform — Backend and Integration

[Open source project](https://github.com/blvxx/qa-engineering-labs/tree/main/fintech-qa-platform)

A fictional Payment/Ledger service environment using FastAPI, PostgreSQL and Docker Compose.

Engineering topics:
- Service boundaries and HTTP integration.
- Payment and ledger state transitions.
- Idempotent retries and transaction invariants.
- Database-backed integration checks.
- Prometheus/Grafana observability and controlled dependency recovery.

[Successful CI run](https://github.com/blvxx/qa-engineering-labs/actions/workflows/fintech-qa-platform.yml)

### 4. Python API Automation

[Open source project](https://github.com/blvxx/qa-engineering-labs/tree/main/api-automation)

Reusable Python HTTP client and pytest suite covering REST methods, schemas, negative cases, pagination, timeouts and safe retry behavior.

[Successful CI run — 40 deterministic tests; 27 optional live checks](https://github.com/blvxx/qa-engineering-labs/actions/workflows/api-automation.yml)

## Engineering approach

1. Clarify the use case, inputs, outputs and failure conditions.
2. Define API contracts and data ownership.
3. Keep business rules and integration boundaries explicit.
4. Validate inputs and handle external-service failures.
5. Make repeated events and retries safe where required.
6. Add tests for normal behavior, edge cases and failure paths.
7. Package repeatable environments and automate checks in CI.
8. Document setup, configuration, limitations and operational behavior.

## Business-oriented problem solving

I focus on small systems that remove repetitive work and improve operational reliability:

- Telegram-based workflows for receiving and routing business requests.
- Internal assistants that search runbooks and prepare structured support triage.
- API integrations that normalise data between services.
- Excel/CSV order validation as a potential wholesale automation workflow.

The commercial casebook describes problem statements, solution boundaries and validation metrics: [QA & Commercial Problem-Solving Casebook](https://github.com/blvxx/qa-engineering-labs/blob/main/qa-commercial-casebook.md).

These are independent projects and solution concepts. I do not present them as paid production deployments or claim customer revenue/savings without measured evidence.

## Running and verification

Each child project keeps its own dependencies and workflow. To verify all three projects from the repository root without creating a shared environment:

```bash
python scripts/verify_projects.py --project all
```

To run one child only:

```bash
python scripts/verify_projects.py --project business
python scripts/verify_projects.py --project triage
python scripts/verify_projects.py --project telegram
```

The helper creates a temporary virtual environment per child, installs only that child's requirements, runs its offline lint/compile/test checks, then removes the environments. API keys, bot credentials, PostgreSQL/Redis URLs and other live-service environment variables are stripped from test subprocesses. PostgreSQL/Redis-backed integration tests therefore remain covered by their dedicated GitHub Actions services; this local root command is an offline verification, not a hosted-service test.

Each source project contains its own dependencies and setup instructions. Start with the linked README before running a service. CI links above show the checks that have actually completed successfully; a passing workflow does not imply a public production deployment.

## Latest verification — 20 December 2026

All four workflows below completed successfully on the current public `main` commit `13fceaf`:

| Workflow | Result | Evidence |
|---|---|---|
| SME AI Business Assistant | Passed | [Run 50649998463](https://github.com/blvxx/python-backend-projects/actions/runs/50649998463) |
| AI Support Triage Agent | Passed — 28 tests | [Run 50649998673](https://github.com/blvxx/python-backend-projects/actions/runs/50649998673) |
| Telegram Business Assistant | Passed | [Run 50649998520](https://github.com/blvxx/python-backend-projects/actions/runs/50649998520) |
| Root isolated verification | Passed — 3/3 child projects | [Run 50649998504](https://github.com/blvxx/python-backend-projects/actions/runs/50649998504) |

Telegram's service-backed workflow includes PostgreSQL/Redis integration, PostgreSQL backup/restore to a disposable database, Prometheus configuration/rule validation, and Docker image build. The root command uses offline child environments; service-backed checks remain in the dedicated workflows. A green CI run does not mean any child is deployed as a public production service.

## Scope and transparency

This repository contains the dedicated Backend project sources and documentation. FinTech QA Platform and API Automation are linked from the QA portfolio because those examples are presented there as quality-engineering case studies. Some targets are prototypes or synthetic environments, not production customer systems.

---

**Artem Kalinin** · [GitHub](https://github.com/blvxx)
