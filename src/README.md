# Source Code Modules (`src/`)

For full project overview, setup instructions, evaluation results, and AI assistance disclosure, see the root [README.md](../README.md).

## Module Breakdown

- `__init__.py` — Marks `src` as a Python package.
- `schemas.py` — Pydantic v2 data models (`PaperSummary`, `SearchResult`, `PaperDetails`, `PaperMetrics`, `StructuredPaperAnalysis`) and centralized `validate_tool_args()` validation rules.
- `tools.py` — Deterministic repository lookup functions (`search_papers`, `get_paper_details`, `extract_key_metrics`) reading from `data/papers.json`.
- `logger.py` — `ToolExecutionLogger` writing structured JSONL entries to `logs/tool_calls.jsonl` and reading recent records (`read_recent`).
- `tool_registry.py` — OpenAI Function Calling JSON schemas (`TOOL_SCHEMAS`), function map (`TOOL_REGISTRY`), and fault-tolerant `execute_tool()` dispatcher.
- `llm_client.py` — `LLMClient` wrapper around the OpenAI SDK (`generate_response`, JSON-mode `generate_structured_analysis`, and `complete_with_tools`).
- `agent.py` — `ResearchPaperAgent` implementing the bounded multi-round (`max_rounds=3`) tool-calling loop.
- `main.py` — CLI entry point supporting default evaluation demo, `--interactive`, single-query, and `--logs` modes.

## Quick Commands

```bash
python -m src.main
python -m src.main --interactive
python -m src.main --logs 10
pytest -v