import json
from typing import Any, Dict, List, Optional

from src.llm_client import LLMClient
from src.logger import ToolExecutionLogger
from src.tool_registry import TOOL_SCHEMAS, execute_tool

AGENT_SYSTEM_PROMPT = (
    "You are the Scholarly Research Paper & Document Finder Agent.\n"
    "Follow these strict rules:\n"
    "1. When the user asks to search for papers, inspect a paper's metadata/abstract, "
    "or check experimental metrics/datasets, ALWAYS select and call the appropriate tool.\n"
    "2. Never invent paper IDs, titles, authors, datasets, or benchmark numbers. "
    "Ground every factual claim strictly in returned tool outputs.\n"
    "3. If a tool returns an error, invalid argument feedback, or empty results, "
    "report that transparently to the user without guessing missing data.\n"
    "4. When the user asks a general conceptual question that does not require looking up "
    "papers in the repository (e.g., explaining zero-shot vs few-shot prompting), answer directly "
    "without calling any tools."
)


class ResearchPaperAgent:
    """C-level Tool-Using AI Agent with LLM-driven tool selection, validation, and logging."""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        logger: Optional[ToolExecutionLogger] = None,
        max_rounds: int = 3,
    ) -> None:
        self.llm_client = llm_client or LLMClient()
        self.logger = logger or ToolExecutionLogger()
        self.tools = TOOL_SCHEMAS
        self.max_rounds = max(1, max_rounds)

    def run(self, user_request: str) -> Dict[str, Any]:
        """Processes a user request through LLM tool selection, execution, and synthesis."""
        if not isinstance(user_request, str) or not user_request.strip():
            return {
                "success": False,
                "answer": None,
                "tool_calls": [],
                "error": "User request must be a non-empty string.",
            }

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": user_request.strip()},
        ]
        executed_records: List[Dict[str, Any]] = []

        for _ in range(self.max_rounds):
            turn = self.llm_client.complete_with_tools(
                messages=messages,
                tools=self.tools,
                tool_choice="auto",
            )

            if not turn["success"]:
                return {
                    "success": False,
                    "answer": None,
                    "tool_calls": executed_records,
                    "error": turn["error"],
                }

            requested_calls = turn["tool_calls"]
            if not requested_calls:
                return {
                    "success": True,
                    "answer": turn["content"] or "",
                    "tool_calls": executed_records,
                    "error": None,
                }

            messages.append(
                {
                    "role": "assistant",
                    "content": turn["content"],
                    "tool_calls": requested_calls,
                }
            )

            for call in requested_calls:
                tool_call_id = call["id"]
                tool_name = call["function"]["name"]
                raw_args = call["function"]["arguments"]

                execution = execute_tool(tool_name, raw_args, logger=self.logger)
                executed_records.append(
                    {
                        "tool_call_id": tool_call_id,
                        "tool_name": execution["tool_name"],
                        "arguments": execution["arguments"],
                        "ok": execution["ok"],
                        "duration_ms": execution["duration_ms"],
                        "result": execution["result"],
                    }
                )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "name": tool_name,
                        "content": json.dumps(execution["result"], ensure_ascii=False),
                    }
                )

        # Force final grounded synthesis if max tool rounds were reached
        final_turn = self.llm_client.complete_with_tools(
            messages=messages,
            tools=self.tools,
            tool_choice="none",
        )

        if not final_turn["success"]:
            return {
                "success": False,
                "answer": None,
                "tool_calls": executed_records,
                "error": final_turn["error"],
            }

        return {
            "success": True,
            "answer": final_turn["content"] or "",
            "tool_calls": executed_records,
            "error": None,
        }