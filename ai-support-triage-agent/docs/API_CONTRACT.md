# Local API contract

This document describes the local FastAPI adapter exposed by `src.api:app`. The API is an integration surface for the retrieval-grounded support triage prototype; it is not an internet-facing production service.

## Start the service

From `ai-support-triage-agent/`:

```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
export OPENAI_API_KEY="..."       # PowerShell: $env:OPENAI_API_KEY="..."
uvicorn src.api:app --host 127.0.0.1 --port 8000
```

The service binds to loopback by default. Keep the API key in the server process environment or a secret manager; never put it in the Postman collection, request body, source files or logs.

## Endpoints

| Method | Path | Purpose | Provider call |
|---|---|---|---|
| GET | `/health/live` | Confirms that the HTTP process responds | No |
| GET | `/health/ready` | Confirms that a provider is configured locally | No |
| POST | `/v1/triage` | Retrieves runbook evidence and returns a structured triage proposal | Yes, for valid input |
| GET | `/docs` | Interactive OpenAPI documentation | No |
| GET | `/openapi.json` | Machine-readable API contract | No |

Readiness is a configuration check, not a remote dependency probe. It does not prove that the configured key is valid, that the provider is reachable or that a model request will succeed.

## Request

`POST /v1/triage` accepts only this JSON shape:

```json
{
  "incident_report": "Nginx returns 502 Bad Gateway. The upstream connection is refused after a recent deploy."
}
```

The `incident_report` field is required, trimmed before processing, and must contain 20–8000 non-whitespace characters. Additional fields are rejected. Do not send credentials, tokens, customer personal data or production secrets.

## Successful response

HTTP 200 returns the `SupportTriageResult` schema:

| Field | Type | Meaning |
|---|---|---|
| `severity` | enum | low / medium / high / critical |
| `category` | enum | availability / performance / database / network / deployment / security / unknown |
| `summary` | string | Bounded incident summary |
| `root_cause_hypotheses` | string[] | Hypotheses, not confirmed root causes |
| `read_only_checks` | string[] | Only exact checks allow-listed by the retrieved runbooks |
| `customer_reply_draft` | string | Draft for a human to review; not sent |
| `escalation_required` | boolean | Whether human escalation is mandatory |
| `confidence` | number | Value from 0.0 to 1.0 |
| `evidence_ids` | string[] | Retrieved runbook IDs retained by source validation |

No operational action is executed. A returned check is a suggestion, not evidence that the check was performed.

## Errors

| Status | Meaning |
|---|---|
| 422 | Invalid, too-short, too-long or unexpected request fields |
| 503 | Provider is not configured or automated triage is temporarily unavailable |

Provider details and incident text are not returned in 503 responses. A provider failure is not converted into a diagnosis.

## Manual verification with Postman

Import [`postman/AI-Support-Triage-Agent.postman_collection.json`](../postman/AI-Support-Triage-Agent.postman_collection.json) into Postman. Set `baseUrl` to the local service address.

Run liveness and validation checks independently. Readiness expects the API process to have `OPENAI_API_KEY` configured. The valid triage request calls the configured model provider and may incur API usage; run it deliberately, not as part of a collection-wide automatic loop.

## Automated contract checks

The offline pytest suite inspects the generated OpenAPI schema and verifies the required routes, strict bounded request model, response fields and documented failure statuses:

```bash
ruff check src tests evals
pytest -q
```

These checks do not contact the OpenAI API.

## Deployment boundary

The demo currently has no authentication, tenant isolation, rate limiting, quota enforcement or production request-retention policy. Do not expose it to the public internet or connect it to privileged operational tools without a separate security design and review.
