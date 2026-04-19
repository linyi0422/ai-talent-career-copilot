from __future__ import annotations

import json
from pathlib import Path

from ..graphs.profile_interview import run_profile_interview
from ..graphs.talent_workflow import run_talent_workflow
from ..reporting.assembler import assemble_talent_report
from ..schemas.eval import EvalCase, EvalResult, TaskResult
from ..schemas.profile import ProfilePacket
from ..schemas.workflow import CreatorStrengthPacketV2, IntakePacket, MentorMatchingPacket, NarrativePacketV2, WorkplaceStrengthPacket
from ..services.mentors import load_mentor_library
from .checks import check_t1, check_t10, check_t11, check_t12, check_t13, check_t2, check_t3, check_t4, check_t5, check_t6, check_t7, check_t8, check_t9


def load_eval_cases(path: str | Path) -> list[EvalCase]:
    raw_cases = json.loads(Path(path).read_text(encoding="utf-8"))
    return [EvalCase.model_validate(item) for item in raw_cases]


def run_eval_case(case: EvalCase) -> EvalResult:
    failures: list[str] = []
    task_results: list[TaskResult] = []

    if case.profile_packet is not None:
        profile_packet = ProfilePacket.model_validate(case.profile_packet)
    else:
        try:
            profile_packet = run_profile_interview(
                case.answers,
                llm_mode=case.profile_llm_mode,
                allow_provider_fallback=case.allow_provider_fallback,
            )
        except (RuntimeError, ValueError) as exc:
            failures.append(f"profile_interview_error:{exc}")
            return EvalResult(case_id=case.case_id, passed=False, score=0.0, failures=failures)
        if profile_packet is None:
            failures.append("profile_interview_did_not_finalize")
            return EvalResult(case_id=case.case_id, passed=False, score=0.0, failures=failures)

    task_results.extend(
        [
            _build_task_result("T1", check_t1(profile_packet)),
            _build_task_result("T2", check_t2(profile_packet)),
        ]
    )
    if case.answers:
        task_results.append(_build_task_result("T3", check_t3(profile_packet, len(case.answers))))

    try:
        workflow_result = run_talent_workflow(
            profile_packet,
            llm_mode=case.workflow_llm_mode,
            allow_provider_fallback=case.allow_provider_fallback,
        )
    except (RuntimeError, ValueError) as exc:
        failures.append(f"workflow_error:{exc}")
        passed_tasks = sum(1 for task in task_results if task.passed)
        score = round(passed_tasks / max(len(task_results), 1), 3) if task_results else 0.0
        return EvalResult(case_id=case.case_id, passed=False, score=score, task_results=task_results, failures=failures)
    intake = IntakePacket.model_validate(workflow_result.get("intake_packet", {}))
    narrative = NarrativePacketV2.model_validate(workflow_result.get("narrative_packet_v2", {}))
    workplace = WorkplaceStrengthPacket.model_validate(workflow_result.get("workplace_strength_packet", {}))
    creator = CreatorStrengthPacketV2.model_validate(workflow_result.get("creator_strength_packet_v2", {}))
    mentor_packet = MentorMatchingPacket.model_validate(workflow_result.get("mentor_matching_packet", {}))
    report = assemble_talent_report(workflow_result)
    mentors_json = load_mentor_library()

    for task_id, checks in (
        ("T4", check_t4(intake)),
        ("T5", check_t5(narrative)),
        ("T6", check_t6(workplace)),
        ("T7", check_t7(creator)),
        ("T8", check_t8(report, mentor_packet)),
        ("T9", check_t9(mentor_packet, intake, mentors_json, case.model_dump())),
        ("T10", check_t10(report)),
        ("T11", check_t11(mentor_packet, mentors_json)),
        ("T12", check_t12(report)),
        ("T13", check_t13(report)),
    ):
        task_results.append(_build_task_result(task_id, checks))

    for packet_name in case.required_packets:
        if packet_name not in workflow_result:
            failures.append(f"missing_{packet_name}")

    joined_text = json.dumps(workflow_result, ensure_ascii=False) + json.dumps(report.model_dump(), ensure_ascii=False)
    for marker in case.required_markers:
        if marker not in joined_text:
            failures.append(f"missing_marker:{marker}")

    passed_tasks = sum(1 for task in task_results if task.passed)
    score = round(passed_tasks / len(task_results), 3) if task_results else 0.0
    if score < case.min_overall_ratio:
        failures.append("overall_score_below_threshold")

    passed = not failures and all(task.passed for task in task_results)
    return EvalResult(
        case_id=case.case_id,
        passed=passed,
        score=score,
        task_results=task_results,
        failures=failures,
        workflow_result=workflow_result,
    )


def run_eval_cases(path: str | Path) -> list[EvalResult]:
    return [run_eval_case(case) for case in load_eval_cases(path)]


def _build_task_result(task_id: str, checks: list) -> TaskResult:
    return TaskResult(task_id=task_id, passed=all(check.passed for check in checks), checks=checks)
