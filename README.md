# Scholarly Research Paper & Document Finder Agent

**Course:** CSS 4007 - Artificial Intelligence (Final Project)  
**Author:** Stanislav Gaponenko (`GestasContrad`)  
**Difficulty Level:** C - Intermediate (Tool-Using AI Agent)  
**Repository Fork:** https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final

---

## Overview

The **Scholarly Research Paper & Document Finder Agent** is a C-level tool-using AI agent built with Python and the OpenAI Chat Completions API (`gpt-4o-mini`). Standard LLM chat interfaces frequently hallucinate paper titles, authors, publication years, and benchmark numbers when asked literature-review questions. This application solves that problem by grounding the language model in three deterministic Python tools operating over a curated local catalog of 10 peer-reviewed AI/NLP papers (`data/papers.json`, IDs `P001`–`P010`).

The LLM autonomously decides whether to invoke one or multiple tools (including parallel and multi-round calls) or answer general conceptual questions directly without using repository tools.

---

## Implemented Level C & Level D Capabilities

- **Real LLM Integration:** OpenAI SDK v1+ wrapper (`src/llm_client.py`) using `gpt-4o-mini` with `.env` credential loading and structured API error handling (`AuthenticationError`, `RateLimitError`, `APIConnectionError`, `APIError`).
- **Structured Output & Validation:** Pydantic v2 schemas (`src/schemas.py`) validating tool outputs and OpenAI JSON-mode structured analyses (`StructuredPaperAnalysis`).
- **Autonomous Tool Selection:** Three JSON tool schemas registered via OpenAI Function Calling (`tool_choice="auto"`), with zero hard-coded keyword routing.
- **Direct Answers Without Tools:** Conceptual AI/ML questions are answered directly by the LLM without triggering repository lookups.
- **Argument Validation & Fault Tolerance:** Centralized `validate_tool_args()` checks (`query` non-empty, `year_from` in `1900–2030`, `paper_id` matching `^P\d{3,}$`), malformed JSON recovery, unknown-tool rejection, missing-paper handling (`P999`), and runtime exception isolation.
- **Execution Telemetry:** Every tool call is recorded in `logs/tool_calls.jsonl` (UTC timestamp, tool name, arguments, success flag, latency in ms, concise summary, and error message without storing secrets).
- **Automated Testing:** 19 `pytest` unit and integration tests across `tests/test_core.py` and `tests/test_agent.py`.

---

## Architecture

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

### Key Engineering Decisions

1. **Deterministic Local Catalog (`data/papers.json`):** Eliminates external scraper fragility and API rate limits while guaranteeing 100% reproducible fact verification during tests and live defense.
2. **Bounded Multi-Round Loop (`max_rounds=3`):** Allows the agent to chain dependent lookups (e.g., searching by author first, then extracting metrics for the found `paper_id`) and prevents infinite tool loops by forcing a final synthesis call with `tool_choice="none"`.
3. **Decoupled LLM Adapter:** `LLMClient.complete_with_tools()` normalizes SDK responses into plain dictionaries, enabling fast, deterministic unit testing via `unittest.mock` without consuming API quota.
4. **Safe Failure Propagation:** Invalid arguments, missing records, and simulated tool exceptions are returned as structured `{"error": ...}` payloads to the model and logged to `logs/tool_calls.jsonl` instead of crashing the process.

---

## Registered Tools

All three tools are defined in `src/tool_registry.py` (`TOOL_SCHEMAS` / `TOOL_REGISTRY`) and implemented in `src/tools.py`:

| Tool Name | Parameters | Validation Rules | Output |
|---|---|---|---|
| `search_papers` | `query: str` (required), `year_from: int = 2020` (optional) | Non-empty string `query`; integer `year_from` in `[1900, 2030]` | Matching paper summaries (`paper_id`, `title`, `authors`, `year`, `topic`, `count`) |
| `get_paper_details` | `paper_id: str` (required) | Non-empty string matching `^P\d{3,}$` (e.g., `P001`) | Full bibliographic record (`title`, `authors`, `year`, `venue`, `topic`, `abstract`) or error |
| `extract_key_metrics` | `paper_id: str` (required) | Non-empty string matching `^P\d{3,}$` (e.g., `P002`) | Verified `datasets`, `metrics` key-value map, and `main_finding` or error |

---

## Repository Structure

```text
css4007-Gaponenko_Stanislavai-agents-final/
├── data/
│   └── papers.json                # Curated catalog of 10 AI/NLP papers (P001–P010)
├── logs/
│   └── tool_calls.jsonl           # Structured JSONL tool execution logs
├── src/
│   ├── __init__.py
│   ├── schemas.py                 # Pydantic v2 models & validate_tool_args()
│   ├── tools.py                   # search_papers, get_paper_details, extract_key_metrics
│   ├── logger.py                  # ToolExecutionLogger (JSONL writer & recent reader)
│   ├── tool_registry.py           # OpenAI TOOL_SCHEMAS, TOOL_REGISTRY, execute_tool()
│   ├── llm_client.py              # OpenAI API client (chat, JSON mode, tool calling)
│   ├── agent.py                   # ResearchPaperAgent multi-round workflow
│   ├── main.py                    # CLI entry point (demo, interactive, query, --logs)
│   └── README.md                  # Module-level implementation notes
├── tests/
│   ├── test_core.py               # 8 core tool, validation, and structured output tests
│   └── test_agent.py              # 11 C-level tool selection, error, and logging tests
├── reports/
│   ├── proposal.md                # Week 10 project proposal
│   ├── week-10.md … week-17.md    # Weekly progress reports
│   └── final-report.md            # Final project summary and evaluation
├── scripts/                       # Course validation and commit activity scripts
├── .env.example                   # Environment variable template (no real keys)
├── pytest.ini                     # Pytest root pythonpath configuration
├── requirements.txt               # Python dependencies
└── README.md                      # Final project documentation (this file)
```

---

## Setup and Execution

### Prerequisites

- Python 3.11+ (developed and verified on **Python 3.14.0**)
- OpenAI API key
- Node.js 22+ (only required for the course repository validation scripts `npm run ...`)

### Installation

1. Clone the repository and navigate into it:
   ```bash
   git clone https://github.com/GestasContrad/css4007-Gaponenko_Stanislavai-agents-final.git
   cd css4007-Gaponenko_Stanislavai-agents-final
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows (PowerShell):
   venv\Scripts\activate
   # macOS / Linux:
   source venv/bin/activate
   ```

3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the repository root from `.env.example` (`.env` is listed in `.gitignore` and never committed):
   ```env
   LLM_API_KEY=your_openai_api_key_here
   LLM_MODEL=gpt-4o-mini
   ```

### Running the Application

- **Run the 4-scenario C-level evaluation demo:**
  ```bash
  python -m src.main
  ```
- **Run in interactive mode (for live or unseen test queries):**
  ```bash
  python -m src.main --interactive
  ```
- **Run a single custom query directly:**
  ```bash
  python -m src.main "Find papers on agents published from 2023 onwards"
  ```
- **Inspect recent JSONL tool execution logs:**
  ```bash
  python -m src.main --logs 10
  ```

---

## Tool Execution Examples & Selection Evidence

Below are observed live outputs from `python -m src.main` using OpenAI `gpt-4o-mini` and the corresponding recorded entries in `logs/tool_calls.jsonl`:

### 1. Filtered Search (`search_papers`)
- **User Query:** `"Find research papers about RAG published from 2024 onwards."`
- **Tool Selected by LLM:** `search_papers({"query": "RAG", "year_from": 2024})` (`ok=True`, `0.55 ms`)
- **Result:** Returned **Self-RAG** (`P004`, 2024) and **GraphRAG** (`P008`, 2024) with verified authors and topics.

### 2. Parallel Multi-Tool Selection (`extract_key_metrics` + `get_paper_details`)
- **User Query:** `"What datasets and quantitative metrics are reported in paper P002, and who are the authors?"`
- **Tools Selected by LLM:**
  - `extract_key_metrics({"paper_id": "P002"})` (`ok=True`, `0.51 ms`)
  - `get_paper_details({"paper_id": "P002"})` (`ok=True`, `0.39 ms`)
- **Result:** Grounded answer reporting authors (*Shunyu Yao, Jeffrey Zhao, Dian Yu, Karthik Narasimhan*), datasets (*HotpotQA, FEVER, ALFWorld, WebShop*), and exact scores (*ALFWorld Success Rate: 71.0%*, *WebShop Success Rate: 54.0%*).

### 3. Unavailable Data & Zero-Hallucination Handling
- **User Query:** `"Show me the abstract and benchmark metrics for paper P999."`
- **Tools Selected by LLM:**
  - `get_paper_details({"paper_id": "P999"})` (`ok=False`, `0.51 ms` — `"Paper with ID 'P999' was not found in the repository."`)
  - `extract_key_metrics({"paper_id": "P999"})` (`ok=False`, `0.39 ms` — `"Metrics unavailable: Paper with ID 'P999' was not found."`)
- **Result:** The agent transparently informed the user that paper `P999` does not exist in the repository without inventing metadata or scores.

### 4. Direct Conceptual Query (No Tools Invoked)
- **User Query:** `"Explain the difference between zero-shot prompting and few-shot prompting in two sentences."`
- **Tools Selected by LLM:** `None` (direct LLM answer).

### Sample JSONL Log (`logs/tool_calls.jsonl`)

```json
{"timestamp": "2026-12-17T13:25:27.596726+00:00", "tool_name": "search_papers", "arguments": {"query": "RAG", "year_from": 2024}, "ok": true, "duration_ms": 0.55, "result_summary": "Matched 2 paper(s)", "error": null}
{"timestamp": "2026-12-17T13:25:34.222240+00:00", "tool_name": "extract_key_metrics", "arguments": {"paper_id": "P002"}, "ok": true, "duration_ms": 0.51, "result_summary": "Extracted 2 metric(s) for P002", "error": null}
{"timestamp": "2026-12-17T13:25:34.223439+00:00", "tool_name": "get_paper_details", "arguments": {"paper_id": "P002"}, "ok": true, "duration_ms": 0.39, "result_summary": "Retrieved details for P002", "error": null}
{"timestamp": "2026-12-17T13:25:40.297166+00:00", "tool_name": "get_paper_details", "arguments": {"paper_id": "P999"}, "ok": false, "duration_ms": 0.51, "result_summary": "Error: Paper with ID 'P999' was not found in the repository.", "error": "Paper with ID 'P999' was not found in the repository."}
```

---

## Testing and Verification

Run the complete automated test suite:

```bash
pytest -v
```

### Test Coverage Summary (19 Passing Tests)

- **`tests/test_core.py` (8 tests):** Valid keyword/year search, empty search handling, valid paper lookup, missing paper ID (`P999`), metric extraction, invalid tool argument rejection, valid structured JSON LLM output validation, and malformed LLM JSON error handling.
- **`tests/test_agent.py` (11 tests):** Tool schema/registry alignment, real search execution via dispatcher, malformed JSON and unknown tool rejection, invalid argument blocking, LLM-selected tool execution and grounded synthesis, direct answers without tools, unavailable paper handling, simulated runtime tool exception recovery, LLM API/empty-input error handling, JSONL log writing, and recent log reading (`read_recent`).

Run course repository checks:

```bash
npm run validate
npm run activity
```

---

## Limitations

- Paper search relies on case-insensitive substring matching rather than semantic embeddings, so queries using distant synonyms may return zero matches.
- The knowledge base is a static 10-paper JSON catalog rather than a live external arXiv or Semantic Scholar API integration.
- Each `ResearchPaperAgent.run()` invocation is stateless and does not persist multi-turn chat history across separate CLI requests.

---

## AI Coding Assistant Disclosure

Google Gemini was used as an AI engineering assistant during development for architectural planning, drafting Python modules and `pytest` suites, troubleshooting Python 3.8-to-3.14 typing compatibility and `pytest` module resolution, and refining project documentation. All source code, tests (`19/19` passing), live OpenAI API runs, and execution logs were independently run, verified, and understood by author.