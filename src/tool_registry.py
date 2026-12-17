import json
import time
from typing import Any, Callable, Dict, List, Optional

from src.logger import ToolExecutionLogger
from src.schemas import validate_tool_args
from src.tools import extract_key_metrics, get_paper_details, search_papers

TOOL_REGISTRY: Dict[str, Callable[..., Dict[str, Any]]] = {
    "search_papers": search_papers,
    "get_paper_details": get_paper_details,
    "extract_key_metrics": extract_key_metrics,
}

TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_papers",
            "description": (
                "Search the local academic paper repository by keyword (title, topic, abstract, or author) "
                "and an optional minimum publication year."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search keyword or phrase, e.g., 'RAG', 'agent', 'ReAct', 'benchmark'.",
                    },
                    "year_from": {
                        "type": "integer",
                        "description": "Minimum publication year (inclusive, 1900-2030). Defaults to 2020.",
                    },
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_paper_details",
            "description": (
                "Retrieve full bibliographic metadata (title, authors, year, venue, topic, and abstract) "
                "for a specific paper using its unique paper_id (e.g., 'P001', 'P004')."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "paper_id": {
                        "type": "string",
                        "description": "Unique paper identifier in the format 'P001' through 'P010'.",
                    },
                },
                "required": ["paper_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_key_metrics",
            "description": (
                "Extract experimental datasets, quantitative benchmark metrics, and the main research finding "
                "for a specific paper using its unique paper_id."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "paper_id": {
                        "type": "string",
                        "description": "Unique paper identifier in the format 'P001' through 'P010'.",
                    },
                },
                "required": ["paper_id"],
                "additionalProperties": False,
            },
        },
    },
]


def execute_tool(
    tool_name: str,
    raw_arguments: Any,
    logger: Optional[ToolExecutionLogger] = None,
) -> Dict[str, Any]:
    """Parses, validates, executes, and logs a registered tool function."""
    start = time.perf_counter()
    active_logger = logger or ToolExecutionLogger()

    def _finalize(ok: bool, args: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        duration_ms = (time.perf_counter() - start) * 1000.0
        log_entry = active_logger.log(
            tool_name=tool_name,
            arguments=args,
            ok=ok,
            duration_ms=duration_ms,
            result=result,
        )
        return {
            "ok": ok,
            "tool_name": tool_name,
            "arguments": args,
            "result": result,
            "duration_ms": log_entry["duration_ms"],
        }

    if tool_name not in TOOL_REGISTRY:
        return _finalize(False, {}, {"error": f"Unknown tool: '{tool_name}'."})

    if isinstance(raw_arguments, str):
        try:
            parsed_args = json.loads(raw_arguments) if raw_arguments.strip() else {}
        except json.JSONDecodeError as exc:
            return _finalize(False, {}, {"error": f"Malformed JSON tool arguments: {exc}"})
    elif isinstance(raw_arguments, dict):
        parsed_args = raw_arguments
    else:
        return _finalize(
            False, {}, {"error": "Tool arguments must be a JSON string or dictionary."}
        )

    if not isinstance(parsed_args, dict):
        return _finalize(False, {}, {"error": "Parsed tool arguments must be a JSON object."})

    is_valid, validation_error = validate_tool_args(tool_name, parsed_args)
    if not is_valid:
        return _finalize(False, parsed_args, {"error": validation_error})

    try:
        tool_fn = TOOL_REGISTRY[tool_name]
        result = tool_fn(**parsed_args)
        has_error = isinstance(result, dict) and "error" in result
        return _finalize(not has_error, parsed_args, result)
    except TypeError as exc:
        return _finalize(
            False,
            parsed_args,
            {"error": f"Unexpected arguments for tool '{tool_name}': {exc}"},
        )
    except Exception as exc:
        return _finalize(
            False,
            parsed_args,
            {"error": f"Tool execution error in '{tool_name}': {exc}"},
        )