from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from pydantic import BaseModel, Field

from ..schemas.profile import ProfilePacket
from ..schemas.workflow import (
    CreatorStrengthPacketV2,
    IntakePacket,
    MentorMatchingPacket,
    NarrativePacketV2,
    WorkplaceStrengthPacket,
)


class ExtractedInterviewSignal(BaseModel):
    highlight_candidates: list[dict[str, Any]] = Field(default_factory=list)
    basic_info_patch: dict[str, Any] = Field(default_factory=dict)
    current_focus_patch: dict[str, Any] = Field(default_factory=dict)
    contradiction_flags: list[str] = Field(default_factory=list)
    energy_observation: str | None = None
    quality_flags: list[str] = Field(default_factory=list)
    user_stop_intent: bool = False


class InterviewRuntimeState(TypedDict, total=False):
    thread_id: str
    run_id: str
    collection_status: str
    pending_question: str
    question_type: str
    question_goal: str
    next_step: str
    route_reason: str
    asked_question_types: list[str]
    latest_user_message: str
    normalized_user_text: str
    latest_signal: dict[str, Any]
    conversation_history: Annotated[list[dict[str, str]], operator.add]
    highlight_inventory: list[dict[str, Any]]
    energy_observation: str | None
    contradiction_flags: list[str]
    quality_flags: list[str]
    coverage: dict[str, Any]
    basic_info: dict[str, Any]
    current_focus: dict[str, Any]
    missing_fields: list[str]
    completeness_score: float
    profile_packet: dict[str, Any]


class WorkflowRuntimeState(TypedDict, total=False):
    thread_id: str
    run_id: str
    llm_mode: str
    provider: str
    model: str
    allow_provider_fallback: bool
    workflow_status: str
    profile_packet: ProfilePacket
    memory_summary: str
    memory_facts: list[str]
    intake_packet: IntakePacket
    narrative_packet_v2: NarrativePacketV2
    workplace_strength_packet: WorkplaceStrengthPacket
    creator_strength_packet_v2: CreatorStrengthPacketV2
    mentor_matching_packet: MentorMatchingPacket
    completed_stages: Annotated[list[str], operator.add]
    workflow_warnings: Annotated[list[str], operator.add]
    workflow_errors: Annotated[list[str], operator.add]
    provider_events: Annotated[list[dict[str, Any]], operator.add]


class StageSubgraphState(TypedDict, total=False):
    intake_packet: IntakePacket
    stage_request: dict[str, Any]
    stage_candidate: dict[str, Any]
    stage_warning_messages: Annotated[list[str], operator.add]
    validated_packet: Any
    fallback_used: bool
    stage_error: str | None
    provider_events: Annotated[list[dict[str, Any]], operator.add]
    narrative_packet_v2: NarrativePacketV2
    workplace_strength_packet: WorkplaceStrengthPacket
    creator_strength_packet_v2: CreatorStrengthPacketV2
    mentor_matching_packet: MentorMatchingPacket
    completed_stages: Annotated[list[str], operator.add]
    workflow_warnings: Annotated[list[str], operator.add]
