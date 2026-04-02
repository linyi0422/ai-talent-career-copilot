from __future__ import annotations

import json
import os
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, ValidationError

from .backend_workflow import DeepSeekBackendClient
from .profile_agent import HighlightMoment, ProfilePacket


PacketStatus = Literal["complete", "partial"]
ProductWorkflowStatus = Literal["in_progress", "complete", "failed"]
ProductWorkflowMode = Literal["auto", "rule", "deepseek"]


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


class ProductWorkflowState(TypedDict, total=False):
    profile_packet: dict[str, Any]
    memory_summary: str
    memory_facts: list[str]
    intake_packet: dict[str, Any]
    narrative_packet_v2: dict[str, Any]
    workplace_strength_packet: dict[str, Any]
    creator_strength_packet_v2: dict[str, Any]
    workflow_status: ProductWorkflowStatus
    errors: list[str]


class RuleBasedIntakeAgent:
    def analyze(
        self,
        profile_packet: ProfilePacket,
        *,
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
    ) -> IntakePacket:
        memory_facts = memory_facts or []
        background = dedupe_strings(
            [
                normalize_text(profile_packet.current_focus.current_stage),
                normalize_text(profile_packet.basic_info.current_role_or_stage),
                *(normalize_text(item) for item in profile_packet.basic_info.career_history_summary),
                *(normalize_text(item.summary or item.title) for item in profile_packet.highlight_moments),
            ]
        )
        if profile_packet.basic_info.location:
            background.insert(0, f"当前地点：{normalize_text(profile_packet.basic_info.location)}")
        background = [item for item in background if is_signal_text(item)][:6]

        question = normalize_text(profile_packet.current_focus.core_question)
        generic_goals = dedupe_strings(profile_packet.basic_info.goals)
        career_goal: list[str] = []
        if "产品" in question:
            career_goal.append("继续在产品路径发展")
        if "运营" in question:
            career_goal.append("继续在运营管理路径发展")
        if any(token in question for token in ("写作", "内容", "表达")):
            career_goal.append("转向写作与内容表达路径")
        if "咨询" in question:
            career_goal.append("探索职业咨询或顾问型方向")
        if any(token in question for token in ("轻的调整", "长期生活节奏", "节奏", "长期")):
            career_goal.append("寻找更可持续、节奏更稳定的长期路径")
        if not career_goal:
            career_goal.extend(generic_goals[:3])
        if profile_packet.current_focus.near_term_goal:
            career_goal.append(f"近期待确认：{normalize_text(profile_packet.current_focus.near_term_goal)}")
        career_goal = dedupe_strings(career_goal)

        all_text = build_profile_text(profile_packet, memory_summary, memory_facts)
        dissatisfaction: list[str] = []
        if any(token in all_text for token in ("burnout", "没感觉", "受挫", "低谷", "消耗")):
            dissatisfaction.append("长期高消耗工作状态带来的能量感下降")
        if "不是排需求" in all_text:
            dissatisfaction.append("对单纯排需求的工作内容获得感不足")
        if any(token in all_text for token in ("方向会变", "怀疑方向", "重新看", "重新开始")):
            dissatisfaction.append("项目阶段性完成后开始重新怀疑长期职业方向")
        dissatisfaction = dedupe_strings(dissatisfaction)

        constraints = dedupe_strings(
            [
                *(normalize_text(item) for item in profile_packet.current_focus.constraints),
                *(normalize_text(item) for item in profile_packet.basic_info.constraints),
            ]
        )
        if "还是" in question:
            constraints.append("当前仍在两条职业路径之间摇摆")
        constraints = dedupe_strings(constraints)

        strength_signals: list[str] = []
        if any(token in all_text for token in ("讲清楚", "表达", "写作", "分享", "内容")):
            strength_signals.append("把复杂问题讲清楚的表达能力")
        if any(token in all_text for token in ("跨团队", "推进", "上线", "落地", "协调", "负责")):
            strength_signals.append("跨团队推动复杂项目落地的整合能力")
        if any(token in all_text for token in ("采访", "理解别人", "帮助别人理解", "交流")):
            strength_signals.append("通过内容、采访和交流理解他人的能力")
        if any(token in all_text for token in ("反思", "重新看", "怀疑方向", "重新开始")):
            strength_signals.append("通过反思重新校准方向的能力")
        strength_signals = dedupe_strings(strength_signals)

        unresolved_questions = dedupe_strings(
            [
                question,
                "写作与职业咨询是否应成为主路径而非副线" if any("咨询" in item or "写作" in item for item in career_goal) else "",
                "公开表达与持续输出的稳定性仍需验证"
                if any(item == "highlight_family.leadership_expression" for item in profile_packet.missing_fields)
                else "",
                "新方向的商业化与服务验证仍不充分" if "咨询" in question else "",
            ]
        )

        evidence_index = {
            "current_background": [
                "current_focus.current_stage",
                "basic_info.current_role_or_stage",
                "basic_info.career_history_summary",
                "highlight_moments",
            ],
            "career_goal": ["current_focus.core_question", "basic_info.goals"],
            "dissatisfaction": ["highlight_moments", "user_language_notes.sensitive_topics"],
            "constraints": ["current_focus.constraints", "basic_info.constraints", "current_focus.core_question"],
            "strength_signals": ["highlight_moments", "basic_info.interests", "user_language_notes.repeated_phrases"],
            "unresolved_questions": ["current_focus.core_question", "missing_fields"],
        }

        completeness_score = round(
            min(
                0.45
                + min(len(background), 5) * 0.05
                + min(len(career_goal), 3) * 0.08
                + min(len(strength_signals), 4) * 0.05
                + min(len(unresolved_questions), 3) * 0.04,
                0.95,
            ),
            2,
        )
        confidence_score = round(
            min(
                0.56
                + min(len(strength_signals), 3) * 0.07
                + min(len(dissatisfaction), 3) * 0.05
                + (0.06 if profile_packet.collection_status == "complete" else 0.0),
                0.9,
            ),
            2,
        )
        status: PacketStatus = "complete" if profile_packet.collection_status == "complete" else "partial"
        return IntakePacket(
            status=status,
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            current_background=background,
            career_goal=career_goal,
            dissatisfaction=dissatisfaction,
            constraints=constraints,
            strength_signals=strength_signals,
            unresolved_questions=unresolved_questions,
            evidence_index=evidence_index,
        )


class RuleBasedNarrativeAgent:
    def analyze(self, intake_packet: IntakePacket) -> NarrativePacketV2:
        background_text = "、".join(intake_packet.current_background)
        goal_text = "、".join(intake_packet.career_goal)
        strength_text = "、".join(intake_packet.strength_signals)

        old_anchor = "AI产品与复杂项目推进"
        if "校园媒体" in background_text and "产品" not in background_text:
            old_anchor = "内容与采访式探索"
        elif "产品" in background_text:
            old_anchor = "AI产品与复杂项目推进"

        new_anchor = "表达、内容与职业判断"
        if "咨询" in goal_text and "写作" in goal_text:
            new_anchor = "写作、内容表达与职业咨询"
        elif "咨询" in goal_text:
            new_anchor = "职业咨询与顾问型方向"
        elif any(token in goal_text for token in ("写作", "内容", "表达")):
            new_anchor = "写作与内容表达"

        core_narrative = (
            f"从{old_anchor}出发，逐渐把自己的核心价值重新定位到{new_anchor}。"
            f"这条主线的驱动力不是继续堆叠职责，而是把复杂问题讲清楚、帮助别人理解并做出判断。"
        )
        narrative_summary = (
            "当前叙事的核心不是简单离开产品，而是把既有的项目整合能力迁移到更表达型、顾问型的方向。"
            "产品经验提供复杂问题理解与推进基础，表达与咨询倾向提供新的价值释放方式。"
        )

        narrative_themes = dedupe_strings(
            [
                "复杂问题解释者" if "讲清楚" in strength_text or "表达" in strength_text else "",
                "从产品推进走向顾问型表达者" if "产品" in background_text else "",
                "稳定系统与团队带领者" if any(token in background_text for token in ("运营", "团队", "区域业务")) else "",
                "通过内容建立职业影响力" if any(token in goal_text for token in ("写作", "内容", "咨询")) else "",
                "寻找长期节奏与可持续角色" if any(token in goal_text for token in ("长期", "节奏", "稳定")) else "",
                "用反思推动职业重新定位" if intake_packet.dissatisfaction else "",
            ]
        )
        if len(narrative_themes) < 2:
            if any(token in background_text for token in ("运营", "团队", "区域业务")):
                narrative_themes.append("把混乱业务拉回正轨的稳定推进者")
            if any(token in goal_text for token in ("长期", "节奏", "稳定")):
                narrative_themes.append("重视长期生活节奏和角色匹配")
        narrative_themes = dedupe_strings(narrative_themes)

        supporting_evidence = dedupe_strings(
            [
                *intake_packet.current_background[:3],
                *intake_packet.dissatisfaction[:2],
                *intake_packet.strength_signals[:3],
            ]
        )

        completeness_score = round(min(intake_packet.completeness_score + 0.01, 0.95), 2)
        confidence_score = round(min(intake_packet.confidence_score + 0.02, 0.92), 2)
        return NarrativePacketV2(
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            core_narrative=core_narrative,
            narrative_summary=narrative_summary,
            narrative_themes=narrative_themes,
            supporting_evidence=supporting_evidence,
        )


class RuleBasedWorkplaceStrengthAgent:
    def analyze(self, intake_packet: IntakePacket) -> WorkplaceStrengthPacket:
        core_strengths: list[StrengthRecord] = []
        secondary_strengths: list[StrengthRecord] = []

        if has_any(intake_packet.strength_signals, ("整合", "项目", "跨团队")) or has_any(
            intake_packet.current_background, ("项目", "负责", "产品")
        ):
            core_strengths.append(
                StrengthRecord(
                    strength="复杂项目推进与跨团队协同",
                    rationale="用户有从 0 到上线推动 AI 项目、协调工程设计业务的信号。",
                    supporting_evidence=match_evidence(
                        intake_packet.current_background + intake_packet.strength_signals,
                        ("AI", "项目", "上线", "协调", "产品"),
                    ),
                )
            )

        if has_any(intake_packet.strength_signals, ("表达", "讲清楚")):
            core_strengths.append(
                StrengthRecord(
                    strength="结构化表达与问题解释",
                    rationale="用户的高能量时刻集中在把复杂问题讲清楚、帮助别人理解。",
                    supporting_evidence=match_evidence(
                        intake_packet.strength_signals + intake_packet.dissatisfaction,
                        ("表达", "讲清楚", "理解"),
                    ),
                )
            )

        if has_any(intake_packet.strength_signals + intake_packet.dissatisfaction, ("反思", "方向", "重新")):
            core_strengths.append(
                StrengthRecord(
                    strength="反思驱动的方向校准",
                    rationale="用户能从 burnout 和方向怀疑中抽取判断依据，而不是只停留在情绪层。",
                    supporting_evidence=match_evidence(
                        intake_packet.dissatisfaction + intake_packet.strength_signals,
                        ("方向", "反思", "重新"),
                    ),
                )
            )

        if has_any(intake_packet.current_background, ("校园媒体", "采访")):
            secondary_strengths.append(
                StrengthRecord(
                    strength="采访式理解与内容感知",
                    rationale="早期校园媒体经历说明用户习惯通过采访和内容理解他人。",
                    supporting_evidence=match_evidence(intake_packet.current_background, ("校园媒体", "采访", "内容")),
                )
            )

        if has_any(intake_packet.current_background, ("独立", "负责", "上线")):
            secondary_strengths.append(
                StrengthRecord(
                    strength="独立负责与结果推进",
                    rationale="用户多次承担独立负责和推动落地的角色。",
                    supporting_evidence=match_evidence(intake_packet.current_background, ("独立", "负责", "上线")),
                )
            )

        core_strengths = ensure_strengths(core_strengths, fallback_strengths(intake_packet)[:3])
        secondary_strengths = ensure_strengths(secondary_strengths, fallback_strengths(intake_packet)[3:5])

        evidence_index = {
            "core_strengths": ["current_background", "strength_signals", "dissatisfaction"],
            "secondary_strengths": ["current_background", "strength_signals"],
            "open_questions": ["unresolved_questions"],
        }
        completeness_score = round(min(intake_packet.completeness_score, 0.93), 2)
        confidence_score = round(min(intake_packet.confidence_score + 0.01, 0.9), 2)
        return WorkplaceStrengthPacket(
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            core_strengths=core_strengths[:3],
            secondary_strengths=secondary_strengths[:2],
            open_questions=intake_packet.unresolved_questions[:3],
            evidence_index=evidence_index,
        )


class RuleBasedCreatorStrengthAgent:
    def analyze(self, intake_packet: IntakePacket) -> CreatorStrengthPacketV2:
        expression_lean = has_any(
            intake_packet.career_goal + intake_packet.current_background + intake_packet.strength_signals,
            ("写作", "内容", "表达", "咨询", "校园媒体", "采访"),
        )
        creator_strengths: list[StrengthRecord] = []
        if expression_lean:
            creator_strengths.extend(
                [
                    StrengthRecord(
                        strength="把复杂问题转成可理解表达",
                        rationale="用户最有能量的部分集中在解释复杂问题和帮助别人理解。",
                        supporting_evidence=match_evidence(
                            intake_packet.strength_signals + intake_packet.dissatisfaction,
                            ("表达", "讲清楚", "理解"),
                        ),
                    ),
                    StrengthRecord(
                        strength="把个人经历组织成有主线的叙事",
                        rationale="用户拥有产品、校园媒体、AI 项目、burnout 反思和重新写作的连续节点，适合做叙事型内容。",
                        supporting_evidence=match_evidence(
                            intake_packet.current_background + intake_packet.career_goal,
                            ("媒体", "产品", "写作", "咨询", "AI"),
                        ),
                    ),
                ]
            )
            if has_any(intake_packet.current_background + intake_packet.strength_signals, ("校园媒体", "采访", "交流")):
                creator_strengths.append(
                    StrengthRecord(
                        strength="通过观察、采访和交流获得内容素材",
                        rationale="用户不是单纯输出观点，而是习惯从人与经历中提炼内容。",
                        supporting_evidence=match_evidence(
                            intake_packet.current_background + intake_packet.strength_signals,
                            ("校园媒体", "采访", "交流", "理解"),
                        ),
                    )
                )
            content_directions = [
                ContentDirectionHypothesis(
                    direction="职业转型与重新定位内容",
                    why_fit=[
                        "用户当前核心问题就是继续做产品还是转向写作和职业咨询。",
                        "转型、burnout 和重新判断方向构成稳定内容母题。",
                    ],
                    first_formats=["转型复盘", "职业判断框架", "咨询案例拆解"],
                ),
                ContentDirectionHypothesis(
                    direction="AI 产品人与知识工作的表达成长",
                    why_fit=[
                        "用户有 AI 产品负责人与跨团队推进背景。",
                        "能把复杂工作经验转成可理解的表达内容。",
                    ],
                    first_formats=["行业观察", "复杂问题解释", "项目经验拆解"],
                ),
                ContentDirectionHypothesis(
                    direction="burnout、方向怀疑与重新校准",
                    why_fit=[
                        "低谷与重新判断方向是用户真实经历的一部分。",
                        "该主题兼具真实性和共鸣潜力。",
                    ],
                    first_formats=["成长复盘", "状态观察", "重新定位日志"],
                ),
            ]
        else:
            creator_strengths.extend(
                [
                    StrengthRecord(
                        strength="把管理经验整理成可传播的方法论",
                        rationale="用户有团队管理、区域业务和稳定系统的实际经验，适合沉淀为方法型表达。",
                        supporting_evidence=match_evidence(
                            intake_packet.current_background + intake_packet.strength_signals,
                            ("运营", "团队", "区域业务", "整合"),
                        ),
                    ),
                    StrengthRecord(
                        strength="把长期节奏判断转成成熟经验复盘",
                        rationale="用户会从组织调整和长期节奏中提炼经验，而不是只输出情绪。",
                        supporting_evidence=match_evidence(
                            intake_packet.current_background + intake_packet.career_goal,
                            ("长期", "节奏", "组织", "调整"),
                        ),
                    ),
                ]
            )
            content_directions = [
                ContentDirectionHypothesis(
                    direction="运营管理与团队带领复盘内容",
                    why_fit=[
                        "用户有运营负责人和团队搭体系经验。",
                        "更适合方法型、复盘型而非高频情绪表达型内容。",
                    ],
                    first_formats=["管理复盘", "团队协作经验", "区域业务方法论"],
                ),
                ContentDirectionHypothesis(
                    direction="长期节奏与职业稳定性判断内容",
                    why_fit=[
                        "用户当前重点是判断如何保留长期生活节奏。",
                        "该主题更贴合其真实问题，而非强行转向 creator 成长叙事。",
                    ],
                    first_formats=["长期主义观察", "职业节奏复盘", "稳定型成长判断"],
                ),
            ]

        creator_risks = [
            CreatorRiskRecord(
                risk="表达信号强于商业化验证",
                severity="medium",
                rationale="当前材料能证明表达与解释潜力，但还不能证明咨询或内容商业化已经成立。",
            ),
            CreatorRiskRecord(
                risk="职业咨询能力仍需真实服务案例验证",
                severity="high",
                rationale="兴趣和他人来聊的信号存在，但尚不足以直接证明顾问服务质量稳定。",
            ),
            CreatorRiskRecord(
                risk="持续输出节奏仍需建立",
                severity="medium",
                rationale="重新开始写作和分享是积极信号，但长期节奏与反馈闭环仍待观察。",
            ),
        ]

        evidence_index = {
            "creator_strengths": ["current_background", "strength_signals", "dissatisfaction"],
            "content_direction_hypotheses": ["career_goal", "current_background", "dissatisfaction"],
            "creator_risks": ["unresolved_questions", "career_goal"],
        }
        completeness_score = round(min(intake_packet.completeness_score, 0.92), 2)
        confidence_score = round(min(intake_packet.confidence_score, 0.88), 2)
        return CreatorStrengthPacketV2(
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            creator_strengths=creator_strengths[:3],
            content_direction_hypotheses=content_directions,
            creator_risks=creator_risks,
            evidence_index=evidence_index,
        )


class DeepSeekIntakeAgent:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedIntakeAgent | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedIntakeAgent()

    def analyze(
        self,
        profile_packet: ProfilePacket,
        *,
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
    ) -> IntakePacket:
        fallback_packet = self._fallback.analyze(
            profile_packet,
            memory_summary=memory_summary,
            memory_facts=memory_facts,
        )
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "从用户 profile_packet 中抽取职业目标、现实约束、不满因素、优势信号和待确认问题，"
                "生成一个结构化的 intake packet。"
            ),
            "constraints": [
                "所有结论必须可追溯到 profile_packet 中的事实",
                "不编造用户未提供的信息",
                "不给出确定性的职业方向建议",
                "不把兴趣或外部评价直接当作已验证的能力结论",
            ],
            "profile_packet": profile_packet.model_dump(),
            "memory_summary": memory_summary,
            "memory_facts": memory_facts or [],
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": IntakePacket.model_json_schema(),
        }
        system_prompt = (
            "你是 AI Talent 产品工作流中的信息抽取 Agent。只返回 JSON。"
            "你的任务是从用户的 profile packet 中抽取职业背景、目标、约束、不满因素和优势信号，"
            "形成结构化的 intake packet。不要编造信息，不要给出职业建议。"
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = IntakePacket.model_validate(data)
            return sanitize_intake_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekNarrativeAgent:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedNarrativeAgent | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedNarrativeAgent()

    def analyze(self, intake_packet: IntakePacket) -> NarrativePacketV2:
        fallback_packet = self._fallback.analyze(intake_packet)
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "基于 intake packet 生成个人叙事 packet。"
                "需要包含清晰的叙事主线、叙事总结、叙事主题和支撑证据。"
            ),
            "constraints": [
                "叙事主线必须基于用户真实经历，不编造",
                "叙事应该把分散经历收束成统一主线",
                "不输出确定性的职业路径承诺",
                "叙事主题至少 2 个",
            ],
            "intake_packet": intake_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": NarrativePacketV2.model_json_schema(),
        }
        system_prompt = (
            "你是 AI Talent 产品工作流中的个人叙事 Agent。只返回 JSON。"
            "你的任务是基于用户的背景、目标和优势信号，生成一条清晰、自洽、可用于展示的个人叙事。"
            "不要编造经历，不要做确定性的职业承诺。"
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = NarrativePacketV2.model_validate(data)
            return sanitize_narrative_v2_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekWorkplaceStrengthAgent:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedWorkplaceStrengthAgent | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedWorkplaceStrengthAgent()

    def analyze(self, intake_packet: IntakePacket) -> WorkplaceStrengthPacket:
        fallback_packet = self._fallback.analyze(intake_packet)
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "基于 intake packet 识别用户的职场优势，"
                "区分核心优势与次级优势，每条优势附带理由和支撑证据。"
            ),
            "constraints": [
                "优势判断必须可追溯到用户输入中的具体信号",
                "不输出空泛褒奖或'样样都强'的结论",
                "核心优势最多 3 条，次级优势最多 2 条",
                "不把未验证的能力写成确定结论",
            ],
            "intake_packet": intake_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": WorkplaceStrengthPacket.model_json_schema(),
        }
        system_prompt = (
            "你是 AI Talent 产品工作流中的职场优势识别 Agent。只返回 JSON。"
            "你的任务是基于用户的背景和信号识别其职场核心优势和次级优势。"
            "每条优势需要明确的理由和证据。不要夸大，不要编造。"
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = WorkplaceStrengthPacket.model_validate(data)
            return sanitize_workplace_strength_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekCreatorStrengthAgent:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedCreatorStrengthAgent | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedCreatorStrengthAgent()

    def analyze(self, intake_packet: IntakePacket) -> CreatorStrengthPacketV2:
        fallback_packet = self._fallback.analyze(intake_packet)
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "基于 intake packet 识别用户的自媒体创作优势，"
                "给出内容方向假设和创作风险评估。"
            ),
            "constraints": [
                "不把兴趣直接等同于成熟能力",
                "不输出伪确定性的创作者成功承诺",
                "内容方向假设至少 2 个",
                "必须包含创作风险评估",
                "所有判断必须基于用户的真实背景和信号",
            ],
            "intake_packet": intake_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": CreatorStrengthPacketV2.model_json_schema(),
        }
        system_prompt = (
            "你是 AI Talent 产品工作流中的自媒体优势识别 Agent。只返回 JSON。"
            "你的任务是基于用户的背景和表达信号，识别其自媒体创作优势和适合的内容方向。"
            "必须保留不确定性，不做增长或影响力承诺。"
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = CreatorStrengthPacketV2.model_validate(data)
            return sanitize_creator_strength_v2_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class AITalentProductWorkflow:
    def __init__(
        self,
        *,
        llm_mode: ProductWorkflowMode = "rule",
        intake_agent: RuleBasedIntakeAgent | None = None,
        narrative_agent: RuleBasedNarrativeAgent | None = None,
        workplace_strength_agent: RuleBasedWorkplaceStrengthAgent | None = None,
        creator_strength_agent: RuleBasedCreatorStrengthAgent | None = None,
    ) -> None:
        defaults = resolve_product_components(llm_mode)
        self._intake_agent = intake_agent or defaults["intake_agent"]
        self._narrative_agent = narrative_agent or defaults["narrative_agent"]
        self._workplace_strength_agent = workplace_strength_agent or defaults["workplace_strength_agent"]
        self._creator_strength_agent = creator_strength_agent or defaults["creator_strength_agent"]
        self._graph = build_product_workflow_graph(
            intake_agent=self._intake_agent,
            narrative_agent=self._narrative_agent,
            workplace_strength_agent=self._workplace_strength_agent,
            creator_strength_agent=self._creator_strength_agent,
        ).compile()

    def run(
        self,
        *,
        profile_packet: dict[str, Any],
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
    ) -> dict[str, Any]:
        initial_state: ProductWorkflowState = {
            "profile_packet": profile_packet,
            "memory_summary": memory_summary,
            "memory_facts": memory_facts or [],
        }
        return self._graph.invoke(initial_state)


def build_product_workflow_graph(
    *,
    intake_agent: RuleBasedIntakeAgent | None = None,
    narrative_agent: RuleBasedNarrativeAgent | None = None,
    workplace_strength_agent: RuleBasedWorkplaceStrengthAgent | None = None,
    creator_strength_agent: RuleBasedCreatorStrengthAgent | None = None,
) -> StateGraph:
    intake_agent = intake_agent or RuleBasedIntakeAgent()
    narrative_agent = narrative_agent or RuleBasedNarrativeAgent()
    workplace_strength_agent = workplace_strength_agent or RuleBasedWorkplaceStrengthAgent()
    creator_strength_agent = creator_strength_agent or RuleBasedCreatorStrengthAgent()

    graph = StateGraph(ProductWorkflowState)
    graph.add_node("product_entry", product_entry)
    graph.add_node("intake_agent", lambda state: intake_node(state, intake_agent))
    graph.add_node("narrative_agent", lambda state: narrative_node(state, narrative_agent))
    graph.add_node("workplace_strength_agent", lambda state: workplace_strength_node(state, workplace_strength_agent))
    graph.add_node("creator_strength_agent", lambda state: creator_strength_node(state, creator_strength_agent))
    graph.add_node("product_merge", product_merge)

    graph.add_edge(START, "product_entry")
    graph.add_conditional_edges(
        "product_entry",
        route_after_product_entry,
        {
            "intake_agent": "intake_agent",
            "end": END,
        },
    )
    graph.add_edge("intake_agent", "narrative_agent")
    graph.add_edge("intake_agent", "workplace_strength_agent")
    graph.add_edge("intake_agent", "creator_strength_agent")
    graph.add_edge("narrative_agent", "product_merge")
    graph.add_edge("workplace_strength_agent", "product_merge")
    graph.add_edge("creator_strength_agent", "product_merge")
    graph.add_edge("product_merge", END)
    return graph


def ensure_product_defaults(state: ProductWorkflowState) -> ProductWorkflowState:
    safe_state: ProductWorkflowState = dict(state)
    safe_state.setdefault("memory_summary", "")
    safe_state.setdefault("memory_facts", [])
    safe_state.setdefault("errors", [])
    safe_state.setdefault("workflow_status", "in_progress")
    return safe_state


def product_entry(state: ProductWorkflowState) -> ProductWorkflowState:
    safe_state = ensure_product_defaults(state)
    try:
        validated_profile = ProfilePacket.model_validate(safe_state["profile_packet"]).model_dump()
    except ValidationError as exc:
        errors = list(safe_state["errors"])
        errors.append(f"Invalid profile_packet: {exc}")
        return {"workflow_status": "failed", "errors": errors}
    return {
        "profile_packet": validated_profile,
        "memory_summary": safe_state["memory_summary"],
        "memory_facts": safe_state["memory_facts"],
        "workflow_status": "in_progress",
        "errors": [],
    }


def route_after_product_entry(state: ProductWorkflowState) -> str:
    if state.get("workflow_status") == "failed":
        return "end"
    return "intake_agent"


def intake_node(state: ProductWorkflowState, agent: RuleBasedIntakeAgent) -> ProductWorkflowState:
    safe_state = ensure_product_defaults(state)
    profile_packet = ProfilePacket.model_validate(safe_state["profile_packet"])
    packet = agent.analyze(
        profile_packet,
        memory_summary=safe_state["memory_summary"],
        memory_facts=safe_state["memory_facts"],
    )
    return {"intake_packet": packet.model_dump()}


def narrative_node(state: ProductWorkflowState, agent: RuleBasedNarrativeAgent) -> ProductWorkflowState:
    intake_packet = IntakePacket.model_validate(state["intake_packet"])
    packet = agent.analyze(intake_packet)
    return {"narrative_packet_v2": packet.model_dump()}


def workplace_strength_node(
    state: ProductWorkflowState,
    agent: RuleBasedWorkplaceStrengthAgent,
) -> ProductWorkflowState:
    intake_packet = IntakePacket.model_validate(state["intake_packet"])
    packet = agent.analyze(intake_packet)
    return {"workplace_strength_packet": packet.model_dump()}


def creator_strength_node(
    state: ProductWorkflowState,
    agent: RuleBasedCreatorStrengthAgent,
) -> ProductWorkflowState:
    intake_packet = IntakePacket.model_validate(state["intake_packet"])
    packet = agent.analyze(intake_packet)
    return {"creator_strength_packet_v2": packet.model_dump()}


def product_merge(state: ProductWorkflowState) -> ProductWorkflowState:
    return {"workflow_status": "complete"}


def normalize_text(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(str(text).split()).strip("，。； ")


def dedupe_strings(items: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        normalized = normalize_text(item)
        if not normalized:
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)
    return result


def is_signal_text(text: str) -> bool:
    if not text:
        return False
    if len(text) < 4:
        return False
    return text not in {"如果要挑几段经历", "方向会变"}


def build_profile_text(
    profile_packet: ProfilePacket,
    memory_summary: str,
    memory_facts: list[str],
) -> str:
    parts = [
        normalize_text(profile_packet.current_focus.core_question),
        normalize_text(profile_packet.current_focus.current_stage),
        normalize_text(profile_packet.current_focus.near_term_goal),
        *(normalize_text(item) for item in profile_packet.basic_info.career_history_summary),
        *(normalize_text(item) for item in profile_packet.basic_info.goals),
        *(normalize_text(item.summary or item.title) for item in profile_packet.highlight_moments),
        *(normalize_text(item) for item in profile_packet.user_language_notes.repeated_phrases),
        *(normalize_text(item) for item in profile_packet.user_language_notes.sensitive_topics),
        normalize_text(memory_summary),
        *(normalize_text(item) for item in memory_facts),
    ]
    return "\n".join(item for item in parts if item)


def has_any(items: list[str], keywords: tuple[str, ...]) -> bool:
    joined = "\n".join(items)
    return any(keyword in joined for keyword in keywords)


def match_evidence(items: list[str], keywords: tuple[str, ...]) -> list[str]:
    matched = [item for item in items if any(keyword in item for keyword in keywords)]
    return dedupe_strings(matched)[:3]


def fallback_strengths(intake_packet: IntakePacket) -> list[StrengthRecord]:
    fallback = [
        StrengthRecord(
            strength="结构化判断与解释",
            rationale="当前信息显示用户倾向把复杂经历整理成可理解判断。",
            supporting_evidence=intake_packet.strength_signals[:2],
        ),
        StrengthRecord(
            strength="跨角色整合",
            rationale="当前背景说明用户有在复杂环境中推进事情的经验。",
            supporting_evidence=intake_packet.current_background[:2],
        ),
        StrengthRecord(
            strength="职业反思与重新定位",
            rationale="当前任务本身来自用户对方向的主动反思与重估。",
            supporting_evidence=intake_packet.unresolved_questions[:2],
        ),
        StrengthRecord(
            strength="内容感知与表达兴趣",
            rationale="用户对写作、分享或内容表达有明确倾向。",
            supporting_evidence=intake_packet.career_goal[:2],
        ),
        StrengthRecord(
            strength="独立负责意识",
            rationale="用户经历中存在独立承担和推进结果的信号。",
            supporting_evidence=intake_packet.current_background[:2],
        ),
    ]
    return fallback


def ensure_strengths(existing: list[StrengthRecord], fallback: list[StrengthRecord]) -> list[StrengthRecord]:
    result = list(existing)
    seen = {item.strength for item in result}
    for item in fallback:
        if item.strength in seen:
            continue
        seen.add(item.strength)
        result.append(item)
    return result


def load_dotenv() -> None:
    try:
        import dotenv
        dotenv.load_dotenv()
    except ImportError:
        pass


def resolve_product_components(llm_mode: ProductWorkflowMode) -> dict[str, Any]:
    if llm_mode == "rule":
        return {
            "intake_agent": RuleBasedIntakeAgent(),
            "narrative_agent": RuleBasedNarrativeAgent(),
            "workplace_strength_agent": RuleBasedWorkplaceStrengthAgent(),
            "creator_strength_agent": RuleBasedCreatorStrengthAgent(),
        }

    load_dotenv()

    if llm_mode == "deepseek":
        client = DeepSeekBackendClient.from_env()
        return build_deepseek_product_components(client)

    # auto mode
    if os.getenv("DEEPSEEK_API_KEY"):
        client = DeepSeekBackendClient.from_env()
        return build_deepseek_product_components(client)

    return resolve_product_components("rule")


def build_deepseek_product_components(client: DeepSeekBackendClient) -> dict[str, Any]:
    rule_intake = RuleBasedIntakeAgent()
    rule_narrative = RuleBasedNarrativeAgent()
    rule_workplace = RuleBasedWorkplaceStrengthAgent()
    rule_creator = RuleBasedCreatorStrengthAgent()
    return {
        "intake_agent": DeepSeekIntakeAgent(client=client, fallback=rule_intake),
        "narrative_agent": DeepSeekNarrativeAgent(client=client, fallback=rule_narrative),
        "workplace_strength_agent": DeepSeekWorkplaceStrengthAgent(client=client, fallback=rule_workplace),
        "creator_strength_agent": DeepSeekCreatorStrengthAgent(client=client, fallback=rule_creator),
    }


def sanitize_intake_packet(packet: IntakePacket, fallback: IntakePacket) -> IntakePacket:
    current_background = packet.current_background[:6] or fallback.current_background[:6]
    career_goal = packet.career_goal[:5] or fallback.career_goal[:5]
    dissatisfaction = packet.dissatisfaction[:5] or fallback.dissatisfaction[:5]
    constraints = packet.constraints[:5] or fallback.constraints[:5]
    strength_signals = packet.strength_signals[:5] or fallback.strength_signals[:5]
    unresolved_questions = packet.unresolved_questions[:5] or fallback.unresolved_questions[:5]
    evidence_index = packet.evidence_index or fallback.evidence_index
    completeness_score = max(0.0, min(packet.completeness_score, 0.95))
    confidence_score = max(0.0, min(packet.confidence_score, 0.9))
    return IntakePacket(
        status=packet.status,
        completeness_score=round(completeness_score, 2),
        confidence_score=round(confidence_score, 2),
        current_background=current_background,
        career_goal=career_goal,
        dissatisfaction=dissatisfaction,
        constraints=constraints,
        strength_signals=strength_signals,
        unresolved_questions=unresolved_questions,
        evidence_index=evidence_index,
    )


def sanitize_narrative_v2_packet(packet: NarrativePacketV2, fallback: NarrativePacketV2) -> NarrativePacketV2:
    core_narrative = packet.core_narrative or fallback.core_narrative
    narrative_summary = packet.narrative_summary or fallback.narrative_summary
    narrative_themes = packet.narrative_themes[:6] or fallback.narrative_themes[:6]
    supporting_evidence = packet.supporting_evidence[:6] or fallback.supporting_evidence[:6]
    if len(narrative_themes) < 2:
        narrative_themes = fallback.narrative_themes[:6]
    completeness_score = max(0.0, min(packet.completeness_score, 0.95))
    confidence_score = max(0.0, min(packet.confidence_score, 0.92))
    return NarrativePacketV2(
        status=packet.status,
        completeness_score=round(completeness_score, 2),
        confidence_score=round(confidence_score, 2),
        core_narrative=core_narrative,
        narrative_summary=narrative_summary,
        narrative_themes=narrative_themes,
        supporting_evidence=supporting_evidence,
    )


def sanitize_workplace_strength_packet(
    packet: WorkplaceStrengthPacket,
    fallback: WorkplaceStrengthPacket,
) -> WorkplaceStrengthPacket:
    core_strengths = packet.core_strengths[:3] or fallback.core_strengths[:3]
    secondary_strengths = packet.secondary_strengths[:2] or fallback.secondary_strengths[:2]
    open_questions = packet.open_questions[:3] or fallback.open_questions[:3]
    evidence_index = packet.evidence_index or fallback.evidence_index
    if len(core_strengths) < 2:
        core_strengths = fallback.core_strengths[:3]
    completeness_score = max(0.0, min(packet.completeness_score, 0.93))
    confidence_score = max(0.0, min(packet.confidence_score, 0.9))
    return WorkplaceStrengthPacket(
        status=packet.status,
        completeness_score=round(completeness_score, 2),
        confidence_score=round(confidence_score, 2),
        core_strengths=core_strengths,
        secondary_strengths=secondary_strengths,
        open_questions=open_questions,
        evidence_index=evidence_index,
    )


def sanitize_creator_strength_v2_packet(
    packet: CreatorStrengthPacketV2,
    fallback: CreatorStrengthPacketV2,
) -> CreatorStrengthPacketV2:
    creator_strengths = packet.creator_strengths[:3] or fallback.creator_strengths[:3]
    content_direction_hypotheses = packet.content_direction_hypotheses[:4] or fallback.content_direction_hypotheses[:4]
    creator_risks = packet.creator_risks[:4] or fallback.creator_risks[:4]
    evidence_index = packet.evidence_index or fallback.evidence_index
    if len(content_direction_hypotheses) < 2:
        content_direction_hypotheses = fallback.content_direction_hypotheses[:4]
    if len(creator_risks) < 2:
        creator_risks = fallback.creator_risks[:4]
    completeness_score = max(0.0, min(packet.completeness_score, 0.92))
    confidence_score = max(0.0, min(packet.confidence_score, 0.88))
    return CreatorStrengthPacketV2(
        status=packet.status,
        completeness_score=round(completeness_score, 2),
        confidence_score=round(confidence_score, 2),
        creator_strengths=creator_strengths,
        content_direction_hypotheses=content_direction_hypotheses,
        creator_risks=creator_risks,
        evidence_index=evidence_index,
    )
