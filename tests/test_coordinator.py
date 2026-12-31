from pathlib import Path

from nexus_pipeline.config import Settings
from nexus_pipeline.coordinator import NexusCoordinator


def test_local_coordinator_identifies_timeout_and_uses_runbook(tmp_path: Path) -> None:
    knowledge_dir = tmp_path / "knowledge"
    knowledge_dir.mkdir()
    runbook = knowledge_dir / "timeouts.md"
    runbook.write_text(
        "For request timeouts, inspect dependency latency and connection pool waits.",
        encoding="utf-8",
    )
    log_file = tmp_path / "service.log"
    log_file.write_text(
        "2026-02-12T10:15:03Z ERROR service=checkout payment-api request timed out after 3000ms\n",
        encoding="utf-8",
    )
    settings = Settings(
        _env_file=None,
        openai_api_key=None,
        nexus_kb_dir=knowledge_dir,
        nexus_vector_dir=tmp_path / "vectors",
    )

    report = NexusCoordinator(settings).diagnose(log_file)

    assert report.mode == "local"
    assert report.severity == "medium"
    assert report.hypotheses[0].title == "Dependency or request timeout"
    assert report.evidence[0].source == str(runbook)
    assert report.recommended_actions[0].startswith("Review the retrieved runbook")
