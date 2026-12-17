# Semester Week 16 Progress Report

## Completed Work

- Completed the full C-level tool-using agent implementation (consolidating deferred Weeks 13–15 milestones alongside Week 16 evaluation):
  - Created `src/tool_registry.py` registering OpenAI Function Calling JSON schemas for `search_papers`, `get_paper_details`, and `extract_key_metrics` with argument parsing, `validate_tool_args` enforcement, and exception isolation.
  - Created `src/logger.py` (`ToolExecutionLogger`) to record structured JSONL execution logs (`logs/tool_calls.jsonl`) including UTC timestamps, tool names, arguments, status flags, latency in milliseconds, and concise summaries without logging credentials.
  - Extended `LLMClient` in `src/llm_client.py` with `complete_with_tools()` supporting `tool_choice="auto"` and normalized tool-call responses.
  - Implemented `ResearchPaperAgent` in `src/agent.py` supporting multi-round and parallel LLM tool selection, real function execution, grounded response synthesis, and direct answers for requests that do not require tools.
  - Updated `src/main.py` with a 4-scenario evaluation demo and an interactive CLI mode (`--interactive`) for live unseen testing.
- Expanded automated test coverage by adding 10 agent, logging, and fault-tolerance tests in `tests/test_agent.py` (18 passing `pytest` tests total) and executed live end-to-end evaluation against OpenAI `gpt-4o-mini`.

## Important Commits

- Commit hash: `ac05de2`
  - Description: Add OpenAI tool schemas, `execute_tool` dispatcher (`src/tool_registry.py`), JSONL logger (`src/logger.py`), and `complete_with_tools` in `src/llm_client.py`.
  - Link: `https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final/commit/ac05de2`
- Commit hash: `8374491`
  - Description: Implement `ResearchPaperAgent` (`src/agent.py`), evaluation and interactive CLI (`src/main.py`), and recorded execution logs (`logs/tool_calls.jsonl`).
  - Link: `https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final/commit/8374491`
- Commit hash: `036218a`
  - Description: Add 10 C-level tests in `tests/test_agent.py` covering tool selection, invalid arguments, missing papers, runtime tool exceptions, API errors, and JSONL logging.
  - Link: `https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final/commit/036218a`

## Current Functionality

- All 12 C-level mandatory requirements are implemented and verified:
  - **Automated tests:** 18/18 passed in `pytest -v` (`tests/test_core.py` + `tests/test_agent.py`).
  - **Live evaluation (`python -m src.main` with `gpt-4o-mini`):**
    1. *Search query (`RAG`, `year_from=2024`):* LLM autonomously called `search_papers({"query": "RAG", "year_from": 2024})` (`ok=True`, 0.55 ms) and returned `Self-RAG` and `GraphRAG`.
    2. *Compound query (`P002` authors, datasets, metrics):* LLM autonomously issued parallel tool calls to `extract_key_metrics` (`ok=True`, 0.51 ms) and `get_paper_details` (`ok=True`, 0.39 ms) and synthesized exact repository values (`71.0%` ALFWorld, `54.0%` WebShop).
    3. *Unavailable data (`P999`):* LLM called both lookup tools (`ok=False`) and transparently informed the user that `P999` is absent without hallucinating.
    4. *General concept query (zero-shot vs few-shot):* LLM answered directly without invoking any repository tools.
  - **Execution logs:** All 5 live tool calls were recorded cleanly in `logs/tool_calls.jsonl`.

## Problems Encountered

- Needed to protect the agent loop against malformed JSON arguments from the model, unexpected runtime exceptions inside tool functions, and infinite tool-calling loops during multi-round queries.
- Needed to avoid Windows console encoding (`cp1251`) errors during CLI demonstrations.

## Solutions

- Wrapped JSON decoding, argument validation (`validate_tool_args`), and tool execution inside `execute_tool()`, converting all failures into structured `{"error": ...}` payloads fed back to the LLM and logged to `logs/tool_calls.jsonl`.
- Bounded tool execution in `ResearchPaperAgent` with `max_rounds=3` followed by a forced synthesis turn (`tool_choice="none"`), and kept all CLI output strictly ASCII-safe.

## What I Learned

- Observed OpenAI `gpt-4o-mini` automatically batching independent tool calls (`extract_key_metrics` and `get_paper_details`) in a single assistant turn when answering a compound user question, and learned how to log observable tool telemetry cleanly without storing sensitive data.

## Next Week

- Complete final documentation (`README.md` / `src/README.md` with tool examples and AI assistant disclosure), submit `reports/week-17.md` and `reports/final-report.md`, verify repository scripts, and deliver the final project defense on December 21.