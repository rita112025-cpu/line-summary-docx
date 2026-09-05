"""Shared report-generation workflow used by both CLI and desktop UI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config import LLMConfig
from .docx_builder import build_docx
from .parser import parse_line_chat
from .summarizer import FakeSummarizer, OpenAICompatibleSummarizer, Summarizer
from .validator import validate_docx


@dataclass(frozen=True)
class GenerationResult:
    output_path: Path
    message_count: int
    docx_reopen: bool
    message_count_match: bool


def generate_report(
    input_path: str,
    output_path: str,
    *,
    use_fake: bool = False,
    llm_config: LLMConfig | None = None,
    summarizer: Summarizer | None = None,
) -> GenerationResult:
    source = Path(input_path)
    output = Path(output_path)
    messages = parse_line_chat(str(source))
    if summarizer is None:
        summarizer = FakeSummarizer() if use_fake else OpenAICompatibleSummarizer(
            llm_config or LLMConfig.from_env()
        )
    summary = summarizer.summarize(messages)
    build_docx(messages, summary, str(output), source.name)
    validation = validate_docx(str(output), len(messages))
    if not validation.passed:
        raise RuntimeError("DOCX validation failed: " + "; ".join(validation.errors))
    return GenerationResult(
        output,
        len(messages),
        validation.docx_reopen,
        validation.message_count == len(messages),
    )
