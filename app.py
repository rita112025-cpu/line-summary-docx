from __future__ import annotations

import argparse
import sys
from pathlib import Path

from line_summary.parser import LineParseError
from line_summary.summarizer import SummarizerError
from line_summary.workflow import generate_report


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="將 LINE 匯出文字整理為可編輯 DOCX")
    parser.add_argument("input", help="LINE 匯出的 .txt 路徑")
    parser.add_argument("--output", help="輸出 .docx 路徑")
    parser.add_argument("--fake", action="store_true", help="僅供測試：使用固定摘要，不呼叫 LLM")
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    source = Path(args.input)
    output = Path(args.output) if args.output else Path("output") / f"{source.stem}_summary.docx"
    try:
        result = generate_report(str(source), str(output), use_fake=args.fake)
    except (LineParseError, SummarizerError, OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print("PASS")
    print(f"messages={result.message_count}")
    print(f"docx_reopen={'PASS' if result.docx_reopen else 'FAIL'}")
    print(f"message_count_match={'PASS' if result.message_count_match else 'FAIL'}")
    print(f"output={result.output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
