import json
import sys
from typing import Any, Dict, List

from src.agent import ResearchPaperAgent

DEMO_REQUESTS: List[str] = [
    "Find research papers about RAG published from 2024 onwards.",
    "What datasets and quantitative metrics are reported in paper P002, and who are the authors?",
    "Show me the abstract and benchmark metrics for paper P999.",
    "Explain the difference between zero-shot prompting and few-shot prompting in two sentences.",
]


def print_agent_result(query: str, result: Dict[str, Any]) -> None:
    print(f"\nUser Query: {query}")
    print("-" * 72)
    if not result["success"]:
        print(f"[Agent Error] {result['error']}")
        print("=" * 72)
        return

    tool_calls = result.get("tool_calls", [])
    if tool_calls:
        print(f"Tools Selected & Executed ({len(tool_calls)}):")
        for tc in tool_calls:
            args_str = json.dumps(tc["arguments"], ensure_ascii=False)
            print(
                f"  -> {tc['tool_name']}({args_str}) | ok={tc['ok']} | {tc['duration_ms']} ms"
            )
    else:
        print("Tools Selected & Executed: None (direct LLM answer)")

    print("\nFinal Answer:")
    print(result["answer"])
    print("=" * 72)


def run_interactive(agent: ResearchPaperAgent) -> None:
    print("=== Research Paper Agent (Interactive Defense Mode) ===")
    print("Type a question and press Enter. Type 'exit' or 'quit' to stop.\n")
    while True:
        try:
            query = input("You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not query:
            continue
        if query.lower() in ("exit", "quit"):
            print("Goodbye.")
            break

        result = agent.run(query)
        print_agent_result(query, result)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--logs":
        from src.logger import ToolExecutionLogger

        limit = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 10
        entries = ToolExecutionLogger().read_recent(limit=limit)
        print(f"=== Recent Tool Execution Logs (showing {len(entries)}) ===")
        for entry in entries:
            print(json.dumps(entry, ensure_ascii=False))
        return

    try:
        agent = ResearchPaperAgent()
    except ValueError as err:
        print(f"[Configuration Error] {err}")
        sys.exit(1)

    if len(sys.argv) > 1 and sys.argv[1] in ("--interactive", "-i"):
        run_interactive(agent)
    elif len(sys.argv) > 1:
        custom_query = " ".join(sys.argv[1:]).strip()
        result = agent.run(custom_query)
        print_agent_result(custom_query, result)
    else:
        print("=== Research Paper Agent -- C-Level Evaluation Demo ===")
        for query in DEMO_REQUESTS:
            result = agent.run(query)
            print_agent_result(query, result)
        print(f"\nTool execution logs saved to: {agent.logger.log_path}")


if __name__ == "__main__":
    main()