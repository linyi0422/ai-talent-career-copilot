from __future__ import annotations

from ai_talent.eval import check_t1, check_t10, check_t11, check_t12, check_t13, check_t3, check_t9
from ai_talent.reporting import assemble_talent_report
from ai_talent.schemas import IntakePacket, MentorMatchingPacket, ProfilePacket
from ai_talent.services import load_mentor_library


def test_check_t1_passes_for_complete_profile(sample_profile_packet: dict) -> None:
    packet = ProfilePacket.model_validate(sample_profile_packet)
    results = check_t1(packet)

    assert all(result.passed for result in results)


def test_check_t3_flags_short_turn_count(sample_profile_packet: dict) -> None:
    packet = ProfilePacket.model_validate(sample_profile_packet)
    results = check_t3(packet, turn_count=3)

    status_check = next(result for result in results if result.check_id == "T3.turn_count")
    assert not status_check.passed


def test_check_t9_passes_for_rule_mentor_output(sample_workflow_result: dict) -> None:
    intake = IntakePacket.model_validate(sample_workflow_result["intake_packet"])
    mentor_packet = MentorMatchingPacket.model_validate(sample_workflow_result["mentor_matching_packet"])
    case = {"expected_mentors": [mentor.mentor_id for mentor in mentor_packet.mentors]}

    results = check_t9(mentor_packet, intake, load_mentor_library(), case)

    assert all(result.passed for result in results)


def test_check_t9_fails_when_expected_mentors_are_out_of_order(sample_workflow_result: dict) -> None:
    intake = IntakePacket.model_validate(sample_workflow_result["intake_packet"])
    mentor_packet = MentorMatchingPacket.model_validate(sample_workflow_result["mentor_matching_packet"])
    mentor_ids = [mentor.mentor_id for mentor in mentor_packet.mentors]
    case = {"expected_mentors": [mentor_ids[1], mentor_ids[0], mentor_ids[2]]}

    results = check_t9(mentor_packet, intake, load_mentor_library(), case)

    ordered_match = next(result for result in results if result.check_id == "T9.expected_match_ordered")
    assert not ordered_match.passed


def test_product_quality_checks_pass_for_rule_report(sample_workflow_result: dict) -> None:
    report = assemble_talent_report(sample_workflow_result)
    mentor_packet = MentorMatchingPacket.model_validate(sample_workflow_result["mentor_matching_packet"])
    mentor_library = load_mentor_library()

    for results in (
        check_t10(report),
        check_t11(mentor_packet, mentor_library),
        check_t12(report),
        check_t13(report),
    ):
        assert all(result.passed for result in results)
