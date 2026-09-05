from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Message:
    date: str | None
    time: str | None
    sender: str
    text: str


@dataclass
class TaskItem:
    task: str
    owner: str
    deadline: str
    status: str


@dataclass
class SummaryResult:
    summary: str
    decisions: list[str] = field(default_factory=list)
    tasks: list[TaskItem] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)


@dataclass
class ValidationResult:
    passed: bool
    errors: list[str] = field(default_factory=list)
    message_count: int = 0
    docx_reopen: bool = False
