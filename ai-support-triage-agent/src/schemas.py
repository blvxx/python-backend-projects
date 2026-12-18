"""Typed input and output contracts for support triage."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Category(StrEnum):
    AVAILABILITY = "availability"
    PERFORMANCE = "performance"
    DATABASE = "database"
    NETWORK = "network"
    DEPLOYMENT = "deployment"
    SECURITY = "security"
    UNKNOWN = "unknown"


class SupportTriageResult(BaseModel):
    """Strict machine-readable support triage result."""

    model_config = ConfigDict(extra="forbid")

    severity: Severity
    category: Category
    summary: str = Field(min_length=1, max_length=1200)
    root_cause_hypotheses: list[str] = Field(max_length=8)
    read_only_checks: list[str] = Field(max_length=24)
    customer_reply_draft: str = Field(min_length=1, max_length=1600)
    escalation_required: bool
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_ids: list[str] = Field(max_length=8)
