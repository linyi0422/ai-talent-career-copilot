from __future__ import annotations

import json
from unittest.mock import patch

from ai_talent.cli import main


def test_interview_demo_writes_profile_packet(tmp_path) -> None:
    output = tmp_path / "profile_packet.json"
    answers = [
        "I want clarity on how to combine product work with writing.",
        "I led a cross-functional product launch.",
        "I rebuilt onboarding after customer interviews.",
        "I wrote internal guides that several teams reused.",
        "I coached teammates through ambiguous projects.",
    ]

    with patch("builtins.input", side_effect=answers):
        code = main(["interview", "demo", "--llm-mode", "rule", "--output", str(output)])

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert code == 0
    assert payload["collection_status"] == "complete"


def test_workflow_run_writes_payload(tmp_path, sample_profile_packet: dict) -> None:
    profile_path = tmp_path / "profile.json"
    output_path = tmp_path / "workflow.json"
    profile_path.write_text(json.dumps(sample_profile_packet, ensure_ascii=False, indent=2), encoding="utf-8")

    code = main(
        [
            "workflow",
            "run",
            "--input",
            str(profile_path),
            "--output",
            str(output_path),
            "--llm-mode",
            "rule",
        ]
    )

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert code == 0
    assert "workflow_result" in payload
    assert "report" in payload


def test_workflow_run_can_render_poster(tmp_path, sample_profile_packet: dict) -> None:
    profile_path = tmp_path / "profile.json"
    output_path = tmp_path / "workflow.json"
    poster_path = tmp_path / "poster.svg"
    profile_path.write_text(json.dumps(sample_profile_packet, ensure_ascii=False, indent=2), encoding="utf-8")

    code = main(
        [
            "workflow",
            "run",
            "--input",
            str(profile_path),
            "--output",
            str(output_path),
            "--poster-output",
            str(poster_path),
            "--llm-mode",
            "rule",
        ]
    )

    assert code == 0
    assert poster_path.exists()
    assert poster_path.read_text(encoding="utf-8").startswith("<svg")


def test_eval_run_writes_report(tmp_path, sample_profile_packet: dict) -> None:
    cases_path = tmp_path / "cases.json"
    output_path = tmp_path / "eval.json"
    cases_path.write_text(
        json.dumps(
            [
                    {
                        "case_id": "rule-smoke",
                        "description": "rule mode smoke test",
                        "answers": [
                            "I want clarity on how to combine product work with writing.",
                            "I led a cross-functional product launch.",
                            "I rebuilt onboarding after customer interviews.",
                            "I wrote internal guides that several teams reused.",
                            "I coached teammates through ambiguous projects.",
                        ],
                        "required_packets": ["intake_packet", "mentor_matching_packet"],
                        "min_overall_ratio": 0.0,
                    }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    code = main(["eval", "run", "--cases", str(cases_path), "--output", str(output_path)])

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert code == 0
    assert payload[0]["case_id"] == "rule-smoke"


def test_eval_run_supports_profile_packet_cases(tmp_path, sample_profile_packet: dict) -> None:
    cases_path = tmp_path / "profile-cases.json"
    output_path = tmp_path / "profile-eval.json"
    cases_path.write_text(
        json.dumps(
            [
                {
                    "case_id": "profile-packet-smoke",
                    "description": "profile packet smoke test",
                    "profile_packet": sample_profile_packet,
                    "required_packets": ["intake_packet", "mentor_matching_packet"],
                    "min_overall_ratio": 0.0,
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    code = main(["eval", "run", "--cases", str(cases_path), "--output", str(output_path)])

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert code == 0
    assert payload[0]["case_id"] == "profile-packet-smoke"
