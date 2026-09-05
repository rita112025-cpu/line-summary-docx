from __future__ import annotations

import re
from pathlib import Path

from .models import Message

DATE_RE = re.compile(r"^(\d{4}[/-]\d{1,2}[/-]\d{1,2})(?:\s*[（(][^）)]*[）)])?$")
TAB_MESSAGE_RE = re.compile(r"^(\d{1,2}:\d{2})\t([^\t]+)\t(.*)$")
SPACE_MESSAGE_RE = re.compile(r"^(\d{1,2}:\d{2})\s+(\S+)\s+(.+)$")
ENCODINGS = ("utf-8-sig", "utf-8", "cp950", "big5")


class LineParseError(ValueError):
    pass


def _read_text(path: Path) -> str:
    if not path.exists() or not path.is_file():
        raise LineParseError("Input file does not exist.")
    if path.stat().st_size == 0:
        raise LineParseError("Input file is empty.")
    data = path.read_bytes()
    for encoding in ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise LineParseError("Unable to decode input file (tried utf-8-sig, utf-8, cp950, big5).")


def parse_line_chat(path: str) -> list[Message]:
    text = _read_text(Path(path))
    messages: list[Message] = []
    current_date: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip("\ufeff\r\n")
        if not line.strip():
            continue
        date_match = DATE_RE.match(line.strip())
        if date_match:
            current_date = date_match.group(1)
            continue
        match = TAB_MESSAGE_RE.match(line) or SPACE_MESSAGE_RE.match(line.strip())
        if match:
            messages.append(Message(current_date, match.group(1), match.group(2).strip(), match.group(3)))
        elif messages:
            messages[-1].text += "\n" + line
        else:
            messages.append(Message(current_date, None, "unparsed", line))

    if not messages:
        raise LineParseError("No messages could be parsed from input file.")
    return messages
