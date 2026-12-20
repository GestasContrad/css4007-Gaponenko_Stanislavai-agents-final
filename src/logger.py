import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "tool_calls.jsonl"


class ToolExecutionLogger:
    """Records structured JSONL logs for every tool invocation without storing secrets."""

    def __init__(self, log_path: Optional[Path] = None) -> None:
        self.log_path = Path(log_path) if log_path else DEFAULT_LOG_PATH

    def log(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        ok: bool,
        duration_ms: float,
        result: Dict[str, Any],
    ) -> Dict[str, Any]:
        error_msg = result.get("error") if isinstance(result, dict) else None
        summary = self._summarize_result(result)

        entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool_name": tool_name,
            "arguments": arguments,
            "ok": ok,
            "duration_ms": round(duration_ms, 2),
            "result_summary": summary,
            "error": error_msg,
        }

        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            # Logging failures must never crash tool execution
            pass

        return entry

    @staticmethod
    def _summarize_result(result: Any) -> str:
        if not isinstance(result, dict):
            return str(result)[:120]
        if "error" in result:
            return f"Error: {result['error']}"
        if "count" in result and "results" in result:
            return f"Matched {result['count']} paper(s)"
        if "paper_id" in result and "metrics" in result:
            return f"Extracted {len(result['metrics'])} metric(s) for {result['paper_id']}"
        if "paper_id" in result and "title" in result:
            return f"Retrieved details for {result['paper_id']}"
        return "Completed"

    def read_recent(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Reads the most recent JSONL tool execution log entries."""
        if not self.log_path.exists() or limit <= 0:
            return []
        try:
            lines = self.log_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []

        entries: List[Dict[str, Any]] = []
        for line in lines[-limit:]:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return entries