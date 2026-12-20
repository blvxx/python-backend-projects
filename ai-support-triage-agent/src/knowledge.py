"""Small local runbook retriever with review-expiry enforcement."""

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path


@dataclass(frozen=True, slots=True)
class KnowledgeDocument:
    source_id: str
    title: str
    product: str
    keywords: tuple[str, ...]
    facts: tuple[str, ...]
    read_only_checks: tuple[str, ...]
    escalation_notes: tuple[str, ...]
    reviewed_at: date | None = None
    review_interval_days: int = 180


def _tokens(value: str) -> set[str]:
    return {
        token.lower()
        for token in re.findall(r"[a-zA-Z0-9_./:-]{2,}", value)
        if token.lower() not in {"the", "and", "for", "with", "from", "this", "that"}
    }


class KnowledgeBase:
    """Read-only keyword retriever. Unreviewed/expired runbooks are never evidence."""

    def __init__(
        self,
        documents: list[KnowledgeDocument],
        *,
        as_of: date | None = None,
    ) -> None:
        source_ids = [document.source_id for document in documents]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("Runbook source_id values must be unique")
        self._documents = documents
        self._by_id = {document.source_id: document for document in documents}
        self._as_of = as_of or datetime.now(timezone.utc).date()

    @classmethod
    def from_json(cls, path: str | Path) -> "KnowledgeBase":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("Runbook knowledge base must be a JSON array")
        documents: list[KnowledgeDocument] = []
        for item in payload:
            reviewed_value = item.get("reviewed_at")
            try:
                reviewed_at = date.fromisoformat(reviewed_value) if reviewed_value else None
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid reviewed_at for runbook {item.get('source_id', '<unknown>')}"
                ) from exc
            interval = item.get("review_interval_days", 180)
            if (
                isinstance(interval, bool)
                or not isinstance(interval, int)
                or not 1 <= interval <= 365
            ):
                raise ValueError(
                    f"review_interval_days for {item.get('source_id', '<unknown>')} must be 1..365"
                )
            documents.append(
                KnowledgeDocument(
                    source_id=item["source_id"],
                    title=item["title"],
                    product=item["product"],
                    keywords=tuple(item["keywords"]),
                    facts=tuple(item["facts"]),
                    read_only_checks=tuple(item["read_only_checks"]),
                    escalation_notes=tuple(item["escalation_notes"]),
                    reviewed_at=reviewed_at,
                    review_interval_days=interval,
                )
            )
        return cls(documents)

    def is_current(self, document: KnowledgeDocument) -> bool:
        if document.reviewed_at is None or document.review_interval_days < 1:
            return False
        age_days = (self._as_of - document.reviewed_at).days
        return 0 <= age_days <= document.review_interval_days

    @staticmethod
    def _score(query_tokens: set[str], document: KnowledgeDocument) -> int:
        indexed = _tokens(
            " ".join(
                (document.title, document.product, *document.keywords, *document.facts)
            )
        )
        return len(query_tokens & indexed)

    def _search(
        self,
        query: str,
        *,
        limit: int,
        include_current: bool,
    ) -> list[KnowledgeDocument]:
        query_tokens = _tokens(query)
        scored: list[tuple[int, str, KnowledgeDocument]] = []
        for document in self._documents:
            if self.is_current(document) != include_current:
                continue
            score = self._score(query_tokens, document)
            if score >= 2:
                scored.append((score, document.source_id, document))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [item[2] for item in scored[: max(1, min(limit, 8))]]

    def search(self, query: str, *, limit: int = 4) -> list[KnowledgeDocument]:
        """Return only current runbooks; expired evidence is never sent to the model."""
        return self._search(query, limit=limit, include_current=True)

    def search_stale(self, query: str, *, limit: int = 8) -> list[KnowledgeDocument]:
        """Find matching expired/unreviewed docs for a safe escalation explanation."""
        return self._search(query, limit=limit, include_current=False)

    def get(self, source_id: str) -> KnowledgeDocument | None:
        document = self._by_id.get(source_id)
        return document if document and self.is_current(document) else None
