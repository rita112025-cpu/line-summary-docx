from pathlib import Path

from line_summary.summarizer import FakeSummarizer
from line_summary.validator import validate_docx
from line_summary.workflow import generate_report


def test_generate_report_for_ui_and_cli(tmp_path):
    fixture = Path(__file__).parent / "fixtures" / "sample_line.txt"
    output = tmp_path / "ui-report.docx"
    result = generate_report(str(fixture), str(output), summarizer=FakeSummarizer())
    assert result.message_count == 4
    assert result.docx_reopen
    assert result.message_count_match
    assert validate_docx(str(output), 4).passed
