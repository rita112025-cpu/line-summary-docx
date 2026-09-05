"""Application configuration loaded exclusively from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMConfig:
    api_key: str
    base_url: str
    model: str
    timeout: float = 60.0

    @classmethod
    def from_env(cls) -> "LLMConfig":
        values = {
            "api_key": os.getenv("LLM_API_KEY", "").strip(),
            "base_url": os.getenv("LLM_BASE_URL", "").strip(),
            "model": os.getenv("LLM_MODEL", "").strip(),
        }
        if not all(values.values()):
            raise ValueError("LLM configuration is missing.")
        try:
            timeout = float(os.getenv("LLM_TIMEOUT", "60"))
        except ValueError as exc:
            raise ValueError("LLM_TIMEOUT must be a number.") from exc
        return cls(**values, timeout=timeout)
