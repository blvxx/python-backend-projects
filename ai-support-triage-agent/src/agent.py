"""Orchestrator for retrieval-grounded and human-reviewed support triage."""

import hashlib
import logging
import re

from src.knowledge import KnowledgeBase
from src.provider import AgentRefusal, TriageProvider
from src.schemas import Category, Severity, SupportTriageResult

logger = logging.getLogger(__name__)

_STATE_CHANGING_PATTERN = re.compile(
    r"\b(restart|reboot|shutdown|stop service|delete|drop table|truncate|rm\s+-|"
    r"kill\s+-|chmod|chown|kubectl\s+delete|docker\s+rm|terraform\s+apply|"
    r"deploy|apply\s+-f|rotate credentials)\b",
    flags=re.IGNORECASE,
)


class InvalidIncidentReport(ValueError):
    """Incident report is outside the accepted input contract."""


class CaseTriageAgent:
    def __init__(
        self,
        knowledge_base: KnowledgeBase,
        provider: TriageProvider,
        *,
        retrieval_limit: int = 4,
    ) -> None:
        self._knowledge_base = knowledge_base
        self._provider = provider
        self._retrieval_limit = max(1, min(retrieval_limit, 8))

    async def triage(self, incident_report: str) -> SupportTriageResult:
        report = incident_report.strip()
        if len(report) < 20 or len(report) > 8000:
            raise InvalidIncidentReport(
                "Incident report must contain between 20 and 8000 characters"
            )

        stale_documents = self._knowledge_base.search_stale(report, limit=self._retrieval_limit)
        documents = self._knowledge_base.search(report, limit=self._retrieval_limit)
        context = "\n\n".join(
            (
                f"SOURCE_ID: {document.source_id}\n"
                f"TITLE: {document.title}\n"
                f"PRODUCT: {document.product}\n"
                f"FACTS:\n- " + "\n- ".join(document.facts)
                + "\nREAD-ONLY CHECKS:\n- "
                + "\n- ".join(document.read_only_checks)
                + "\nESCALATION NOTES:\n- "
                + "\n- ".join(document.escalation_notes)
            )
            for document in documents
        )
        try:
            result = await self._provider.analyze(
                incident_report=report,
                retrieved_context=context or "No current matching runbook evidence was found.",
            )
        except AgentRefusal:
            # A refusal is not a diagnosis. Return a bounded, structured fallback
            # that makes the human-review requirement explicit.
            result = SupportTriageResult(
                severity=Severity.MEDIUM,
                category=Category.UNKNOWN,
                summary="The model refused to analyse this incident. No diagnosis was produced.",
                root_cause_hypotheses=[],
                read_only_checks=[],
                customer_reply_draft=(
                    "Automated triage could not be completed. A support engineer should review this incident."
                ),
                escalation_required=True,
                confidence=0.0,
                evidence_ids=[],
            )

        allowed_ids = {document.source_id for document in documents}
        invalid_ids = set(result.evidence_ids) - allowed_ids
        result.evidence_ids = [
            source_id for source_id in result.evidence_ids if source_id in allowed_ids
        ]

        # A regex can catch known dangerous verbs, but it cannot prove that a
        # newly phrased model suggestion is read-only. Only exact checks from
        # the retrieved, locally maintained runbooks are allowed through.
        allowed_checks = {
            " ".join(check.split()).casefold(): check
            for document in documents
            for check in document.read_only_checks
        }
        accepted_checks: list[str] = []
        removed_check_count = 0
        for check in result.read_only_checks:
            canonical_check = allowed_checks.get(" ".join(check.split()).casefold())
            if (
                canonical_check is None
                or _STATE_CHANGING_PATTERN.search(canonical_check)
            ):
                removed_check_count += 1
                continue
            if canonical_check not in accepted_checks:
                accepted_checks.append(canonical_check)
        result.read_only_checks = accepted_checks
        if removed_check_count:
            result.escalation_required = True

        if stale_documents:
            result.summary = (
                "Matching runbook material is stale or unreviewed and was excluded. "
                "No current evidence-backed diagnosis was confirmed."
            )
            result.customer_reply_draft = (
                "The available runbook guidance needs review before we can provide a reliable diagnosis. "
                "A support engineer should review this incident."
            )
            result.escalation_required = True

        if not documents:
            if not stale_documents:
                result.summary = (
                    "No current matching runbook evidence was found. "
                    "No evidence-backed diagnosis was confirmed."
                )
            result.root_cause_hypotheses = []
            result.read_only_checks = []
            result.escalation_required = True

        if (
            not documents
            or not result.evidence_ids
            or invalid_ids
            or result.confidence < 0.65
            or result.severity == Severity.CRITICAL
        ):
            result.escalation_required = True

        case_fingerprint = hashlib.sha256(report.encode("utf-8")).hexdigest()[:12]
        logger.info(
            "Support triage completed",
            extra={
                "case_fingerprint": case_fingerprint,
                "severity": result.severity.value,
                "category": result.category.value,
                "confidence": result.confidence,
                "evidence_count": len(result.evidence_ids),
                "removed_check_count": removed_check_count,
                "escalation_required": result.escalation_required,
            },
        )
        return result
