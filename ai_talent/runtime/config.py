from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Literal

LLMMode = Literal["rule", "deepseek"]


@dataclass(frozen=True)
class RuntimeConfig:
    """Execution settings carried alongside graph runs."""

    llm_mode: LLMMode = "deepseek"
    allow_provider_fallback: bool = False
    thread_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    locale: str = "en"
    enable_trace: bool = False
    memory_summary: str = ""
    memory_facts: tuple[str, ...] = ()

    def as_runnable_config(self) -> dict[str, Any]:
        return {
            "configurable": {
                "thread_id": self.thread_id,
                "run_id": self.run_id,
                "llm_mode": self.llm_mode,
                "allow_provider_fallback": self.allow_provider_fallback,
                "locale": self.locale,
                "enable_trace": self.enable_trace,
            }
        }
