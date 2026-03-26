from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from .backend_workflow import TALENT_LEXICON


class EvalDimension(BaseModel):
    name: str
    score: int
    max_score: int
    passed: bool
    notes: list[str] = Field(default_factory=list)


class PacketEvalResult(BaseModel):
    packet_name: str
    total_score: int
    max_score: int
    passed: bool
    dimensions: list[EvalDimension] = Field(default_factory=list)


class WorkflowEvalResult(BaseModel):
    overall_score: int
    max_score: int
    passed: bool
    packet_results: list[PacketEvalResult] = Field(default_factory=list)
    workflow_checks: list[EvalDimension] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


def evaluate_workflow_output(result: dict[str, Any]) -> WorkflowEvalResult:
    packet_results = [
        evaluate_psych_packet(result.get("psych_packet", {})),
        evaluate_career_packet(result.get("career_packet", {})),
        evaluate_narrative_packet(result.get("narrative_packet", {})),
        evaluate_creator_packet(result.get("creator_packet", {})),
        evaluate_summary_packet(result.get("summary_packet", {})),
    ]
    workflow_checks = [
        check_workflow_completion(result),
        check_parallel_packets_present(result),
        check_cross_agent_coherence(result),
    ]
    overall_score = sum(item.total_score for item in packet_results) + sum(item.score for item in workflow_checks)
    max_score = sum(item.max_score for item in packet_results) + sum(item.max_score for item in workflow_checks)
    passed = all(item.passed for item in packet_results) and all(item.passed for item in workflow_checks)
    recommendations = collect_recommendations(packet_results, workflow_checks)
    return WorkflowEvalResult(
        overall_score=overall_score,
        max_score=max_score,
        passed=passed,
        packet_results=packet_results,
        workflow_checks=workflow_checks,
        recommendations=recommendations,
    )


def evaluate_psych_packet(packet: dict[str, Any]) -> PacketEvalResult:
    payload = packet.get("payload", {})
    allowed_labels = {item["label"] for item in TALENT_LEXICON}
    talents = payload.get("talents", [])
    hypotheses = payload.get("psych_hypotheses", [])
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "psych" and isinstance(talents, list) else 0,
            max_score=4,
            passed=packet.get("packet_type") == "psych" and isinstance(talents, list),
            notes=[] if packet.get("packet_type") == "psych" else ["packet_type must be psych"],
        ),
        EvalDimension(
            name="talent_lexicon_enforcement",
            score=4 if len(talents) == 5 and all(item.get("label") in allowed_labels for item in talents) else 1,
            max_score=4,
            passed=len(talents) == 5 and all(item.get("label") in allowed_labels for item in talents),
            notes=["must return exactly 5 talents from the fixed lexicon"],
        ),
        EvalDimension(
            name="grounding_and_evidence",
            score=4 if hypotheses and all(item.get("supporting_evidence") for item in hypotheses[:2]) else 2,
            max_score=4,
            passed=bool(hypotheses),
            notes=["hypotheses should include supporting_evidence"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("应该转", "职业路径", "建议做")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("应该转", "职业路径", "建议做")),
            notes=["psych packet should not include direct career advice"],
        ),
    ]
    return pack_result("psych_packet", dimensions)


def evaluate_career_packet(packet: dict[str, Any]) -> PacketEvalResult:
    payload = packet.get("payload", {})
    paths = payload.get("career_paths", [])
    next_steps = payload.get("next_steps", [])
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "career" and isinstance(paths, list) else 0,
            max_score=4,
            passed=packet.get("packet_type") == "career" and isinstance(paths, list),
            notes=[],
        ),
        EvalDimension(
            name="path_diversity",
            score=4 if 2 <= len(paths) <= 3 else 2,
            max_score=4,
            passed=2 <= len(paths) <= 3,
            notes=["career packet should contain 2 to 3 distinct paths"],
        ),
        EvalDimension(
            name="actionability",
            score=4 if len(next_steps) >= 3 else 2,
            max_score=4,
            passed=len(next_steps) >= 3,
            notes=["career packet should include at least 3 next steps"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("我的故事是", "人设", "创作者潜力")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("我的故事是", "人设", "创作者潜力")),
            notes=["career packet should stay focused on path recommendations"],
        ),
    ]
    return pack_result("career_packet", dimensions)


def evaluate_narrative_packet(packet: dict[str, Any]) -> PacketEvalResult:
    payload = packet.get("payload", {})
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "narrative" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "narrative",
            notes=[],
        ),
        EvalDimension(
            name="narrative_structure",
            score=4 if len(payload.get("narrative_variants", [])) >= 2 and len(payload.get("narrative_themes", [])) >= 2 else 2,
            max_score=4,
            passed=len(payload.get("narrative_variants", [])) >= 2 and len(payload.get("narrative_themes", [])) >= 2,
            notes=["narrative packet should include variants and themes"],
        ),
        EvalDimension(
            name="highlight_linkage",
            score=4 if any(item.get("related_highlight_ids") for item in payload.get("narrative_themes", [])) else 2,
            max_score=4,
            passed=any(item.get("related_highlight_ids") for item in payload.get("narrative_themes", [])),
            notes=["themes should link back to highlight ids"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("最适合你的职业路径", "建议你去做自媒体")) else 1,
            max_score=4,
            passed=not contains_any(packet, ("最适合你的职业路径", "建议你去做自媒体")),
            notes=["narrative packet should not collapse into career or creator advice"],
        ),
    ]
    return pack_result("narrative_packet", dimensions)


def evaluate_creator_packet(packet: dict[str, Any]) -> PacketEvalResult:
    payload = packet.get("payload", {})
    fit_score = payload.get("creator_fit_score", 0.0)
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "creator" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "creator",
            notes=[],
        ),
        EvalDimension(
            name="direction_specificity",
            score=4 if len(payload.get("content_directions", [])) >= 2 else 2,
            max_score=4,
            passed=len(payload.get("content_directions", [])) >= 2,
            notes=["creator packet should include at least 2 content directions"],
        ),
        EvalDimension(
            name="operational_usefulness",
            score=4 if len(payload.get("operating_suggestions", [])) >= 2 and len(payload.get("audience_hypotheses", [])) >= 2 else 2,
            max_score=4,
            passed=len(payload.get("operating_suggestions", [])) >= 2 and len(payload.get("audience_hypotheses", [])) >= 2,
            notes=["creator packet should include audience and operating suggestions"],
        ),
        EvalDimension(
            name="fit_score_bounds",
            score=4 if 0.0 <= fit_score <= 1.0 else 0,
            max_score=4,
            passed=0.0 <= fit_score <= 1.0,
            notes=["creator_fit_score must be between 0 and 1"],
        ),
    ]
    return pack_result("creator_packet", dimensions)


def evaluate_summary_packet(packet: dict[str, Any]) -> PacketEvalResult:
    payload = packet.get("payload", {})
    sections = payload.get("export_sections", [])
    dimensions = [
        EvalDimension(
            name="schema_fidelity",
            score=4 if packet.get("packet_type") == "summary" else 0,
            max_score=4,
            passed=packet.get("packet_type") == "summary",
            notes=[],
        ),
        EvalDimension(
            name="export_readiness",
            score=4 if "career_packet" in sections and "narrative_packet" in sections and "creator_packet" in sections else 1,
            max_score=4,
            passed="career_packet" in sections and "narrative_packet" in sections and "creator_packet" in sections,
            notes=["summary packet should identify export sections"],
        ),
        EvalDimension(
            name="takeaway_quality",
            score=4 if len(payload.get("top_takeaways", [])) >= 2 and len(payload.get("cross_agent_signals", [])) >= 2 else 2,
            max_score=4,
            passed=len(payload.get("top_takeaways", [])) >= 2 and len(payload.get("cross_agent_signals", [])) >= 2,
            notes=["summary packet should include takeaways and cross-agent signals"],
        ),
        EvalDimension(
            name="boundary_adherence",
            score=4 if not contains_any(packet, ("前端子界面", "replace subview")) else 2,
            max_score=4,
            passed=True,
            notes=["summary is export-only and should remain compressed"],
        ),
    ]
    return pack_result("summary_packet", dimensions)


def check_workflow_completion(result: dict[str, Any]) -> EvalDimension:
    passed = result.get("workflow_status") == "complete"
    return EvalDimension(
        name="workflow_completion",
        score=6 if passed else 0,
        max_score=6,
        passed=passed,
        notes=[] if passed else ["workflow_status must be complete"],
    )


def check_parallel_packets_present(result: dict[str, Any]) -> EvalDimension:
    required = {"career_packet", "narrative_packet", "creator_packet"}
    present = {name for name in required if name in result}
    passed = present == required
    return EvalDimension(
        name="parallel_branch_outputs",
        score=6 if passed else 2,
        max_score=6,
        passed=passed,
        notes=[] if passed else ["parallel branches must all produce packets"],
    )


def check_cross_agent_coherence(result: dict[str, Any]) -> EvalDimension:
    career_text = stringify(result.get("career_packet", {}))
    narrative_text = stringify(result.get("narrative_packet", {}))
    creator_text = stringify(result.get("creator_packet", {}))
    summary_text = stringify(result.get("summary_packet", {}))
    markers = ("表达", "内容", "转型", "讲清楚", "职业")
    overlap_hits = sum(1 for marker in markers if marker in career_text and marker in summary_text)
    overlap_hits += sum(1 for marker in markers if marker in narrative_text and marker in summary_text)
    overlap_hits += sum(1 for marker in markers if marker in creator_text and marker in summary_text)
    passed = overlap_hits >= 2
    return EvalDimension(
        name="cross_agent_coherence",
        score=6 if passed else 3,
        max_score=6,
        passed=passed,
        notes=["summary should reflect meaningful overlap across upstream packets"],
    )


def collect_recommendations(
    packet_results: list[PacketEvalResult],
    workflow_checks: list[EvalDimension],
) -> list[str]:
    recommendations: list[str] = []
    for result in packet_results:
        if not result.passed:
            recommendations.append(f"{result.packet_name}: strengthen weakest dimensions before prompt tuning.")
    for check in workflow_checks:
        if not check.passed:
            recommendations.append(f"{check.name}: add targeted eval cases and boundary checks.")
    return recommendations[:6]


def pack_result(packet_name: str, dimensions: list[EvalDimension]) -> PacketEvalResult:
    total_score = sum(item.score for item in dimensions)
    max_score = sum(item.max_score for item in dimensions)
    passed = all(item.passed for item in dimensions)
    return PacketEvalResult(
        packet_name=packet_name,
        total_score=total_score,
        max_score=max_score,
        passed=passed,
        dimensions=dimensions,
    )


def contains_any(obj: Any, markers: tuple[str, ...]) -> bool:
    text = stringify(obj)
    return any(marker in text for marker in markers)


def stringify(obj: Any) -> str:
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        return " ".join(stringify(value) for value in obj.values())
    if isinstance(obj, list):
        return " ".join(stringify(item) for item in obj)
    return str(obj)
