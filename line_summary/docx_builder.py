from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

from .models import Message, SummaryResult

SECTIONS = ("文件資訊", "對話摘要", "重要決議", "待辦事項", "問題／卡點", "下一步", "原始訊息紀錄")


def _set_cell_text(cell, value: str) -> None:
    cell.text = value
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(11)
            run._element.get_or_add_rPr().get_or_add_rFonts().set(
                qn("w:eastAsia"), "Microsoft JhengHei"
            )


def _add_list(document: Document, values: list[str], empty_text: str) -> None:
    if not values:
        document.add_paragraph(empty_text)
    else:
        for value in values:
            document.add_paragraph(value, style="List Bullet")


def build_docx(messages: list[Message], summary: SummaryResult, output_path: str, source_name: str = "未提及") -> None:
    if not messages:
        raise ValueError("Cannot build DOCX without messages.")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    normal = document.styles["Normal"]
    normal.font.size = Pt(11)
    normal.font.name = "Microsoft JhengHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft JhengHei")
    document.add_heading("LINE 對話整理報告", level=1)

    document.add_heading(SECTIONS[0], level=2)
    for label, value in (("文件名稱", path.name), ("產生時間", datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")), ("來源檔案名稱", source_name), ("訊息筆數", str(len(messages)))):
        document.add_paragraph(f"{label}：{value}")
    document.add_heading(SECTIONS[1], level=2)
    document.add_paragraph(summary.summary or "未提及")
    document.add_heading(SECTIONS[2], level=2)
    _add_list(document, summary.decisions, "目前未辨識到明確決議")
    document.add_heading(SECTIONS[3], level=2)
    if summary.tasks:
        table = document.add_table(rows=1, cols=4)
        table.autofit = True
        for cell, title in zip(table.rows[0].cells, ("工作", "負責人", "時限", "狀態")):
            _set_cell_text(cell, title)
        for task in summary.tasks:
            cells = table.add_row().cells
            for cell, value in zip(cells, (task.task, task.owner or "未提及", task.deadline or "未提及", task.status or "未提及")):
                _set_cell_text(cell, value)
    else:
        document.add_paragraph("目前未辨識到明確待辦事項")
    document.add_heading(SECTIONS[4], level=2)
    _add_list(document, summary.blockers, "目前未辨識到問題或卡點")
    document.add_heading(SECTIONS[5], level=2)
    _add_list(document, summary.next_steps, "目前未辨識到下一步")
    document.add_heading(SECTIONS[6], level=2)
    raw = document.add_table(rows=1, cols=4)
    raw.autofit = True
    for cell, title in zip(raw.rows[0].cells, ("日期", "時間", "發言者", "訊息")):
        _set_cell_text(cell, title)
    for message in messages:
        cells = raw.add_row().cells
        for cell, value in zip(cells, (message.date or "", message.time or "", message.sender, message.text)):
            _set_cell_text(cell, value)
    try:
        document.save(path)
    except (OSError, PermissionError) as exc:
        raise OSError("Unable to write DOCX output.") from exc
