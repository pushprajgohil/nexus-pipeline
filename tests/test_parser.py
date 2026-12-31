from nexus_pipeline.agents.parser import LogParserAgent


def test_parser_counts_levels_and_keeps_source_lines() -> None:
    text = """2026-02-12T10:15:01Z INFO service=checkout started
2026-02-12T10:15:02Z WARNING service=checkout queue slow
2026-02-12T10:15:03Z ERROR service=checkout request timed out id=abc123def456
2026-02-12T10:15:04Z FATAL service=checkout process stopped"""

    summary = LogParserAgent().parse_text(text, source="checkout.log")

    assert summary.source == "checkout.log"
    assert summary.total_lines == 4
    assert summary.error_count == 2
    assert summary.warning_count == 1
    assert [event.line_number for event in summary.events] == [1, 2, 3, 4]
    assert [event.level for event in summary.events] == ["INFO", "WARN", "ERROR", "CRITICAL"]
    assert summary.events[2].component == "checkout"


def test_parser_reports_recurring_messages() -> None:
    text = "ERROR request failed with code 503\nERROR request failed with code 504"

    summary = LogParserAgent().parse_text(text)

    assert summary.recurring_messages == [
        {"message": "ERROR request failed with code <n>", "count": 2}
    ]
