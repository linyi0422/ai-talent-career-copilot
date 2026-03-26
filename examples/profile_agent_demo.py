from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

# Allow `python examples/profile_agent_demo.py` from the repo root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_talent.profile_agent import ProfileInterviewAgent


def main() -> None:
    agent = ProfileInterviewAgent(llm_mode="deepseek")
    thread_id = str(uuid.uuid4())
    turn = agent.start(thread_id)

    while turn.status == "awaiting_user":
        print(f"\nAgent: {turn.message}\n")
        try:
            user_input = input("You: ").strip()
        except EOFError:
            print("\nInput closed. Exiting demo with the latest in-memory state.")
            break
        if not user_input:
            user_input = "我们先到这里。"
        turn = agent.reply(thread_id, user_input)

    if turn.status == "completed":
        print("\nFinal profile packet:")
        print(json.dumps(turn.profile_packet, ensure_ascii=False, indent=2))
    else:
        print("\nLatest state snapshot:")
        print(json.dumps(turn.state, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
