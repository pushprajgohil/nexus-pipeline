"""Typed contracts shared by pipeline agents."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class LogEvent:
    line_number: int
    timestamp: str | None
    level: str
    component: str | None
    message: str


@dataclass
class LogSummary:
    source: str
    total_lines: int
    error_count: int
    warning_count: int
    events: list[LogEvent] = field(default_factory=list)
    recurring_messages: list[dict[str, Any]] = field(default_factory=list)
    raw_excerpt: str = ""


@dataclass
class Evidence:
    source: str
    content: str
    relevance: float | None = None


@dataclass
class Hypothesis:
    title: str
    confidence: str
    rationale: str
    evidence: list[str] = field(default_factory=list)


@dataclass
class IncidentReport:
    source: str
    summary: str
    severity: str
    hypotheses: list[Hypothesis]
    evidence: list[Evidence]
    recommended_actions: list[str]
    validation_checks: list[str]
    escalation: str
    mode: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
