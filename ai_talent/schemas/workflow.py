from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field

from .profile import ProfilePacket

PacketStatus = Literal["complete", "partial"]
ProductWorkflowStatus = Literal["in_progress", "complete", "failed"]
ProductWorkflowMode = Literal["rule", "deepseek"]


class StrengthRecord(BaseModel):
    strength: str
    rationale: str
    supporting_evidence: list[str] = Field(default_factory=list)


class ContentDirectionHypothesis(BaseModel):
    direction: str
    why_fit: list[str] = Field(default_factory=list)
    first_formats: list[str] = Field(default_factory=list)


class CreatorRiskRecord(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high"]
    rationale: str


class IntakePacket(BaseModel):
    packet_type: Literal["intake"] = "intake"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    current_background: list[str] = Field(default_factory=list)
    career_goal: list[str] = Field(default_factory=list)
    dissatisfaction: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    strength_signals: list[str] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)
    evidence_index: dict[str, list[str]] = Field(default_factory=dict)


class NarrativePacketV2(BaseModel):
    packet_type: Literal["narrative_v2"] = "narrative_v2"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    core_narrative: str
    narrative_summary: str
    narrative_themes: list[str] = Field(default_factory=list)
    supporting_evidence: list[str] = Field(default_factory=list)


class WorkplaceStrengthPacket(BaseModel):
    packet_type: Literal["workplace_strength"] = "workplace_strength"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    core_strengths: list[StrengthRecord] = Field(default_factory=list)
    secondary_strengths: list[StrengthRecord] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    evidence_index: dict[str, list[str]] = Field(default_factory=dict)


class CreatorStrengthPacketV2(BaseModel):
    packet_type: Literal["creator_strength_v2"] = "creator_strength_v2"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    creator_strengths: list[StrengthRecord] = Field(default_factory=list)
    content_direction_hypotheses: list[ContentDirectionHypothesis] = Field(default_factory=list)
    creator_risks: list[CreatorRiskRecord] = Field(default_factory=list)
    evidence_index: dict[str, list[str]] = Field(default_factory=dict)


class MatchedMentor(BaseModel):
    mentor_id: str
    mentor_name: str
    matching_rationale: str
    grounding_signals: list[str] = Field(default_factory=list)
    energy_resonance_score: float = Field(ge=0.0, le=1.0)
    atomic_actions: list[str] = Field(default_factory=list)
    persona_voice_sample: str | None = None


class MentorMatchingPacket(BaseModel):
    packet_type: Literal["mentor_matching"] = "mentor_matching"
    version: str = "v1"
    status: PacketStatus = "complete"
    mentors: list[MatchedMentor] = Field(default_factory=list)


class TalentWorkflowState(TypedDict, total=False):
    profile_packet: ProfilePacket
    memory_summary: str
    memory_facts: list[str]
    intake_packet: IntakePacket
    narrative_packet_v2: NarrativePacketV2
    workplace_strength_packet: WorkplaceStrengthPacket
    creator_strength_packet_v2: CreatorStrengthPacketV2
    mentor_matching_packet: MentorMatchingPacket
    workflow_status: ProductWorkflowStatus
    errors: list[str]
