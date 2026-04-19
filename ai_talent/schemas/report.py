from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class TalentTag(BaseModel):
    name: str
    score: float
    description: str


class AITalentReport(BaseModel):
    report_type: Literal["ai_talent_report"] = "ai_talent_report"
    version: str = "v1"
    title: str = "AI Talent 职业信号报告"
    executive_summary: str
    personal_narrative: str
    talent_dimension_tags: list[TalentTag] = Field(default_factory=list)
    mentor_roster: list[dict[str, Any]] = Field(default_factory=list)
    workplace_strengths: list[str] = Field(default_factory=list)
    creator_strengths: list[str] = Field(default_factory=list)
    direction_signals: list[str] = Field(default_factory=list)
    shareable_summary: str
    source_packets: list[str] = Field(default_factory=list)
