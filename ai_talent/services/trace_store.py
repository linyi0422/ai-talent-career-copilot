from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


class TraceEvent(BaseModel):
    thread_id: str
    run_id: str
    step_index: int
    node_name: str
    event_type: Literal["node_entry", "node_exit", "interrupt", "resume"]
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    before_state_snapshot: dict[str, Any] | None = None
    after_state_snapshot: dict[str, Any] | None = None
    state_patch: dict[str, Any] | None = None
    route_decision: str | None = None
    llm_call_metadata: dict[str, Any] | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)


class LocalTraceStore:
    def __init__(self, base_dir: str | Path = ".tmp/traces") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _get_path(self, thread_id: str) -> Path:
        return self.base_dir / f"{thread_id}.jsonl"

    def append(self, event: TraceEvent) -> None:
        path = self._get_path(event.thread_id)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(event.model_dump_json() + "\n")

    def get_timeline(self, thread_id: str) -> list[TraceEvent]:
        path = self._get_path(thread_id)
        if not path.exists():
            return []
        events: list[TraceEvent] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    events.append(TraceEvent.model_validate_json(line))
        return events

    def get_latest_state(self, thread_id: str) -> dict[str, Any] | None:
        events = self.get_timeline(thread_id)
        for event in reversed(events):
            if event.after_state_snapshot:
                return event.after_state_snapshot
        return None
