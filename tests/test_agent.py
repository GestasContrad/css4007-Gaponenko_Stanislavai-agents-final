import json
from unittest.mock import MagicMock, patch

from src.agent import ResearchPaperAgent
from src.logger import ToolExecutionLogger
from src.tool_registry import TOOL_REGISTRY, TOOL_SCHEMAS, execute_tool


def test_tool_schemas_match_registered_functions():
    schema_names = {item["function"]["name"] for item in TOOL_SCHEMAS}
    assert len(schema_names) >= 2
    assert schema_names == set(TOOL_REGISTRY.keys())


def test_execute_tool_validates_and_runs_real_search(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")
    outcome = execute_tool(
        "search_papers",
        json.dumps({"query": "RAG", "year_from": 2024}),
        logger=logger,
    )
    assert outcome["ok"] is True
    assert outcome["result"]["count"] == 2
    ids = [p["paper_id"] for p in outcome["result"]["results"]]
    assert "P004" in ids and "P008" in ids


def test_execute_tool_rejects_malformed_json_and_unknown_tool(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")

    bad_json = execute_tool("get_paper_details", "{invalid_json", logger=logger)
    assert bad_json["ok"] is False
    assert "Malformed JSON" in bad_json["result"]["error"]

    unknown = execute_tool("drop_all_tables", "{}", logger=logger)
    assert unknown["ok"] is False
    assert "Unknown tool" in unknown["result"]["error"]


def test_execute_tool_rejects_invalid_arguments(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")

    bad_id = execute_tool("extract_key_metrics", json.dumps({"paper_id": "BAD_ID"}), logger=logger)
    assert bad_id["ok"] is False
    assert "paper_id" in bad_id["result"]["error"]

    bad_year = execute_tool(
        "search_papers", json.dumps({"query": "RAG", "year_from": "not-an-int"}), logger=logger
    )
    assert bad_year["ok"] is False
    assert "year_from" in bad_year["result"]["error"]


def test_agent_executes_selected_tool_and_grounds_answer(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")
    mock_llm = MagicMock()
    mock_llm.complete_with_tools.side_effect = [
        {
            "success": True,
            "model": "gpt-4o-mini",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_001",
                    "type": "function",
                    "function": {
                        "name": "extract_key_metrics",
                        "arguments": json.dumps({"paper_id": "P002"}),
                    },
                }
            ],
            "error": None,
        },
        {
            "success": True,
            "model": "gpt-4o-mini",
            "content": "Paper P002 (ReAct) reports 71.0% on ALFWorld and 54.0% on WebShop.",
            "tool_calls": [],
            "error": None,
        },
    ]

    agent = ResearchPaperAgent(llm_client=mock_llm, logger=logger)
    res = agent.run("What metrics are reported in paper P002?")

    assert res["success"] is True
    assert len(res["tool_calls"]) == 1
    assert res["tool_calls"][0]["tool_name"] == "extract_key_metrics"
    assert res["tool_calls"][0]["ok"] is True
    assert res["tool_calls"][0]["result"]["metrics"]["ALFWorld Success Rate"] == "71.0%"
    assert "71.0%" in res["answer"]

    second_call_messages = mock_llm.complete_with_tools.call_args_list[1].kwargs["messages"]
    tool_messages = [m for m in second_call_messages if m.get("role") == "tool"]
    assert len(tool_messages) == 1
    assert "ALFWorld Success Rate" in tool_messages[0]["content"]


def test_agent_handles_direct_question_without_tools(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")
    mock_llm = MagicMock()
    mock_llm.complete_with_tools.return_value = {
        "success": True,
        "model": "gpt-4o-mini",
        "content": "Zero-shot uses no examples, while few-shot provides examples in the prompt.",
        "tool_calls": [],
        "error": None,
    }

    agent = ResearchPaperAgent(llm_client=mock_llm, logger=logger)
    res = agent.run("Explain zero-shot vs few-shot prompting.")

    assert res["success"] is True
    assert res["tool_calls"] == []
    assert "Zero-shot" in res["answer"]
    assert mock_llm.complete_with_tools.call_count == 1


def test_agent_handles_unavailable_paper_without_hallucinating(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")
    mock_llm = MagicMock()
    mock_llm.complete_with_tools.side_effect = [
        {
            "success": True,
            "model": "gpt-4o-mini",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_999",
                    "type": "function",
                    "function": {
                        "name": "get_paper_details",
                        "arguments": json.dumps({"paper_id": "P999"}),
                    },
                }
            ],
            "error": None,
        },
        {
            "success": True,
            "model": "gpt-4o-mini",
            "content": "Paper P999 was not found in the local repository.",
            "tool_calls": [],
            "error": None,
        },
    ]

    agent = ResearchPaperAgent(llm_client=mock_llm, logger=logger)
    res = agent.run("Show me the abstract of paper P999.")

    assert res["success"] is True
    assert len(res["tool_calls"]) == 1
    assert res["tool_calls"][0]["ok"] is False
    assert "not found" in res["tool_calls"][0]["result"]["error"].lower()
    assert "not found" in res["answer"].lower()


def test_agent_handles_runtime_tool_exception(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")
    mock_llm = MagicMock()
    mock_llm.complete_with_tools.side_effect = [
        {
            "success": True,
            "model": "gpt-4o-mini",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_boom",
                    "type": "function",
                    "function": {
                        "name": "get_paper_details",
                        "arguments": json.dumps({"paper_id": "P001"}),
                    },
                }
            ],
            "error": None,
        },
        {
            "success": True,
            "model": "gpt-4o-mini",
            "content": "The lookup tool encountered an internal error and could not retrieve P001.",
            "tool_calls": [],
            "error": None,
        },
    ]

    def failing_tool(paper_id: str):
        raise RuntimeError("Simulated disk I/O failure")

    with patch.dict("src.tool_registry.TOOL_REGISTRY", {"get_paper_details": failing_tool}):
        agent = ResearchPaperAgent(llm_client=mock_llm, logger=logger)
        res = agent.run("Get details for P001.")

    assert res["success"] is True
    assert res["tool_calls"][0]["ok"] is False
    assert "Simulated disk I/O failure" in res["tool_calls"][0]["result"]["error"]


def test_agent_handles_llm_api_failure_and_empty_input(tmp_path):
    logger = ToolExecutionLogger(log_path=tmp_path / "calls.jsonl")
    mock_llm = MagicMock()
    mock_llm.complete_with_tools.return_value = {
        "success": False,
        "model": "gpt-4o-mini",
        "content": None,
        "tool_calls": [],
        "error": "Network error: Could not connect to OpenAI API.",
    }

    agent = ResearchPaperAgent(llm_client=mock_llm, logger=logger)

    empty_res = agent.run("   ")
    assert empty_res["success"] is False
    assert "non-empty string" in empty_res["error"]

    api_err_res = agent.run("Find RAG papers.")
    assert api_err_res["success"] is False
    assert "Network error" in api_err_res["error"]


def test_tool_execution_logger_writes_valid_jsonl(tmp_path):
    log_file = tmp_path / "tool_calls.jsonl"
    logger = ToolExecutionLogger(log_path=log_file)

    execute_tool("get_paper_details", json.dumps({"paper_id": "P004"}), logger=logger)
    execute_tool("get_paper_details", json.dumps({"paper_id": "P999"}), logger=logger)

    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2

    first = json.loads(lines[0])
    second = json.loads(lines[1])
    assert first["tool_name"] == "get_paper_details"
    assert first["ok"] is True
    assert first["error"] is None
    assert "timestamp" in first

    assert second["ok"] is False
    assert "not found" in second["error"].lower()


def test_tool_execution_logger_reads_recent_entries(tmp_path):
    log_file = tmp_path / "tool_calls.jsonl"
    logger = ToolExecutionLogger(log_path=log_file)

    execute_tool("get_paper_details", json.dumps({"paper_id": "P001"}), logger=logger)
    execute_tool("get_paper_details", json.dumps({"paper_id": "P002"}), logger=logger)
    execute_tool("get_paper_details", json.dumps({"paper_id": "P003"}), logger=logger)

    recent = logger.read_recent(limit=2)
    assert len(recent) == 2
    assert recent[0]["arguments"]["paper_id"] == "P002"
    assert recent[1]["arguments"]["paper_id"] == "P003"