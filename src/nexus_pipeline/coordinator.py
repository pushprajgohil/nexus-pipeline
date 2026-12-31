"""Orchestrate the diagnostic agents."""

from pathlib import Path

from nexus_pipeline.agents.diagnosis import DiagnosisAgent, RemediationAgent
from nexus_pipeline.agents.parser import LogParserAgent
from nexus_pipeline.agents.retriever import KnowledgeAgent
from nexus_pipeline.config import Settings
from nexus_pipeline.models import IncidentReport


class NexusCoordinator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.parser = LogParserAgent()
        self.knowledge = KnowledgeAgent(settings)
        self.diagnosis = DiagnosisAgent(settings)
        self.remediation = RemediationAgent(settings)

    def diagnose(self, path: Path) -> IncidentReport:
        summary = self.parser.parse_file(path, self.settings.nexus_max_log_chars)
        query = "\n".join(event.message for event in summary.events[:25]) or summary.raw_excerpt[-3000:]
        evidence = self.knowledge.retrieve(query)
        description, hypotheses = self.diagnosis.run(summary, evidence)

        primary = hypotheses[0].title if hypotheses else "No hypothesis generated"
        actions, checks, escalation = self.remediation.run(primary, evidence)

        if any(event.level == "CRITICAL" for event in summary.events):
            severity = "critical"
        elif summary.error_count >= 10:
            severity = "high"
        elif summary.error_count:
            severity = "medium"
        else:
            severity = "low"

        return IncidentReport(source=summary.source, summary=description, severity=severity,
                              hypotheses=hypotheses,
                              evidence=evidence,
                              recommended_actions=actions,
                              validation_checks=checks,
                              escalation=escalation,
                              mode="langchain" if self.settings.use_llm else "local")
