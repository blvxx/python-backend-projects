# AI Support Triage Agent

A retrieval-grounded LLM workflow for first-pass L2 support triage. It retrieves relevant internal runbook snippets, asks an LLM to produce a strict structured diagnosis, validates source references, removes state-changing suggestions and hands the result to a human for approval.

**This is an independently developed engineering prototype.** The data and incidents are synthetic. The code is designed for a real OpenAI API connection, but no live API evaluation is claimed until run with an API key and model access. The [Python Backend Systems case study](https://blvxx.github.io/portfolio/case-studies.html#backend) explains the retrieval, source validation and human-review boundaries.

## Workflow

1. Accept a bounded synthetic incident report (do not include credentials or personal data).
2. Search a small, versioned runbook knowledge base using deterministic keyword retrieval.
3. Send the report as untrusted content and the retrieved documents as evidence context to the OpenAI Responses API.
4. Parse the response into a strict Pydantic schema using Structured Outputs.
5. Verify that cited evidence IDs came from the retrieved documents.
6. Remove any suggested state-changing operation and require escalation.
7. Return a triage result and customer reply draft for human review.

The agent does not restart services, alter configuration, deploy code, query private infrastructure, message customers or create tickets. This design deliberately keeps diagnosis separate from privileged operations.

## Example

Run from this directory:

    python -m venv .venv
    # Activate the virtual environment, then:
    pip install -r requirements.txt

Set the API key through your shell or a secret manager:

    export OPENAI_API_KEY="..."
    export OPENAI_MODEL="gpt-6.2-astra"

Analyse a synthetic incident:

    python -m src.cli --text "Nginx returns 502 Bad Gateway. The upstream connection is refused after a deploy."

Or pass a UTF-8 incident file:

    python -m src.cli --file examples/nginx-502.txt

The output includes severity, category, concise summary, hypotheses, read-only diagnostic checks, evidence IDs, confidence, escalation decision and a customer reply draft.

## Local HTTP API

- [HTTP API contract and usage](./docs/API_CONTRACT.md)
- [Importable Postman collection](./postman/AI-Support-Triage-Agent.postman_collection.json) — liveness, readiness, successful triage and validation cases.

The same workflow can be called over HTTP by a local integration or a QA client. Start the API from this directory after installing the requirements and configuring `OPENAI_API_KEY`:

```bash
uvicorn src.api:app --host 127.0.0.1 --port 8000
```

- `GET /health/live` checks that the HTTP process is running.
- `GET /health/ready` checks local provider configuration only; it does not call the model provider.
- `POST /v1/triage` accepts JSON with one `incident_report` field (20–8000 non-whitespace characters) and returns the same evidence-validated structured result as the CLI.
- `GET /docs` exposes the generated OpenAPI/Swagger documentation.

Example request:

```bash
curl -X POST http://127.0.0.1:8000/v1/triage \
  -H "Content-Type: application/json" \\
  -d '{"incident_report":"Nginx returns 502 Bad Gateway. The upstream connection is refused after a deploy."}'
```

Invalid input returns HTTP 422. Missing provider configuration or provider failures return a sanitised HTTP 503 response; internal provider details and incident text are not returned in API error messages. The API does not execute checks or send customer replies. It is a local integration demo, not an internet-facing deployment: add authentication, request rate limiting, TLS termination and deployment-specific privacy controls before exposing an instance beyond a trusted local environment.


## Engineering controls

- Structured Outputs with a Pydantic contract; refusal and non-completed responses are handled as errors.
- Retrieved evidence IDs are allow-listed; hallucinated citations are removed and force escalation.
- Runbooks require review metadata (`reviewed_at`, `review_interval_days`); expired, future-dated or unreviewed documents are excluded from model context and cause explicit escalation.
- Provider refusals return a structured no-diagnosis fallback; incomplete and transport failures return a sanitised provider error.
- The incident report is treated as untrusted input; prompt injection instructions inside it are explicitly ignored.
- Diagnostic checks must exactly match a read-only check in the retrieved runbooks (case and whitespace are normalized). Unknown or rephrased suggestions are removed and force escalation; the word-pattern check remains defense in depth.
- Structured results bound confidence to 0–1 and cap text/list sizes before the result is returned.
- No agent tool can execute shell commands or modify external systems.
- Logs contain a short case fingerprint and triage metadata, not the raw report or user data.
- The CLI requires an API key and never embeds credentials in the repository.

## Testing and evaluation

Run offline checks:

    ruff check src tests evals
    pytest -q

The unit tests use a fake provider and require no API key. They verify retrieval across each runbook, stale-document exclusion and review-window boundaries, invalid citation removal, escalation policy, provider refusal/incomplete/transport failure handling, rejection of unapproved or state-changing checks, normalization of approved checks, and structured-output limits. The HTTP API tests also cover liveness/readiness, strict request validation, grounded responses and sanitised provider failures without making a live model call. OpenAPI contract tests lock down the published routes, bounded request schema, response fields and documented HTTP statuses.

A separate live regression evaluator is available:

    OPENAI_API_KEY=... python -m evals.evaluate

It checks severity/category accuracy and required evidence recall against four synthetic cases. This is a small regression set, not a statistically significant model benchmark. The live evaluator is not run in ordinary CI because it requires an API key and incurs API usage.

## Limitations

- Keyword retrieval is intentionally small and transparent; a production knowledge base should use document versioning, richer retrieval and access controls.
- Model output is a proposed triage, not an authoritative root-cause determination.
- Human approval is mandatory before external communication or operational changes.
- Evaluation coverage is small; thresholds and cases should be expanded using reviewed, de-identified incidents.
- Live API latency, spend, rate limits, retention and privacy configuration must be validated in the target environment.

## Latest CI evidence — 20 December 2026

[AI Support Triage Agent CI passed on main commit `9ba4255`](https://github.com/blvxx/python-backend-projects/actions/runs/50654489294), with lint passing and 35 offline tests passing. The run covers retrieval and evidence validation, runbook freshness, refusal/provider failures, HTTP input validation, liveness/readiness and sanitised API errors. Tests use a fake provider; no live OpenAI call was made.

## Evidence status

| Evidence | Status |
|---|---|
| Responses API integration code | Implemented; live credentialed call not yet run |
| Structured result schema | Implemented |
| Retrieval and evidence validation | Unit tested |
| Prompt injection and action guardrails | Unit tested |
| Offline CI | Runs without API key |
| Live model regression | Available; requires API key |
| Production integrations / customer data | Not implemented |

