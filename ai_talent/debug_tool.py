from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .services.trace_store import LocalTraceStore, TraceEvent

class DebugTool:
    """
    基于 Trace 日志的工程调试工具，提供可视化和健康分析。
    """
    def __init__(self, trace_dir: str = ".tmp/traces"):
        self.store = LocalTraceStore(base_dir=trace_dir)

    def show_timeline(self, thread_id: str):
        events = self.store.get_timeline(thread_id)
        if not events:
            print(f"No traces found for thread: {thread_id}")
            return

        print(f"\n{'='*20} EXECUTION TIMELINE: {thread_id} {'='*20}")
        for event in events:
            timestamp = event.timestamp.split("T")[-1][:8]
            print(f"[{timestamp}] NODE: {event.node_name:20} TYPE: {event.event_type}")
            
            # 高亮内部独白
            monologue = event.llm_call_metadata.get("internal_monologue") if event.llm_call_metadata else None
            if monologue:
                print(f"  🧠 THOUGHT: {monologue}")
            
            # 显示状态变更
            if event.state_patch:
                print(f"  📝 PATCH: {json.dumps(event.state_patch, ensure_ascii=False)}")
        print(f"{'='*60}\n")

    def inspect_latest(self):
        # 查找最近修改的 trace 文件
        trace_files = list(Path(".tmp/traces").glob("*.jsonl"))
        if not trace_files:
            print("No traces available.")
            return
        
        latest_file = max(trace_files, key=lambda p: p.stat().st_mtime)
        self.show_timeline(latest_file.stem)

if __name__ == "__main__":
    import sys
    tool = DebugTool()
    if len(sys.argv) > 1:
        tool.show_timeline(sys.argv[1])
    else:
        tool.inspect_latest()
