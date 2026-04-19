from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field

QuestionType = Literal[
    "opening_current_focus",
    "current_stage",
    "life_map",
    "achievement",
    "transition",
    "setback_rebound",
    "leadership_expression",
    "identity_anchor",
    "ground_to_scene",
    "low_signal_recovery",
    "confirm_highlights",
]
CollectionStatus = Literal["in_progress", "complete", "partial", "stopped_by_user"]


class HighlightMoment(BaseModel):
    id: str
    title: str
    summary: str
    category: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = 1.0
    meaning_note: str | None = None


class BasicInfo(BaseModel):
    name: str = ""
    current_role_or_stage: str = ""
    location: str = ""
    career_history_summary: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)


class CurrentFocus(BaseModel):
    core_question: str = ""
    current_stage: str = ""
    constraints: list[str] = Field(default_factory=list)


class ProfilePacket(BaseModel):
    collection_status: CollectionStatus
    completeness_score: float
    highlight_moments: list[HighlightMoment]
    energy_observation: str | None = None
    contradiction_flags: list[str] = Field(default_factory=list)
    basic_info: BasicInfo = Field(default_factory=BasicInfo)
    current_focus: CurrentFocus = Field(default_factory=CurrentFocus)
    missing_fields: list[str] = Field(default_factory=list)


class LLMExtractionResult(BaseModel):
    highlight_candidates: list[dict[str, Any]] = Field(default_factory=list)
    energy_observation: str | None = None
    contradiction_flags: list[str] = Field(default_factory=list)
    low_signal: bool = False
    user_requested_stop: bool = False
    internal_monologue: str | None = None


class ProfileInterviewState(TypedDict, total=False):
    conversation_history: list[dict[str, str]]
    next_question: str
    question_type: QuestionType
    asked_question_types: list[QuestionType]
    latest_user_message: str
    highlight_moments: list[dict[str, Any]]
    energy_observation: str | None
    contradiction_flags: list[str]
    latest_extraction: dict[str, Any]
    collection_status: CollectionStatus
    basic_info: dict[str, Any]
    current_focus: dict[str, Any]
    missing_fields: list[str]
    profile_packet: dict[str, Any]


@dataclass
class AgentTurn:
    status: Literal["awaiting_user", "completed"]
    message: str | None
    state: dict[str, Any]
    profile_packet: dict[str, Any] | None = None
