from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class HealthScore(BaseModel):
    overall_score: float = 0.0
    schema_fidelity: float = 0.0
    grounding_score: float = 0.0
    field_coverage: float = 0.0
    consistency_score: float = 0.0
    details: dict[str, Any] = Field(default_factory=dict)


class CheckResult(BaseModel):
    check_id: str
    passed: bool
    expected: str
    actual: str
    message: str = ""


class TaskResult(BaseModel):
    task_id: str
    passed: bool
    checks: list[CheckResult] = Field(default_factory=list)


class EvalCase(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")
    allowed_required_packets: ClassVar[set[str]] = {
        "intake_packet",
        "narrative_packet_v2",
        "workplace_strength_packet",
        "creator_strength_packet_v2",
        "mentor_matching_packet",
    }

    case_id: str
    description: str = ""
    answers: list[str] = Field(default_factory=list)
    profile_packet: dict[str, Any] | None = None
    profile_llm_mode: Literal["rule", "deepseek"] = "rule"
    workflow_llm_mode: Literal["rule", "deepseek"] = Field(default="rule", alias="product_workflow_mode")
    allow_provider_fallback: bool = False
    min_overall_ratio: float = 0.75
    required_packets: list[str] = Field(default_factory=list)
    required_markers: list[str] = Field(default_factory=list)
    expected_mentors: list[str] = Field(default_factory=list)
    anti_match_mentors: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_inputs(self) -> "EvalCase":
        has_answers = bool(self.answers)
        has_profile_packet = self.profile_packet is not None
        if has_answers == has_profile_packet:
            raise ValueError("EvalCase must provide exactly one of answers or profile_packet.")

        invalid_packets = [name for name in self.required_packets if name not in self.allowed_required_packets]
        if invalid_packets:
            allowed = ", ".join(sorted(self.allowed_required_packets))
            invalid = ", ".join(invalid_packets)
            raise ValueError(f"Unsupported required_packets: {invalid}. Allowed packets: {allowed}.")

        if self.expected_mentors and len(self.expected_mentors) != 3:
            raise ValueError("expected_mentors must contain exactly 3 ordered mentor IDs when provided.")
        return self


class EvalResult(BaseModel):
    case_id: str
    passed: bool
    score: float
    task_results: list[TaskResult] = Field(default_factory=list)
    failures: list[str] = Field(default_factory=list)
    workflow_result: dict[str, Any] | None = None
