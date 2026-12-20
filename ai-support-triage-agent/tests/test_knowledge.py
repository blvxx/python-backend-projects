from datetime import date
import json

import pytest

from src.knowledge import KnowledgeBase, KnowledgeDocument


def document(source_id: str, reviewed_at: date | None, interval: int = 180) -> KnowledgeDocument:
    return KnowledgeDocument(
        source_id=source_id,
        title="PostgreSQL connection pool saturation",
        product="PostgreSQL-backed application",
        keywords=("postgres", "postgresql", "database", "pool", "connection", "timeout"),
        facts=("Pool acquisition timeouts happen when the application exhausts its configured connection pool.",),
        read_only_checks=("Inspect current and maximum PostgreSQL connection counts using read-only statistics views.",),
        escalation_notes=("Escalate before changing database settings.",),
        reviewed_at=reviewed_at,
        review_interval_days=interval,
    )


def test_retrieval_returns_matching_current_runbook():
    kb = KnowledgeBase(
        [document("KB-POSTGRES-POOL", date(2026, 12, 20))],
        as_of=date(2026, 12, 20),
    )

    results = kb.search("PostgreSQL database connection pool acquisition timeout")

    assert [item.source_id for item in results] == ["KB-POSTGRES-POOL"]


def test_stale_or_unreviewed_runbooks_are_excluded_from_evidence():
    kb = KnowledgeBase(
        [
            document("KB-STALE", date(2026, 1, 1), interval=90),
            document("KB-UNREVIEWED", None),
        ],
        as_of=date(2026, 12, 20),
    )

    assert kb.search("PostgreSQL database connection pool timeout") == []
    assert {item.source_id for item in kb.search_stale("PostgreSQL database connection pool timeout")} == {
        "KB-STALE",
        "KB-UNREVIEWED",
    }
    assert kb.get("KB-STALE") is None


def test_review_interval_boundary_is_inclusive():
    kb = KnowledgeBase(
        [document("KB-BOUNDARY", date(2026, 6, 23), interval=180)],
        as_of=date(2026, 12, 20),
    )

    assert [item.source_id for item in kb.search("PostgreSQL database connection pool timeout")] == [
        "KB-BOUNDARY"
    ]


def test_future_review_date_is_not_treated_as_current():
    kb = KnowledgeBase(
        [document("KB-FUTURE", date(2026, 12, 21))],
        as_of=date(2026, 12, 20),
    )

    assert kb.search("PostgreSQL database connection pool timeout") == []
    assert [item.source_id for item in kb.search_stale("PostgreSQL database connection pool timeout")] == [
        "KB-FUTURE"
    ]


def test_duplicate_runbook_source_ids_are_rejected():
    with pytest.raises(ValueError, match="must be unique"):
        KnowledgeBase(
            [
                document("KB-DUPLICATE", date(2026, 12, 20)),
                document("KB-DUPLICATE", date(2026, 12, 20)),
            ]
        )


def test_from_json_requires_valid_review_interval(tmp_path):
    path = tmp_path / "runbooks.json"
    payload = [{
        "source_id": "KB-INVALID",
        "title": "Title",
        "product": "Product",
        "keywords": ["postgres", "database"],
        "facts": ["Fact"],
        "read_only_checks": ["Inspect read-only statistics."],
        "escalation_notes": ["Escalate before writes."],
        "reviewed_at": "2026-12-20",
        "review_interval_days": 0,
    }]
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="review_interval_days"):
        KnowledgeBase.from_json(path)
