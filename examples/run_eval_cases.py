from __future__ import annotations

import json
import sys
from pathlib import Path

# Allow `python examples/run_eval_cases.py` from the repo root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_talent.eval_runner import run_eval_cases


def main() -> None:
    case_path = Path(__file__).resolve().parent.parent / "eval_cases" / "pipeline" / "workflow_cases.json"
    results = run_eval_cases(case_path)
    print(json.dumps([item.model_dump() for item in results], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
