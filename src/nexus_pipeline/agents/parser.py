"""Parse common plain-text and structured log formats."""

import re
from collections import Counter
from pathlib import Path

from nexus_pipeline.models import LogEvent, LogSummary

LEVEL_PATTERN = re.compile(r"\b(CRITICAL|FATAL|ERROR|ERR|WARNING|WARN|INFO|DEBUG|TRACE)\b", re.I)
TIMESTAMP_PATTERN = re.compile(
    r"\b(\d{4}-\d\d-\d\d[T ][\d:.+-]+Z?)\b|\b(\d\d:\d\d:\d\d(?:\.\d+)?)\b"
)
COMPONENT_PATTERN = re.compile(r"\b(?:component|service|logger|module)[=: ]+([\w./-]+)", re.I)


class LogParserAgent:
    """Extract useful structure while preserving original line numbers."""

    def parse_file(self, path: Path, max_chars: int) -> LogSummary:
        text = path.read_text(encoding="utf-8", errors="replace")[:max_chars]
        return self.parse_text(text, source=str(path))

    def parse_text(self, text: str, source: str = "<memory>") -> LogSummary:
        lines = text.splitlines()
        events: list[LogEvent] = []
        counts: Counter[str] = Counter()
        errors = warnings = 0
        for number, line in enumerate(lines, start=1):
            match = LEVEL_PATTERN.search(line)
            if not match:
                continue
            level = match.group(1).upper()
            if level in {"ERR"}:
                level = "ERROR"
            if level == "FATAL":
                level = "CRITICAL"
            if level == "WARNING":
                level = "WARN"
            if level in {"ERROR", "CRITICAL"}:
                errors += 1
            elif level == "WARN":
                warnings += 1
            stamp_match = TIMESTAMP_PATTERN.search(line)
            timestamp = next((part for part in stamp_match.groups() if part), None) if stamp_match else None
            component_match = COMPONENT_PATTERN.search(line)
            component = component_match.group(1) if component_match else None
            message = line.strip()
            events.append(LogEvent(number, timestamp, level, component, message))
            normalized = re.sub(r"\b\d+\b", "<n>", message)
            normalized = re.sub(r"\b[0-9a-f]{8,}\b", "<id>", normalized, flags=re.I)
            counts[normalized] += 1

        recurring = [
            {"message": message, "count": count}
            for message, count in counts.most_common(8)
            if count > 1
        ]
        return LogSummary(
            source=source,
            total_lines=len(lines),
            error_count=int(errors),
            warning_count=int(warnings),
            events=events[:100],
            recurring_messages=recurring,
            raw_excerpt=text[-12_000:],
        )
