"""Command line interface."""

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from nexus_pipeline.config import get_settings
from nexus_pipeline.coordinator import NexusCoordinator
from nexus_pipeline.agents.retriever import KnowledgeAgent

app = typer.Typer(help="Multi-agent RAG coordinator for log diagnostics.")
console = Console()
error_console = Console(stderr=True)


@app.command()
def index() -> None:
    """Index knowledge/ documents for retrieval."""
    settings = get_settings()
    count = KnowledgeAgent(settings).index()
    verb = "Indexed" if settings.use_llm else "Found"
    console.print(f"{verb} {count} knowledge document(s). Mode: {'LangChain' if settings.use_llm else 'local'}")


@app.command()
def diagnose(
    log_file: Path = typer.Argument(..., exists=True, readable=True, help="Path to a log file"),
    output: Path | None = typer.Option(None, "--output", "-o", help="Write report JSON to this path"),
    output_format: str = typer.Option("text", "--format", help="Report format: text or json"),
) -> None:
    """Analyze a log file and produce an incident report."""
    if output_format not in {"text", "json"}:
        raise typer.BadParameter("format must be 'text' or 'json'")
    report = NexusCoordinator(get_settings()).diagnose(log_file).to_dict()
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        error_console.print(f"Report written to {output}")
    if output_format == "json":
        console.print_json(json.dumps(report))
        return
    console.print(Panel(report["summary"], title=f"Nexus incident report · {report['severity'].upper()} · {report['mode']}"))
    table = Table(title="Hypotheses")
    table.add_column("Confidence", style="cyan")
    table.add_column("Hypothesis", style="bold")
    table.add_column("Rationale")
    for hypothesis in report["hypotheses"]:
        table.add_row(hypothesis["confidence"], hypothesis["title"], hypothesis["rationale"])
    console.print(table)
    console.print("\n[bold]Recommended actions[/bold]")
    for action in report["recommended_actions"]:
        console.print(f"• {action}")
    console.print("\n[bold]Validation checks[/bold]")
    for check in report["validation_checks"]:
        console.print(f"• {check}")
    console.print(f"\n[bold]Escalation[/bold]\n{report['escalation']}")
    if report["evidence"]:
        console.print("\n[bold]Retrieved evidence[/bold]")
        for item in report["evidence"]:
            console.print(f"• {item['source']} (score: {item['relevance']})")


if __name__ == "__main__":
    app()
