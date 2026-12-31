# Nexus Pipeline

Nexus Pipeline is a Python and LangChain multi-agent RAG coordinator for diagnosing application and infrastructure logs. It turns a log file into a structured incident report by coordinating focused agents for parsing, knowledge retrieval, diagnosis, and remediation.

## What it does

1. **Parser agent** extracts timestamps, severity, components, recurring messages, and error signals.
2. **Knowledge agent** retrieves relevant runbooks and known-issue notes from a local Chroma vector store.
3. **Diagnosis agent** combines the parsed evidence and retrieved context into ranked, evidence-backed hypotheses.
4. **Remediation agent** produces safe next steps, validation checks, and escalation guidance.
5. **Coordinator** runs those agents in order and assembles a JSON-serializable incident report.

The project works without an API key using deterministic heuristics and keyword retrieval. With `OPENAI_API_KEY` set, the same coordinator uses LangChain chat and embedding integrations for semantic RAG and model-generated analysis.

## Quick start

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
Copy-Item .env.example .env
```

Add `OPENAI_API_KEY` to `.env` to enable hosted model calls. Leaving it blank enables local mode.

Index the included knowledge base, then diagnose a log:

```powershell
nexus index
nexus diagnose examples/sample.log
```

To save a report as JSON:

```powershell
nexus diagnose examples/sample.log --format json --output incident.json
```

Add your own Markdown or text runbooks under `knowledge/`, then rerun `nexus index`.

## Configuration

Settings can be provided in `.env` or as environment variables:

| Setting | Default | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | unset | Enables LangChain OpenAI chat and embeddings |
| `NEXUS_CHAT_MODEL` | `gpt-4o-mini` | Chat model used by diagnosis and remediation agents |
| `NEXUS_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model used for Chroma indexing and search |
| `NEXUS_VECTOR_DIR` | `.nexus/chroma` | Local persistent vector store directory |
| `NEXUS_KB_DIR` | `knowledge` | Directory of runbooks and known-issue documents |
| `NEXUS_TOP_K` | `5` | Number of retrieved knowledge chunks |
| `NEXUS_MAX_LOG_CHARS` | `30000` | Maximum log text passed to agents |

## Agent flow

```text
log file -> parser -> retriever -> diagnosis -> remediation -> incident report
                       ^               |
                       └── local runbooks/known issues
```

Each stage is a small Python class with a narrow input/output contract, so another model provider, retriever, or agent can be added without changing the CLI.

## Safety and data handling

Local mode keeps log processing and retrieval on the machine. When an API key is configured, log excerpts and retrieved knowledge are sent to the configured model provider for analysis. Review logs for secrets before using hosted models. Nexus only recommends actions; it does not execute remediation commands.

## Development

```powershell
python -m pip install -e ".[dev]"
ruff check src
pytest
```
