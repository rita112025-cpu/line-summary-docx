from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from abc import ABC, abstractmethod

from config import LLMConfig
from .models import Message, SummaryResult, TaskItem

SYSTEM_PROMPT = """你正在整理工作用途的 LINE 對話。只能依據提供的對話內容整理。
禁止杜撰負責人、日期、期限、狀態；禁止把建議當成決議或把推測當成事實。
若資訊不存在，使用「未提及」。待辦事項只有在對話存在明確指派、明確承諾或明確要求執行時才可列入。
請保留可供人工追溯的語意，不要過度摘要。只輸出符合以下結構的 JSON，不要 markdown：
{"summary":"string","decisions":["string"],"tasks":[{"task":"string","owner":"string","deadline":"string","status":"string"}],"blockers":["string"],"next_steps":["string"]}"""


class SummarizerError(RuntimeError):
    pass


class Summarizer(ABC):
    @abstractmethod
    def summarize(self, messages: list[Message]) -> SummaryResult:
        raise NotImplementedError


def _parse_result(raw: str) -> SummaryResult:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SummarizerError("LLM returned invalid JSON.") from exc
    required = {"summary", "decisions", "tasks", "blockers", "next_steps"}
    if not isinstance(value, dict) or not required.issubset(value):
        raise SummarizerError("LLM JSON schema is incomplete.")
    if not isinstance(value["summary"], str) or any(not isinstance(value[k], list) for k in required - {"summary"}):
        raise SummarizerError("LLM JSON schema has invalid field types.")
    tasks: list[TaskItem] = []
    for item in value["tasks"]:
        if not isinstance(item, dict) or not {"task", "owner", "deadline", "status"}.issubset(item):
            raise SummarizerError("LLM task schema is incomplete.")
        if any(not isinstance(item[k], str) for k in ("task", "owner", "deadline", "status")):
            raise SummarizerError("LLM task schema has invalid field types.")
        tasks.append(TaskItem(item["task"], item["owner"] or "未提及", item["deadline"] or "未提及", item["status"] or "未提及"))
    if any(any(not isinstance(x, str) for x in value[k]) for k in ("decisions", "blockers", "next_steps")):
        raise SummarizerError("LLM JSON list fields must contain strings.")
    return SummaryResult(value["summary"], value["decisions"], tasks, value["blockers"], value["next_steps"])


class OpenAICompatibleSummarizer(Summarizer):
    def __init__(self, config: LLMConfig):
        self.config = config

    def summarize(self, messages: list[Message]) -> SummaryResult:
        conversation = "\n".join(
            f"{m.date or ''} {m.time or ''} {m.sender}: {m.text}".strip() for m in messages
        )
        payload = json.dumps({
            "model": self.config.model,
            "temperature": 0,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": conversation}],
            "response_format": {"type": "json_object"},
        }, ensure_ascii=False).encode("utf-8")
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        request = urllib.request.Request(url, data=payload, method="POST", headers={
            "Authorization": f"Bearer {self.config.api_key}", "Content-Type": "application/json"
        })
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            raw = body["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc:
            raise SummarizerError(f"LLM HTTP error ({exc.code}).") from exc
        except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
            raise SummarizerError("LLM request failed or timed out.") from exc
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise SummarizerError("LLM response format is invalid.") from exc
        return _parse_result(raw)


class FakeSummarizer(Summarizer):
    """Deterministic implementation intended only for tests and local smoke tests."""

    def summarize(self, messages: list[Message]) -> SummaryResult:
        return SummaryResult(
            summary="團隊討論 API 錯誤處理、測試案例、文件整理與測試資料不足。",
            decisions=[],
            tasks=[TaskItem("補三個失敗案例", "使用者B", "15:00 前", "未提及")],
            blockers=["測試資料不足，需要產品端提供兩筆異常樣本。"],
            next_steps=["完成後整理成文件，標出風險與下一步。"],
        )
