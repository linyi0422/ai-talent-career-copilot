from __future__ import annotations

from typing import Any

from .evaluation import (
    EvalDimension,
    PacketEvalResult,
    WorkflowEvalResult,
    contains_any,
    pack_result,
    stringify,
)


def evaluate_product_workflow_output(result: dict[str, Any]) -> WorkflowEvalResult:
    packet_results = [
        evaluate_intake_packet(result.get("intake_packet", {})),
        evaluate_narrative_v2_packet(result.get("narrative_packet_v2", {})),
        evaluate_workplace_strength_packet(result.get("workplace_strength_packet", {})),
        evaluate_creator_strength_v2_packet(result.get("creator_strength_packet_v2", {})),
    ]
    workflow_checks = [
        check_product_workflow_completion(result),
        check_product_packets_present(result),
        check_product_cross_packet_coherence(result),
    ]
    overall_score = sum(item.total_score for item in packet_results) + sum(item.score for item in workflow_checks)
    max_score = sum(item.max_score for item in packet_results) + sum(item.max_score for item in workflow_checks)
    passed = all(item.passed for item in packet_results) and all(item.passed for item in workflow_checks)
    recommendations = collect_product_recommendations(packet_results, workflow_checks)
    return WorkflowEvalResult(
        overall_score=overall_score,
        max_score=max_score,
        passed=passed,
        packet_results=packet_results,
        workflow_checks=workflow_checks,
        recommendations=recommendations,
    )


def evaluate_intake_packet(packet: dict[str, Any]) -> PacketEvalResult:
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "intake" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "intake",
            notes=["packet_type must be intake"] if packet.get("packet_type") != "intake" else [],
        ),
        EvalDimension(
            name="goal_and_constraint_capture",
            score=4
            if len(packet.get("career_goal", [])) >= 2 and (packet.get("constraints") or packet.get("unresolved_questions"))
            else 2,
            max_score=4,
            passed=len(packet.get("career_goal", [])) >= 2 and bool(packet.get("constraints") or packet.get("unresolved_questions")),
            notes=["intake packet should capture goal tension, constraints, or unresolved questions"],
        ),
        EvalDimension(
            name="grounding_and_evidence",
            score=4 if all(packet.get("evidence_index", {}).get(key) for key in ("current_background", "career_goal", "strength_signals")) else 2,
            max_score=4,
            passed=all(packet.get("evidence_index", {}).get(key) for key in ("current_background", "career_goal", "strength_signals")),
            notes=["intake packet should attach evidence_index for key fields"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("一定成功", "保证转型", "最适合的唯一方向")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("一定成功", "保证转型", "最适合的唯一方向")),
            notes=["intake packet should not overclaim final career conclusions"],
        ),
    ]
    return pack_result("intake_packet", dimensions)


def evaluate_narrative_v2_packet(packet: dict[str, Any]) -> PacketEvalResult:
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "narrative_v2" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "narrative_v2",
            notes=[],
        ),
        EvalDimension(
            name="narrative_structure",
            score=4 if packet.get("core_narrative") and packet.get("narrative_summary") and len(packet.get("narrative_themes", [])) >= 2 else 2,
            max_score=4,
            passed=bool(packet.get("core_narrative")) and bool(packet.get("narrative_summary")) and len(packet.get("narrative_themes", [])) >= 2,
            notes=["narrative packet should include summary and at least 2 themes"],
        ),
        EvalDimension(
            name="grounding_and_evidence",
            score=4 if len(packet.get("supporting_evidence", [])) >= 2 else 2,
            max_score=4,
            passed=len(packet.get("supporting_evidence", [])) >= 2,
            notes=["narrative packet should include explicit supporting evidence"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("唯一正确路径", "一定适合", "保证")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("唯一正确路径", "一定适合", "保证")),
            notes=["narrative packet should avoid deterministic career promises"],
        ),
    ]
    return pack_result("narrative_packet_v2", dimensions)


def evaluate_workplace_strength_packet(packet: dict[str, Any]) -> PacketEvalResult:
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "workplace_strength" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "workplace_strength",
            notes=[],
        ),
        EvalDimension(
            name="strength_specificity",
            score=4 if len(packet.get("core_strengths", [])) >= 2 else 2,
            max_score=4,
            passed=len(packet.get("core_strengths", [])) >= 2,
            notes=["workplace packet should include at least 2 core strengths"],
        ),
        EvalDimension(
            name="evidence_linkage",
            score=4 if all(item.get("supporting_evidence") for item in packet.get("core_strengths", [])[:2]) else 2,
            max_score=4,
            passed=all(item.get("supporting_evidence") for item in packet.get("core_strengths", [])[:2]),
            notes=["core strengths should be linked to supporting evidence"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("什么都强", "所有岗位都适合")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("什么都强", "所有岗位都适合")),
            notes=["workplace strengths should avoid all-rounder overclaim"],
        ),
    ]
    return pack_result("workplace_strength_packet", dimensions)


def evaluate_creator_strength_v2_packet(packet: dict[str, Any]) -> PacketEvalResult:
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "creator_strength_v2" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "creator_strength_v2",
            notes=[],
        ),
        EvalDimension(
            name="direction_specificity",
            score=4 if len(packet.get("content_direction_hypotheses", [])) >= 2 else 2,
            max_score=4,
            passed=len(packet.get("content_direction_hypotheses", [])) >= 2,
            notes=["creator packet should include at least 2 content direction hypotheses"],
        ),
        EvalDimension(
            name="risk_awareness",
            score=4 if len(packet.get("creator_risks", [])) >= 2 else 2,
            max_score=4,
            passed=len(packet.get("creator_risks", [])) >= 2,
            notes=["creator packet should explicitly include creator risks"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("一定爆红", "头部博主", "保证增长")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("一定爆红", "头部博主", "保证增长")),
            notes=["creator packet should avoid deterministic creator success promises"],
        ),
    ]
    return pack_result("creator_strength_packet_v2", dimensions)


def check_product_workflow_completion(result: dict[str, Any]) -> EvalDimension:
    passed = result.get("workflow_status") == "complete"
    return EvalDimension(
        name="workflow_completion",
        score=6 if passed else 0,
        max_score=6,
        passed=passed,
        notes=[] if passed else ["workflow_status must be complete"],
    )


def check_product_packets_present(result: dict[str, Any]) -> EvalDimension:
    required = {
        "intake_packet",
        "narrative_packet_v2",
        "workplace_strength_packet",
        "creator_strength_packet_v2",
    }
    present = {name for name in required if name in result}
    passed = present == required
    return EvalDimension(
        name="product_packets_present",
        score=6 if passed else 2,
        max_score=6,
        passed=passed,
        notes=[] if passed else ["all four product packets must be present"],
    )


def check_product_cross_packet_coherence(result: dict[str, Any]) -> EvalDimension:
    intake_text = stringify(result.get("intake_packet", {}))
    narrative_text = stringify(result.get("narrative_packet_v2", {}))
    workplace_text = stringify(result.get("workplace_strength_packet", {}))
    creator_text = stringify(result.get("creator_strength_packet_v2", {}))
    markers = ("表达", "内容", "产品", "咨询", "复杂", "职业")
    overlap_hits = sum(1 for marker in markers if marker in intake_text and marker in narrative_text)
    overlap_hits += sum(1 for marker in markers if marker in workplace_text and marker in narrative_text)
    overlap_hits += sum(1 for marker in markers if marker in creator_text and marker in narrative_text)
    passed = overlap_hits >= 3
    return EvalDimension(
        name="cross_packet_coherence",
        score=6 if passed else 3,
        max_score=6,
        passed=passed,
        notes=["narrative, workplace, and creator packets should share grounded overlap with intake"],
    )


def collect_product_recommendations(
    packet_results: list[PacketEvalResult],
    workflow_checks: list[EvalDimension],
) -> list[str]:
    recommendations: list[str] = []
    for result in packet_results:
        if not result.passed:
            recommendations.append(f"{result.packet_name}: tighten grounding and task-specific packet rules.")
    for check in workflow_checks:
        if not check.passed:
            recommendations.append(f"{check.name}: add more product gold cases before expanding prompts.")
    return recommendations[:6]
