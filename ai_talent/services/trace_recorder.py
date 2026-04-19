from __future__ import annotations

from .trace_store import LocalTraceStore, TraceEvent


class TraceRecorder:
    """Sidecar recorder for graph execution timelines."""

    def __init__(self, thread_id: str, run_id: str):
        self.thread_id = thread_id
        self.run_id = run_id
        self.step_counter = 0
        self.store = LocalTraceStore()

    def record(self, node_name: str, before: dict, after: dict, metadata: dict | None = None) -> None:
        try:
            event = TraceEvent(
                thread_id=self.thread_id,
                run_id=self.run_id,
                step_index=self.step_counter,
                node_name=node_name,
                event_type="node_exit",
                state_patch=self._calculate_patch(before, after),
                route_decision=(metadata or {}).get("route_decision"),
                llm_call_metadata={**(metadata or {}), "internal_monologue": self._extract_monologue(after)},
            )
            self.store.append(event)
            self.step_counter += 1
        except Exception:
            pass

    def _calculate_patch(self, before: dict, after: dict) -> dict:
        patch: dict = {}
        for key, value in after.items():
            if key not in before or before[key] != value:
                if isinstance(value, list) and value:
                    patch[key] = {"type": "list_append", "item": value[-1]}
                else:
                    patch[key] = value
        return patch

    def _extract_monologue(self, state: dict) -> str | None:
        return state.get("latest_extraction", {}).get("internal_monologue")
