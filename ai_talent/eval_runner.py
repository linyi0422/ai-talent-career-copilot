from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .evaluation import WorkflowEvalResult, evaluate_workflow_output
from .profile_agent import ProfileInterviewAgent
from .backend_workflow import TalentBackendWorkflow


class EvalCase(BaseModel):
    case_id: str
    description: str
    answers: list[str] = Field(default_factory=list)
    profile_llm_mode: str = "rule"
    workflow_llm_mode: str = "rule"
    min_overall_ratio: float = 0.75
    required_packets: list[str] = Field(default_factory=lambda: ["psych_packet", "career_packet", "narrative_packet", "creator_packet", "summary_packet"])
    required_markers: list[str] = Field(default_factory=list)


class EvalCaseResult(BaseModel):
    case_id: str
    passed: bool
    workflow_result: dict[str, Any]
    evaluation: WorkflowEvalResult
    failures: list[str] = Field(default_factory=list)


def load_eval_cases(path: str | Path) -> list[EvalCase]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return [EvalCase.model_validate(item) for item in raw]


def build_profile_packet_from_answers(
    answers: list[str],
    *,
    profile_llm_mode: str = "rule",
) -> dict[str, Any]:
    agent = ProfileInterviewAgent(llm_mode=profile_llm_mode)
    thread_id = "eval-runner"
    turn = agent.start(thread_id)
    for answer in answers:
        turn = agent.reply(thread_id, answer)
        if turn.status == "completed":
            break
    if turn.profile_packet is None:
        raise RuntimeError("Profile interview did not produce a profile_packet.")
    return turn.profile_packet


def run_eval_case(case: EvalCase) -> EvalCaseResult:
    profile_packet = build_profile_packet_from_answers(
        case.answers,
        profile_llm_mode=case.profile_llm_mode,
    )
    workflow = TalentBackendWorkflow(llm_mode=case.workflow_llm_mode)
    workflow_result = workflow.run(profile_packet=profile_packet)
    evaluation = evaluate_workflow_output(workflow_result)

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

    return EvalCaseResult(
        case_id=case.case_id,
        passed=not failures and evaluation.passed,
        workflow_result=workflow_result,
        evaluation=evaluation,
        failures=failures,
    )


def run_eval_cases(path: str | Path) -> list[EvalCaseResult]:
    return [run_eval_case(case) for case in load_eval_cases(path)]
