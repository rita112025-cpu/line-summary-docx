from pathlib import Path

from line_summary.parser import parse_line_chat

FIXTURE = Path(__file__).parent / "fixtures" / "sample_line.txt"


def test_parser_basic():
    messages = parse_line_chat(str(FIXTURE))
    assert len(messages) == 4
    assert messages[0].date == "2026/09/05"
    assert messages[0].time == "09:10"
    assert messages[0].sender == "使用者A"


def test_parser_multiline(tmp_path):
    source = tmp_path / "multi.txt"
    source.write_text("09:10\t使用者A\t第一行\n第二行\n", encoding="utf-8")
    assert parse_line_chat(str(source))[0].text == "第一行\n第二行"


def test_parser_unknown_line(tmp_path):
    source = tmp_path / "unknown.txt"
    source.write_text("無法辨識的開頭\n09:10 使用者B 後續訊息\n", encoding="utf-8")
    messages = parse_line_chat(str(source))
    assert messages[0].sender == "unparsed"
    assert messages[0].text == "無法辨識的開頭"
    assert messages[1].sender == "使用者B"
