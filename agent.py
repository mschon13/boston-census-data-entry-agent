"""Agent orchestration for the Boston Census Data Entry prototype."""

from __future__ import annotations

from typing import Any

from tools import classify_status, export_record, extract_fields, validate_record


class CensusEntryAgent:
    """A small tool-using agent with an explicit loop and audit trail."""

    def __init__(self, max_steps: int = 3):
        self.max_steps = max_steps

    def run(self, form_text: str) -> dict[str, Any]:
        audit = []
        record: dict[str, Any] = {}
        issues: list[dict[str, str]] = []

        for step in range(1, self.max_steps + 1):
            if not record:
                record = extract_fields(form_text)
                audit.append({"step": step, "tool": "extract_fields", "result": "Fields extracted"})

            issues = validate_record(record)
            audit.append({"step": step, "tool": "validate_record", "result": f"{len(issues)} issue(s) found"})

            blocking = [issue for issue in issues if issue["severity"] == "error"]
            if not issues:
                audit.append({"step": step, "tool": "export_record", "result": "approved"})
                return {"status": "approved", "record": export_record(record), "issues": [], "audit": audit, "exported": True}

            # A production version could use an LLM or OCR re-read here. The
            # prototype stops safely instead of guessing and makes the review
            # reason visible before anything can be exported.
            status = classify_status(issues)
            result = "Blocking issue requires review" if blocking else "Non-blocking uncertainty requires confirmation before export"
            audit.append({"step": step, "tool": "human_review_queue", "result": result})
            return {"status": status, "record": export_record(record), "issues": issues, "audit": audit, "exported": False}

        return {"status": "needs_review", "record": export_record(record), "issues": issues, "audit": audit, "exported": False}

