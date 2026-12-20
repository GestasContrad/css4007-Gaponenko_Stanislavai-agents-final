# Final Report

## Fork URL and Final Commit Hash

- **Fork URL:** https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final
- **Final Code & Tests Commit Hash:** `77f066b` (the final repository `HEAD` commit hash including this report and `reports/week-17.md` is submitted via the course submission form).

## Demonstrated Level and Functionality

- **Demonstrated Level:** **C — Intermediate (Tool-Using AI Agent)**
- **Application:** *Scholarly Research Paper & Document Finder Agent* — an OpenAI-powered (`gpt-4o-mini`) conversational agent grounded in three deterministic Python tools operating over a curated catalog of 10 peer-reviewed AI/NLP papers (`data/papers.json`, IDs `P001`–`P010`).
- **Satisfied Mandatory Requirements (D + C Levels):**
  1. Real LLM integration via the OpenAI Chat Completions API (`src/llm_client.py`) with `.env` configuration and structured handling of authentication, rate-limit, connection, and API errors.
  2. Validated structured JSON output (`generate_structured_analysis` with OpenAI JSON mode and Pydantic v2 `StructuredPaperAnalysis`).
  3. Three meaningful repository tools (`search_papers`, `get_paper_details`, `extract_key_metrics`) registered with OpenAI Function Calling JSON schemas (`src/tool_registry.py`).
  4. Autonomous LLM-driven tool selection (`tool_choice="auto"`, zero hard-coded keyword routing), supporting single calls, parallel calls, bounded multi-round chaining (`max_rounds=3`), and direct answers without tools for general conceptual queries.
  5. Strict argument validation (`validate_tool_args` in `src/schemas.py`), malformed JSON recovery, unknown-tool blocking, unavailable-data handling (`P999`), and runtime tool exception isolation.
  6. Structured JSONL tool execution logging (`src/logger.py` -> `logs/tool_calls.jsonl`) with CLI inspection (`python -m src.main --logs 10`) and no stored secrets.
  7. 19 automated `pytest` unit and integration tests across `tests/test_core.py` (8 tests) and `tests/test_agent.py` (11 tests).

## Setup and Execution

1. Clone the repository and activate a Python 3.11+ virtual environment (verified on **Python 3.14.0**):
   ```bash
   git clone [https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final.git](https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final.git)
   cd css4007-Gaponenko_Stanislavai-agents-final
   python -m venv venv
   venv\Scripts\activate
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your OpenAI credentials (`.env` is gitignored):
   ```env
   LLM_API_KEY=your_openai_api_key_here
   LLM_MODEL=gpt-4o-mini
   ```
4. Run the automated test suite (19 tests):
   ```bash
   pytest -v
   ```
5. Run the live demonstration, interactive mode (for unseen tests), or recent log viewer:
   ```bash
   python -m src.main
   python -m src.main --interactive
   python -m src.main --logs 10
   ```
6. Run repository verification scripts (Node.js 22+):
   ```bash
   npm test
   npm run validate
   npm run activity
   ```

## Architecture and Decisions

```text
User Request
     │
     ▼
Input Validation & Prompt Construction (src/agent.py)
     │
     ▼
OpenAI LLM (`gpt-4o-mini`, temperature=0.0, tool_choice="auto")
     │
     ├──► [No Tool Needed] ──────────────────────────────────┐
     │                                                       │
     └──► [Tool Call(s) Requested]                           ▼
               │                                    Final Grounded Response
               ▼                                             ▲
     JSON Parse + validate_tool_args (src/tool_registry.py)  │
               │                                             │
               ▼                                             │
     Real Tool Execution (src/tools.py) + JSONL Logger       │
               │                                             │
               └──► role="tool" JSON Result ──► OpenAI LLM ──┘
```

- **Key Engineering Decisions:**
  - **Self-contained JSON catalog (`data/papers.json`):** Avoids brittle external web scraping and third-party API rate limits while ensuring 100% reproducible tests and verifiable, hallucination-free fact checking during defense.
  - **Decoupled LLM adapter (`src/llm_client.py`):** Normalizes OpenAI SDK responses into plain Python dictionaries so `ResearchPaperAgent` can be tested deterministically with `unittest.mock` in under a second without spending API quota.
  - **Defense-in-depth validation:** Combines OpenAI JSON Schema constraints with strict Python checks in `validate_tool_args()` (rejecting `bool` passed as `int`, out-of-range years, malformed `paper_id` strings, and invalid JSON).
  - **Bounded execution (`max_rounds=3`):** Supports multi-step lookups (such as searching by author and then fetching metrics) while guaranteeing termination via a forced synthesis call (`tool_choice="none"`).
  - **Graceful error propagation:** Missing papers, invalid arguments, and runtime exceptions inside tool functions return structured `{"error": ...}` objects to the LLM and write `ok=false` entries to `logs/tool_calls.jsonl` instead of crashing.

## Evaluation Results and Limitations

- **Automated Testing (`pytest -v`):** **19/19 passed** (`tests/test_core.py`: 8 tests covering filtered search, empty search, paper lookup, missing ID `P999`, metric extraction, invalid arguments, and valid/malformed structured LLM JSON; `tests/test_agent.py`: 11 tests covering schema alignment, real dispatcher execution, malformed JSON/unknown tool blocking, invalid argument rejection, grounded synthesis, direct answers without tools, unavailable paper handling, simulated runtime tool exceptions, LLM API/empty-input failures, JSONL logging, and `read_recent`).
- **Live End-to-End Verification (`python -m src.main`):** Verified all 4 scenarios against OpenAI `gpt-4o-mini` with 100% factual grounding and 0.39–0.55 ms local tool execution latency.
- **Limitations:**
  - `search_papers` uses case-insensitive substring matching rather than semantic embeddings, so queries phrased with distant synonyms may return zero matches.
  - The repository uses a static 10-paper local JSON catalog rather than a live arXiv or Semantic Scholar API feed.
  - Each `ResearchPaperAgent.run()` call is stateless and does not persist cross-turn conversation memory between separate CLI prompts.

## Tool Selection Evidence (C/A)

Observed live execution results from `python -m src.main` using OpenAI `gpt-4o-mini` and corresponding records in `logs/tool_calls.jsonl`:

1. **Filtered Literature Search:**
   - **Query:** `"Find research papers about RAG published from 2024 onwards."`
   - **Selected Tool:** `search_papers({"query": "RAG", "year_from": 2024})` (`ok=True`, `0.55 ms`) -> matched `P004` (*Self-RAG*) and `P008` (*GraphRAG*).
2. **Parallel Multi-Tool Lookup:**
   - **Query:** `"What datasets and quantitative metrics are reported in paper P002, and who are the authors?"`
   - **Selected Tools:** Parallel invocation of `extract_key_metrics({"paper_id": "P002"})` (`ok=True`, `0.51 ms`) and `get_paper_details({"paper_id": "P002"})` (`ok=True`, `0.39 ms`). Final answer reported exact authors (*Shunyu Yao, Jeffrey Zhao, Dian Yu, Karthik Narasimhan*), datasets (*HotpotQA, FEVER, ALFWorld, WebShop*), and metrics (*ALFWorld Success Rate: 71.0%*, *WebShop Success Rate: 54.0%*).
3. **Unavailable Data & Zero-Hallucination Handling:**
   - **Query:** `"Show me the abstract and benchmark metrics for paper P999."`
   - **Selected Tools:** `get_paper_details({"paper_id": "P999"})` (`ok=False`, `0.51 ms`) and `extract_key_metrics({"paper_id": "P999"})` (`ok=False`, `0.39 ms`). Both returned `"not found"` errors, and the agent transparently informed the user without fabricating data.
4. **No-Tool Conceptual Request:**
   - **Query:** `"Explain the difference between zero-shot prompting and few-shot prompting in two sentences."`
   - **Selected Tools:** `None` — answered directly without calling any repository tool.

## State, Multi-step Trace, and Guardrails (A)

Not applicable — C level project.

## Research Paper and Presentation (A)

Not applicable — C level project.

## AI Assistance Disclosure

Google Gemini was used as an AI coding and engineering assistant during development for architectural planning, drafting Python modules and `pytest` suites, troubleshooting Python 3.8-to-3.14 typing compatibility and `pytest` import resolution, and refining project documentation. All source code, tests (`19/19` passing), live OpenAI API runs, and execution logs were independently run, verified, and understood by the author, who takes full responsibility for explaining and modifying the implementation during the defense.