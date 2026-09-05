from docx import Document

from line_summary.docx_builder import build_docx
from line_summary.models import Message, SummaryResult, TaskItem
from line_summary.validator import validate_docx


def _messages():
    return [Message("2026/09/05", "09:10", "使用者A", "中文訊息")]


def test_docx_creation(tmp_path):
    path = tmp_path / "result.docx"
    build_docx(_messages(), SummaryResult("摘要"), str(path), "sample.txt")
    assert path.exists() and path.stat().st_size > 0


def test_docx_reopen(tmp_path):
    path = tmp_path / "result.docx"
    build_docx(_messages(), SummaryResult("摘要"), str(path))
    assert Document(path).paragraphs[0].text == "LINE 對話整理報告"
    assert validate_docx(str(path), 1).docx_reopen


def test_message_count(tmp_path):
    path = tmp_path / "result.docx"
    messages = _messages() * 3
    build_docx(messages, SummaryResult("摘要"), str(path))
    result = validate_docx(str(path), 3)
    assert result.passed
    assert result.message_count == 3


def test_missing_owner(tmp_path):
    path = tmp_path / "result.docx"
    build_docx(_messages(), SummaryResult("摘要", tasks=[TaskItem("工作", "", "明天", "未提及")]), str(path))
    assert any("未提及" in cell.text for table in Document(path).tables for row in table.rows for cell in row.cells)


def test_missing_deadline(tmp_path):
    path = tmp_path / "result.docx"
    build_docx(_messages(), SummaryResult("摘要", tasks=[TaskItem("工作", "使用者B", "", "未提及")]), str(path))
    task_table = Document(path).tables[0]
    assert task_table.rows[1].cells[2].text == "未提及"
