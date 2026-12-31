"""Diagnosis and remediation agents."""

import json
import re

from nexus_pipeline.config import Settings
from nexus_pipeline.models import Evidence, Hypothesis, LogSummary


class DiagnosisAgent:
    def __init__(self, settings: Settings):
        self.settings = settings

    def run(self, summary: LogSummary, evidence: list[Evidence]) -> tuple[str, list[Hypothesis]]:
        if self.settings.use_llm:
            return self._run_llm(summary, evidence)
        return self._run_local(summary, evidence)

    def _run_local(self, summary: LogSummary, evidence: list[Evidence]) -> tuple[str, list[Hypothesis]]:
        errors = [event for event in summary.events if event.level in {"ERROR", "CRITICAL"}]
        signals = " ".join(event.message.lower() for event in errors)
        matched = None
        patterns = [
            (r"timeout|timed out|deadline", "Dependency or request timeout", "A request exceeded its time budget. Check dependency latency, network health, and timeout settings."),
            (r"connection refused|connection reset|unreachable", "Dependency connectivity failure", "The application could not establish or retain a connection. Check service health, DNS, network policy, and endpoint configuration."),
            (r"out of memory|oom|memory pressure", "Memory exhaustion", "The process or host reports memory pressure. Check recent workload growth, heap limits, and memory-heavy requests."),
            (r"permission denied|unauthorized|forbidden|access denied", "Authorization or permission failure", "A request was rejected by an access control boundary. Verify the identity, role, token validity, and resource policy."),
            (r"disk full|no space left|quota exceeded", "Storage capacity exhausted", "Writes are failing because available storage or quota is exhausted. Check filesystem capacity, retention, and volume growth."),
            (r"exception|traceback|panic|fatal", "Unhandled application failure", "The log contains an unhandled exception or fatal signal. Inspect the first stack frame and the triggering request or deployment."),
        ]
        for pattern, title, rationale in patterns:
            if re.search(pattern, signals):
                matched = (title, rationale)
                break
        if matched:
            title, rationale = matched
        elif errors:
            title, rationale = "Application error requires triage", "Errors are present, but no common failure signature matched. Group the events by component and inspect the first error in the incident window."
        else:
            title, rationale = "No error-level events detected", "The parsed log contains no ERROR or CRITICAL events. Review warnings and expand the incident time window if symptoms persist."
        support = [event.message for event in errors[:3]]
        if evidence:
            rationale += " Relevant runbook context was retrieved and is included in the report evidence."
        hypothesis = Hypothesis(title=title, confidence="medium" if errors else "low",
                                rationale=rationale, evidence=support)
        return f"Found {summary.error_count} errors and {summary.warning_count} warnings across {summary.total_lines} lines. Primary signal: {title}.", [hypothesis]

    def _run_llm(self, summary: LogSummary, evidence: list[Evidence]) -> tuple[str, list[Hypothesis]]:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage, SystemMessage

        model = ChatOpenAI(model=self.settings.nexus_chat_model, temperature=0,
                           api_key=self.settings.openai_api_key)
        context = "\n\n".join(f"[{item.source}]\n{item.content}" for item in evidence) or "No runbook matches."
        prompt = f"""Diagnose this incident from log evidence and runbook context. Do not invent facts.
Return JSON with keys summary (string) and hypotheses (array of objects with title, confidence,
rationale, evidence array). Confidence must be low, medium, or high.

Counts: {summary.total_lines} lines, {summary.error_count} errors, {summary.warning_count} warnings.
Events: {json.dumps([e.message for e in summary.events[:35]])}
Runbook context:
{context[:12000]}"""
        response = model.invoke([SystemMessage(content="You are a careful production log diagnostician."),
                                 HumanMessage(content=prompt)])
        data = json.loads(response.content)
        hypotheses = [Hypothesis(**item) for item in data.get("hypotheses", [])]
        return data.get("summary", "Diagnosis completed."), hypotheses


class RemediationAgent:
    def __init__(self, settings: Settings):
        self.settings = settings

    def run(self, title: str, evidence: list[Evidence]) -> tuple[list[str], list[str], str]:
        if self.settings.use_llm:
            from langchain_openai import ChatOpenAI
            from langchain_core.messages import HumanMessage, SystemMessage
            model = ChatOpenAI(model=self.settings.nexus_chat_model, temperature=0,
                               api_key=self.settings.openai_api_key)
            context = "\n\n".join(item.content for item in evidence)[:10000] or "No runbook context."
            response = model.invoke([
                SystemMessage(content="Suggest safe, non-executing incident response steps. Never claim to have changed a system."),
                HumanMessage(content=f"For hypothesis '{title}', return JSON keys actions, checks, escalation. Context:\n{context}"),
            ])
            data = json.loads(response.content)
            return data["actions"], data["checks"], data["escalation"]
        actions = [
            "Confirm the affected service, environment, and incident time window.",
            "Compare the first failing event with the most recent deployment or configuration change.",
            "Use the matching runbook to inspect the relevant dependency and capture metrics before changing settings.",
        ]
        if evidence:
            actions.insert(0, f"Review the retrieved runbook: {evidence[0].source}.")
        checks = ["Check whether error rate and latency return to baseline after the suspected cause is addressed.",
                  "Verify recovery with a representative request and monitor for recurring errors."]
        escalation = "Escalate to the owning service team with the incident window, first error, affected component, and checks already performed if impact continues or the cause remains unclear."
        return actions, checks, escalation
