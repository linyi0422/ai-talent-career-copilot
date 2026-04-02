from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .product_workflow import (
    CreatorStrengthPacketV2,
    IntakePacket,
    NarrativePacketV2,
    WorkplaceStrengthPacket,
)


class AITalentReport(BaseModel):
    report_type: Literal["ai_talent_report"] = "ai_talent_report"
    version: str = "v1"
    title: str
    executive_summary: str
    personal_narrative: str
    workplace_strengths: list[str] = Field(default_factory=list)
    creator_strengths: list[str] = Field(default_factory=list)
    direction_signals: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    shareable_summary: str
    caution_notes: list[str] = Field(default_factory=list)
    source_packets: list[str] = Field(default_factory=list)


class AITalentReportAssembler:
    def assemble(
        self,
        *,
        intake_packet: IntakePacket | dict,
        narrative_packet_v2: NarrativePacketV2 | dict,
        workplace_strength_packet: WorkplaceStrengthPacket | dict,
        creator_strength_packet_v2: CreatorStrengthPacketV2 | dict,
    ) -> AITalentReport:
        intake_packet = IntakePacket.model_validate(intake_packet)
        narrative_packet_v2 = NarrativePacketV2.model_validate(narrative_packet_v2)
        workplace_strength_packet = WorkplaceStrengthPacket.model_validate(workplace_strength_packet)
        creator_strength_packet_v2 = CreatorStrengthPacketV2.model_validate(creator_strength_packet_v2)
        title = "AI Talent 职业方向与表达优势报告"
        executive_summary = (
            f"{narrative_packet_v2.narrative_summary}"
            " 当前最值得保留的判断是：不要把产品经验和表达倾向对立起来，而要把两者作为同一条职业主线上的不同价值层。"
        )
        workplace_strengths = [
            format_strength_line(item.strength, item.rationale)
            for item in workplace_strength_packet.core_strengths + workplace_strength_packet.secondary_strengths
        ][:5]
        creator_strengths = [
            format_strength_line(item.strength, item.rationale)
            for item in creator_strength_packet_v2.creator_strengths
        ][:4]
        direction_signals = dedupe_strings(
            [
                *intake_packet.career_goal[:3],
                *(item.direction for item in creator_strength_packet_v2.content_direction_hypotheses[:3]),
            ]
        )
        next_steps = dedupe_strings(
            [
                "用个人叙事校准自己未来 6 到 12 个月的主路径选择",
                "基于职场优势判断保留哪些产品/项目能力作为长期筹码",
                "围绕最强 creator 方向连续做 3 到 5 次小规模公开输出实验",
                "在真实交流或轻咨询场景里验证顾问型表达是否具备可持续需求",
            ]
        )
        open_questions = dedupe_strings(
            [
                *intake_packet.unresolved_questions[:3],
                *workplace_strength_packet.open_questions[:2],
            ]
        )
        caution_notes = dedupe_strings(
            [
                *(item.risk for item in creator_strength_packet_v2.creator_risks[:3]),
                "当前报告用于方向判断与表达定位，不构成结果保证或收入承诺",
            ]
        )
        shareable_summary = build_shareable_summary(
            narrative_packet_v2=narrative_packet_v2,
            direction_signals=direction_signals,
            creator_risks=creator_strength_packet_v2.creator_risks,
        )
        return AITalentReport(
            title=title,
            executive_summary=executive_summary,
            personal_narrative=narrative_packet_v2.core_narrative,
            workplace_strengths=workplace_strengths,
            creator_strengths=creator_strengths,
            direction_signals=direction_signals,
            next_steps=next_steps,
            open_questions=open_questions,
            shareable_summary=shareable_summary,
            caution_notes=caution_notes,
            source_packets=[
                intake_packet.packet_type,
                narrative_packet_v2.packet_type,
                workplace_strength_packet.packet_type,
                creator_strength_packet_v2.packet_type,
            ],
        )


def format_strength_line(strength: str, rationale: str) -> str:
    return f"{strength}：{rationale}"


def build_shareable_summary(
    *,
    narrative_packet_v2: NarrativePacketV2,
    direction_signals: list[str],
    creator_risks: list,
) -> str:
    base = (
        "这份 AI Talent 报告把我过去分散的经历重新收成了一条主线："
        f"{narrative_packet_v2.core_narrative}"
    )
    if direction_signals:
        base += f" 当前最值得继续验证的方向包括：{'、'.join(direction_signals[:2])}。"
    if creator_risks:
        base += " 报告也明确保留了不确定性，不把表达潜力直接包装成确定性成功。"
    return base


def dedupe_strings(items: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        normalized = " ".join(str(item).split()).strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)
    return result
