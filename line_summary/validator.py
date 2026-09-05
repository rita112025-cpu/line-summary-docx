from __future__ import annotations

from pathlib import Path

from docx import Document

from .docx_builder import SECTIONS
from .models import ValidationResult


def validate_docx(path: str, expected_message_count: int | None = None) -> ValidationResult:
    target = Path(path)
    errors: list[str] = []
    if not target.exists():
        return ValidationResult(False, ["File does not exist."])
    if target.stat().st_size <= 0:
        return ValidationResult(False, ["File is empty."])
    try:
        document = Document(target)
    except Exception:
        return ValidationResult(False, ["DOCX cannot be reopened."], docx_reopen=False)
    headings = {p.text for p in document.paragraphs if p.style.name.startswith("Heading")}
    missing = [name for name in SECTIONS if name not in headings]
    if missing:
        errors.append("Missing sections: " + ", ".join(missing))
    raw_tables = [t for t in document.tables if [c.text for c in t.rows[0].cells] == ["日期", "時間", "發言者", "訊息"]]
    count = len(raw_tables[0].rows) - 1 if raw_tables else 0
    if not raw_tables:
        errors.append("Raw message table is missing.")
    if expected_message_count is not None and count != expected_message_count:
        errors.append(f"Message count mismatch: expected {expected_message_count}, got {count}.")
    task_tables = [t for t in document.tables if [c.text for c in t.rows[0].cells] == ["工作", "負責人", "時限", "狀態"]]
    has_no_tasks_text = any(p.text == "目前未辨識到明確待辦事項" for p in document.paragraphs)
    if not task_tables and not has_no_tasks_text:
        errors.append("Task table headers are invalid or missing.")
    return ValidationResult(not errors, errors, count, True)
