from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .eval_runner import build_profile_packet_from_answers
from .product_evaluation import evaluate_product_workflow_output
from .product_workflow import AITalentProductWorkflow
from .evaluation import WorkflowEvalResult


class ProductEvalCase(BaseModel):
    case_id: str
    description: str
    answers: list[str] = Field(default_factory=list)
    profile_llm_mode: str = "rule"
    product_workflow_mode: str = "rule"
    min_overall_ratio: float = 0.75
    required_packets: list[str] = Field(
        default_factory=lambda: [
            "intake_packet",
            "narrative_packet_v2",
            "workplace_strength_packet",
            "creator_strength_packet_v2",
        ]
    )
    required_markers: list[str] = Field(default_factory=list)


class ProductEvalCaseResult(BaseModel):
    case_id: str
    passed: bool
    workflow_result: dict[str, Any]
    evaluation: WorkflowEvalResult
    failures: list[str] = Field(default_factory=list)


def load_product_eval_cases(path: str | Path) -> list[ProductEvalCase]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return [ProductEvalCase.model_validate(item) for item in raw]


def run_product_eval_case(case: ProductEvalCase) -> ProductEvalCaseResult:
    profile_packet = build_profile_packet_from_answers(
        case.answers,
        profile_llm_mode=case.profile_llm_mode,
    )
    workflow = AITalentProductWorkflow(llm_mode=case.product_workflow_mode)
    workflow_result = workflow.run(profile_packet=profile_packet)
    evaluation = evaluate_product_workflow_output(workflow_result)

    failures: list[str] = []
    if evaluation.overall_score < int(evaluation.max_score * case.min_overall_ratio):
        failures.append("overall_score_below_threshold")
    for packet_name in case.required_packets:
        if packet_name not in workflow_result:
            failures.append(f"missing_{packet_name}")
    joined_text = json.dumps(workflow_result, ensure_ascii=False)
    for marker in case.required_markers:
        if marker not in joined_text:
            failures.append(f"missing_marker:{marker}")

    return ProductEvalCaseResult(
        case_id=case.case_id,
        passed=not failures and evaluation.passed,
        workflow_result=workflow_result,
        evaluation=evaluation,
        failures=failures,
    )


def run_product_eval_cases(path: str | Path) -> list[ProductEvalCaseResult]:
    return [run_product_eval_case(case) for case in load_product_eval_cases(path)]
