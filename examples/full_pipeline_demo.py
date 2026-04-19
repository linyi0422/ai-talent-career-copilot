from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

# Allow `python examples/full_pipeline_demo.py` from the repo root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_talent.eval_runner import build_profile_packet_from_answers
from ai_talent.product_workflow import AITalentProductWorkflow
from ai_talent.product_report import AITalentReportAssembler


def load_cases(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_full_pipeline(case: dict) -> dict:
    """Run: answers -> profile_packet -> product_workflow -> report."""
    profile_packet = build_profile_packet_from_answers(
        case["answers"],
        profile_llm_mode=case.get("profile_llm_mode", "rule"),
    )
    workflow = AITalentProductWorkflow(llm_mode=case.get("product_workflow_mode", "rule"))
    workflow_result = workflow.run(profile_packet=profile_packet)

    assembler = AITalentReportAssembler()
    report = assembler.assemble(
        intake_packet=workflow_result.get("intake_packet", {}),
        narrative_packet_v2=workflow_result.get("narrative_packet_v2", {}),
        workplace_strength_packet=workflow_result.get("workplace_strength_packet", {}),
        creator_strength_packet_v2=workflow_result.get("creator_strength_packet_v2", {}),
    )

    return {
        "case_id": case["case_id"],
        "description": case.get("description", ""),
        "profile_packet": profile_packet,
        "workflow_result": workflow_result,
        "report": report.model_dump(),
    }


def main() -> None:
    case_path = ROOT / "eval_cases" / "pipeline" / "full_pipeline_cases.json"
    cases = load_cases(case_path)

    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for case in cases:
        case_id = case["case_id"]
        print(f"\n{'='*60}")
        print(f"Running: {case_id}")
        print(f"  {case.get('description', '')}")
        print(f"{'='*60}")

        result = run_full_pipeline(case)
        report = result["report"]

        # Save full result (JSON)
        result_path = output_dir / f"{case_id}_{timestamp}.json"
        result_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # Print report summary
        print(f"\n  Title: {report['title']}")
        print(f"  Executive Summary: {report['executive_summary'][:100]}...")
        print(f"  Workplace Strengths: {len(report['workplace_strengths'])} items")
        print(f"  Creator Strengths: {len(report['creator_strengths'])} items")
        print(f"  Direction Signals: {report['direction_signals']}")
        print(f"  Saved to: {result_path}")

    print(f"\n{'='*60}")
    print(f"Done. All reports saved to: {output_dir}")


if __name__ == "__main__":
    main()
