from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from ai_talent.eval import load_eval_cases, run_eval_case
from ai_talent.graphs import talent_workflow
from ai_talent.schemas import EvalCase


def test_run_eval_case_skips_t3_for_profile_packet_cases(sample_profile_packet: dict) -> None:
    case = EvalCase(
        case_id="profile-packet-smoke",
        description="workflow-only smoke path",
        profile_packet=sample_profile_packet,
        required_packets=["intake_packet", "mentor_matching_packet"],
        min_overall_ratio=0.0,
    )

    result = run_eval_case(case)

    assert result.passed
    assert "T3" not in {task.task_id for task in result.task_results}


def test_load_eval_cases_rejects_legacy_required_packets(tmp_path) -> None:
    cases_path = tmp_path / "legacy-cases.json"
    cases_path.write_text(
        json.dumps(
            [
                {
                    "case_id": "legacy-case",
                    "description": "legacy packet names should be rejected",
                    "answers": ["one answer", "two", "three", "four", "five"],
                    "required_packets": ["psych_packet"],
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        load_eval_cases(cases_path)


def test_deepseek_smoke_cases_are_valid() -> None:
    cases = load_eval_cases("eval_cases/deepseek/deepseek_smoke_cases.json")

    assert cases
    assert all(case.profile_llm_mode == "deepseek" for case in cases)
    assert all(case.workflow_llm_mode == "deepseek" for case in cases)
    assert all(not case.allow_provider_fallback for case in cases)


def test_eval_case_rejects_partial_expected_mentor_lists() -> None:
    with pytest.raises(ValidationError):
        EvalCase(
            case_id="bad-mentor-order",
            description="expected mentors must be an ordered top-3",
            profile_packet={"collection_status": "partial", "completeness_score": 0.8, "basic_info": {}, "current_focus": {}, "highlight_moments": [], "energy_observation": "FACTUAL", "contradiction_flags": [], "missing_fields": []},
            expected_mentors=["m_001", "m_007"],
        )


def test_eval_case_reports_deepseek_workflow_errors(sample_profile_packet: dict, monkeypatch) -> None:
    monkeypatch.setattr(
        talent_workflow.DeepSeekStructuredClient,
        "from_env",
        classmethod(lambda cls: (_ for _ in ()).throw(ValueError("DEEPSEEK_API_KEY is required."))),
    )
    case = EvalCase(
        case_id="deepseek-missing-key",
        description="deepseek provider failure is visible",
        profile_packet=sample_profile_packet,
        workflow_llm_mode="deepseek",
        min_overall_ratio=0.0,
    )

    result = run_eval_case(case)

    assert not result.passed
    assert any(failure.startswith("workflow_error:") for failure in result.failures)
