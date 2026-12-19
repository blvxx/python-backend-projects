# Security Policy

Report suspected vulnerabilities privately through GitHub's security reporting feature when enabled. Do not publish API keys, bot tokens, cookies, personal data or production logs in public issues.

Project-specific boundaries:
- AI Support Triage must retrieve evidence from approved runbooks and must not perform unapproved operational actions.
- SME AI Business Assistant uses synthetic tenant-scoped data and read-only allow-listed skills. An LLM plan cannot directly access records or perform writes.
- Telegram Business Assistant must preserve authorization, idempotency, transactional outbox and bounded retry behavior.
- Do not use real customer invoices, Telegram account identifiers or business records in fixtures or screenshots.
