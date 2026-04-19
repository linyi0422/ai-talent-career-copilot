from __future__ import annotations

from typing import Any

from ..schemas.eval import HealthScore
from ..schemas.profile import ProfilePacket


class EngineeringEvaluator:
    """Deterministic health checks for interview and workflow outputs."""

    def evaluate_profile(self, packet: dict[str, Any] | ProfilePacket) -> HealthScore:
        if isinstance(packet, dict):
            try:
                packet = ProfilePacket.model_validate(packet)
            except Exception as exc:
                return HealthScore(overall_score=0.0, details={"error": f"Schema validation failed: {exc}"})

        fidelity = 1.0
        total_fields = 3
        filled_fields = 0
        if packet.highlight_moments:
            filled_fields += 1
        if packet.energy_observation and packet.energy_observation != "LOW_SIGNAL":
            filled_fields += 1
        if packet.contradiction_flags is not None:
            filled_fields += 1
        coverage = filled_fields / total_fields

        grounding = 0.0
        if packet.highlight_moments:
            evidences = [len(moment.evidence) > 0 for moment in packet.highlight_moments]
            grounding = sum(evidences) / len(evidences)

        overall = (fidelity * 0.3) + (coverage * 0.4) + (grounding * 0.3)
        return HealthScore(
            overall_score=round(overall * 10, 1),
            schema_fidelity=fidelity,
            field_coverage=coverage,
            grounding_score=grounding,
            details={
                "highlight_count": len(packet.highlight_moments),
                "has_energy_obs": bool(packet.energy_observation),
                "missing_fields": packet.missing_fields,
            },
        )

    def evaluate_workflow(self, workflow_result: dict[str, Any]) -> HealthScore:
        scores: list[float] = []
        required = ["intake_packet", "mentor_matching_packet"]
        present = [key for key in required if key in workflow_result]
        scores.append(len(present) / len(required))

        mentor_packet = workflow_result.get("mentor_matching_packet", {})
        mentors = mentor_packet.get("mentors", [])
        if mentors:
            in_range = all(0 <= mentor.get("energy_resonance_score", 0) <= 1 for mentor in mentors)
            scores.append(1.0 if in_range else 0.0)

        average = sum(scores) / len(scores) if scores else 0.0
        return HealthScore(overall_score=round(average * 10, 1), details={"present_packets": present})
