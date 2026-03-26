from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

from .profile_agent import HighlightMoment, ProfilePacket


WorkflowStatus = Literal["in_progress", "complete", "failed"]
PacketStatus = Literal["complete", "partial"]
BackendLLMMode = Literal["auto", "rule", "deepseek"]

TALENT_LEXICON: list[dict[str, Any]] = [
    {"label": "高敏感", "categories": {"transition", "personal_growth", "content"}, "keywords": ("低谷", "burnout", "压力", "没感觉", "卡住", "受挫"), "base": 0.61},
    {"label": "高审美", "categories": {"content", "education"}, "keywords": ("写作", "内容", "表达", "文字", "采访", "分享"), "base": 0.61},
    {"label": "高共情", "categories": {"content", "leadership", "personal_growth"}, "keywords": ("帮助别人", "理解别人", "理解他人", "采访", "咨询", "交流"), "base": 0.67},
    {"label": "高洞察", "categories": {"transition", "personal_growth", "content"}, "keywords": ("意识到", "重新看", "反思", "看清", "洞察", "理解复杂"), "base": 0.68},
    {"label": "强叙事感", "categories": {"content", "leadership"}, "keywords": ("写作", "分享", "表达", "内容", "讲清楚", "故事"), "base": 0.69},
    {"label": "强整合力", "categories": {"project", "achievement", "career"}, "keywords": ("项目", "上线", "推进", "负责", "协调", "产品", "落地"), "base": 0.70},
    {"label": "强表达欲", "categories": {"content", "leadership"}, "keywords": ("表达", "写", "分享", "输出", "讲"), "base": 0.64},
    {"label": "高感知力", "categories": {"content", "personal_growth"}, "keywords": ("感受", "有能量", "没感觉", "状态", "体验"), "base": 0.62},
    {"label": "高自驱", "categories": {"achievement", "project", "career"}, "keywords": ("独立", "主动", "推进", "负责", "扛"), "base": 0.65},
    {"label": "结果导向", "categories": {"achievement", "project", "career"}, "keywords": ("上线", "结果", "落地", "推进", "做成"), "base": 0.66},
    {"label": "目标感强", "categories": {"career", "transition"}, "keywords": ("目标", "方向", "想要", "规划", "转向"), "base": 0.60},
    {"label": "学习力强", "categories": {"education", "project", "transition"}, "keywords": ("学习", "研究", "摸索", "理解复杂", "校园"), "base": 0.61},
    {"label": "适应力强", "categories": {"transition", "career", "personal_growth"}, "keywords": ("转", "调整", "重新", "适应", "换方向"), "base": 0.62},
    {"label": "抗压成长型", "categories": {"personal_growth", "transition"}, "keywords": ("低谷", "burnout", "压力", "受挫", "不太顺利"), "base": 0.63},
    {"label": "反思力强", "categories": {"transition", "personal_growth", "content"}, "keywords": ("反思", "意识到", "重新看", "看清", "想过"), "base": 0.66},
    {"label": "连接能力强", "categories": {"leadership", "content"}, "keywords": ("交流", "连接", "采访", "帮助别人", "影响"), "base": 0.64},
    {"label": "影响力潜质", "categories": {"leadership", "content"}, "keywords": ("影响", "带人", "分享", "被看见", "来找我聊"), "base": 0.65},
    {"label": "主体性强", "categories": {"achievement", "project"}, "keywords": ("独立", "负责", "主动", "扛起", "第一次"), "base": 0.67},
    {"label": "好奇心强", "categories": {"education", "content", "transition"}, "keywords": ("采访", "理解别人", "探索", "好奇", "校园媒体"), "base": 0.62},
    {"label": "创造力强", "categories": {"content", "project"}, "keywords": ("写作", "内容", "创作", "表达", "分享"), "base": 0.62},
    {"label": "共创型", "categories": {"leadership", "project"}, "keywords": ("协调", "跨团队", "一起", "合作", "共创"), "base": 0.64},
    {"label": "组织力强", "categories": {"project", "leadership"}, "keywords": ("协调", "推进", "负责", "组织", "跨团队"), "base": 0.67},
    {"label": "方法论意识强", "categories": {"project", "content", "career"}, "keywords": ("方法论", "讲清楚", "结构", "框架", "理解复杂"), "base": 0.66},
    {"label": "深度思考型", "categories": {"transition", "content", "personal_growth"}, "keywords": ("思考", "理解复杂", "洞察", "反思", "重新看"), "base": 0.65},
    {"label": "体验感知强", "categories": {"content", "personal_growth"}, "keywords": ("有能量", "没感觉", "感受", "体验", "状态"), "base": 0.61},
    {"label": "边界感强", "categories": {"transition", "personal_growth"}, "keywords": ("什么样的工作生活", "不想", "不适合", "边界", "越来越没感觉"), "base": 0.60},
    {"label": "复盘能力强", "categories": {"transition", "personal_growth", "project"}, "keywords": ("重新看", "总结", "回看", "复盘", "意识到"), "base": 0.64},
    {"label": "直觉强", "categories": {"transition", "content"}, "keywords": ("感觉", "意识到", "直觉", "我发现"), "base": 0.58},
    {"label": "审题能力强", "categories": {"project", "content", "career"}, "keywords": ("讲清楚", "理解复杂", "问题", "帮助别人理解", "解释"), "base": 0.65},
    {"label": "迁移能力强", "categories": {"transition", "project", "career"}, "keywords": ("转向", "迁移", "换方向", "跨团队", "从0"), "base": 0.63},
]


SELF_MEDIA_TALENT_LEXICON: list[dict[str, Any]] = [
    {"label": "高敏感", "categories": {"transition", "personal_growth", "content"}, "keywords": ("burnout", "低谷", "受挫", "卡住", "失衡", "消耗"), "base": 0.68},
    {"label": "高共情", "categories": {"content", "leadership", "personal_growth"}, "keywords": ("帮助别人", "理解别人", "采访", "倾听", "陪伴", "共情"), "base": 0.69},
    {"label": "高洞察", "categories": {"transition", "personal_growth", "content"}, "keywords": ("看见", "洞察", "理解", "判断", "观察", "意识到"), "base": 0.7},
    {"label": "高审美", "categories": {"content", "education"}, "keywords": ("审美", "美感", "设计", "视觉", "表达", "内容"), "base": 0.64},
    {"label": "高感知力", "categories": {"content", "personal_growth"}, "keywords": ("感受", "感知", "氛围", "细节", "变化", "状态"), "base": 0.66},
    {"label": "直觉力强", "categories": {"transition", "content", "personal_growth"}, "keywords": ("直觉", "感觉", "判断", "本能", "嗅觉"), "base": 0.63},
    {"label": "观察力强", "categories": {"content", "education", "personal_growth"}, "keywords": ("观察", "看见", "细节", "采访", "记录"), "base": 0.66},
    {"label": "强表达欲", "categories": {"content", "leadership"}, "keywords": ("写作", "分享", "表达", "输出", "讲述", "内容"), "base": 0.68},
    {"label": "强叙事感", "categories": {"content", "leadership"}, "keywords": ("故事", "叙事", "写作", "表达", "内容", "讲清楚"), "base": 0.69},
    {"label": "共鸣力强", "categories": {"content", "leadership", "personal_growth"}, "keywords": ("共鸣", "被看见", "反馈", "打动", "理解", "连接"), "base": 0.67},
    {"label": "连接力强", "categories": {"leadership", "content", "project"}, "keywords": ("连接", "协作", "沟通", "带人", "桥梁", "跨团队"), "base": 0.67},
    {"label": "治愈力强", "categories": {"content", "personal_growth"}, "keywords": ("安慰", "疗愈", "鼓励", "支持", "帮助", "陪伴"), "base": 0.62},
    {"label": "主体性强", "categories": {"transition", "career", "personal_growth"}, "keywords": ("主动", "选择", "决定", "重新", "不想再", "想清楚"), "base": 0.68},
    {"label": "边界感强", "categories": {"transition", "personal_growth"}, "keywords": ("边界", "不想再", "消耗", "取舍", "拒绝", "保护自己"), "base": 0.64},
    {"label": "清醒感强", "categories": {"transition", "career", "personal_growth"}, "keywords": ("清醒", "现实", "看清", "判断", "取舍", "代价"), "base": 0.64},
    {"label": "内核稳定", "categories": {"personal_growth", "transition"}, "keywords": ("稳定", "笃定", "踏实", "扛住", "慢下来"), "base": 0.6},
    {"label": "自洽感强", "categories": {"transition", "personal_growth"}, "keywords": ("自洽", "舒服", "适合", "一致", "对得上"), "base": 0.61},
    {"label": "反思力强", "categories": {"transition", "personal_growth", "content"}, "keywords": ("反思", "复盘", "意识到", "重新理解", "想明白"), "base": 0.69},
    {"label": "复盘力强", "categories": {"transition", "project", "personal_growth"}, "keywords": ("复盘", "总结", "迭代", "改进", "回看"), "base": 0.66},
    {"label": "强整合力", "categories": {"project", "achievement", "career"}, "keywords": ("项目", "跨团队", "整合", "推进", "复杂", "产品"), "base": 0.69},
    {"label": "创造力强", "categories": {"content", "project", "education"}, "keywords": ("创作", "创造", "策划", "内容", "想法", "新东西"), "base": 0.66},
    {"label": "学习力强", "categories": {"education", "project", "transition"}, "keywords": ("学习", "快速上手", "转型", "探索", "新的领域"), "base": 0.64},
    {"label": "长期主义", "categories": {"career", "personal_growth", "project"}, "keywords": ("长期", "持续", "慢慢来", "积累", "长期价值"), "base": 0.62},
    {"label": "生命力强", "categories": {"transition", "personal_growth", "content"}, "keywords": ("恢复", "反弹", "生命力", "重新开始", "韧性"), "base": 0.67},
    {"label": "活人感强", "categories": {"content", "personal_growth"}, "keywords": ("真实", "鲜活", "活人感", "真诚", "状态"), "base": 0.61},
    {"label": "松弛感强", "categories": {"personal_growth", "content"}, "keywords": ("松弛", "放松", "不拧巴", "自然", "轻盈"), "base": 0.59},
    {"label": "氛围感强", "categories": {"content", "education"}, "keywords": ("氛围", "气质", "画面", "质感", "风格"), "base": 0.58},
    {"label": "美感在线", "categories": {"content", "education"}, "keywords": ("美感", "审美", "风格", "视觉", "质感"), "base": 0.6},
    {"label": "故事感强", "categories": {"content", "leadership", "personal_growth"}, "keywords": ("故事", "讲述", "叙事", "经历", "节点"), "base": 0.67},
    {"label": "人感强", "categories": {"content", "leadership", "personal_growth"}, "keywords": ("人感", "人物", "人味", "真实", "关系"), "base": 0.58},
]

TALENT_LEXICON = SELF_MEDIA_TALENT_LEXICON


class PsychHypothesis(BaseModel):
    hypothesis_id: str
    label: str
    hypothesis: str
    confidence: float
    supporting_evidence: list[str] = Field(default_factory=list)
    counter_evidence: list[str] = Field(default_factory=list)
    needs_validation: bool = False


class IdentityAnchorRecord(BaseModel):
    anchor: str
    confidence: float
    evidence: list[str] = Field(default_factory=list)


class WorkStyleSignal(BaseModel):
    signal: str
    confidence: float
    evidence: list[str] = Field(default_factory=list)


class RiskFlag(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high"]
    confidence: float
    evidence: list[str] = Field(default_factory=list)


class TalentTag(BaseModel):
    label: str
    confidence: float
    evidence: list[str] = Field(default_factory=list)
    needs_validation: bool = False


class PsychPayload(BaseModel):
    psych_hypotheses: list[PsychHypothesis] = Field(default_factory=list)
    talents: list[TalentTag] = Field(default_factory=list)
    identity_anchors: list[IdentityAnchorRecord] = Field(default_factory=list)
    work_style_signals: list[WorkStyleSignal] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)


class PsychPacket(BaseModel):
    packet_type: Literal["psych"] = "psych"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    missing_fields: list[str] = Field(default_factory=list)
    evidence_index: dict[str, list[str]] = Field(default_factory=dict)
    payload: PsychPayload


class CareerPath(BaseModel):
    path_id: str
    title: str
    time_horizon: Literal["short_term", "mid_term", "long_term"]
    fit_score: float
    why_fit: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)


class CareerPathRisk(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high"]
    related_path_ids: list[str] = Field(default_factory=list)
    rationale: str


class CareerPayload(BaseModel):
    career_paths: list[CareerPath] = Field(default_factory=list)
    recommended_path_ids: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    path_risks: list[CareerPathRisk] = Field(default_factory=list)


class CareerPacket(BaseModel):
    packet_type: Literal["career"] = "career"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    missing_fields: list[str] = Field(default_factory=list)
    payload: CareerPayload


class NarrativeTheme(BaseModel):
    theme: str
    confidence: float
    related_highlight_ids: list[str] = Field(default_factory=list)


class NarrativeVariant(BaseModel):
    name: str
    summary: str
    supporting_talent_labels: list[str] = Field(default_factory=list)
    supporting_highlight_ids: list[str] = Field(default_factory=list)


class NarrativePayload(BaseModel):
    core_narrative: str
    narrative_summary: str
    narrative_themes: list[NarrativeTheme] = Field(default_factory=list)
    narrative_variants: list[NarrativeVariant] = Field(default_factory=list)
    positioning_keywords: list[str] = Field(default_factory=list)


class NarrativePacket(BaseModel):
    packet_type: Literal["narrative"] = "narrative"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    missing_fields: list[str] = Field(default_factory=list)
    payload: NarrativePayload


class CreatorDirection(BaseModel):
    direction: str
    rationale: list[str] = Field(default_factory=list)
    sample_topics: list[str] = Field(default_factory=list)


class CreatorRisk(BaseModel):
    risk: str
    severity: Literal["low", "medium", "high"]
    rationale: str


class CreatorPayload(BaseModel):
    creator_fit_score: float
    creator_fit_assessment: str
    content_directions: list[CreatorDirection] = Field(default_factory=list)
    audience_hypotheses: list[str] = Field(default_factory=list)
    operating_suggestions: list[str] = Field(default_factory=list)
    creator_risks: list[CreatorRisk] = Field(default_factory=list)


class CreatorPacket(BaseModel):
    packet_type: Literal["creator"] = "creator"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    missing_fields: list[str] = Field(default_factory=list)
    payload: CreatorPayload


class SummaryPayload(BaseModel):
    summary_overview: str
    top_takeaways: list[str] = Field(default_factory=list)
    cross_agent_signals: list[str] = Field(default_factory=list)
    export_sections: list[str] = Field(default_factory=list)


class SummaryPacket(BaseModel):
    packet_type: Literal["summary"] = "summary"
    version: str = "v1"
    status: PacketStatus = "complete"
    completeness_score: float
    confidence_score: float
    missing_fields: list[str] = Field(default_factory=list)
    payload: SummaryPayload


class BackendWorkflowState(TypedDict, total=False):
    profile_packet: dict[str, Any]
    memory_summary: str
    memory_facts: list[str]
    psych_packet: dict[str, Any]
    career_packet: dict[str, Any]
    narrative_packet: dict[str, Any]
    creator_packet: dict[str, Any]
    summary_packet: dict[str, Any]
    workflow_status: WorkflowStatus
    errors: list[str]


class DeepSeekBackendClient:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-chat",
        temperature: float = 0.3,
    ) -> None:
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model = model
        self._temperature = temperature

    @classmethod
    def from_env(cls) -> DeepSeekBackendClient:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY is required for deepseek mode.")
        return cls(
            api_key=api_key,
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            temperature=float(os.getenv("DEEPSEEK_TEMPERATURE", "0.3")),
        )

    def chat_json(self, system_prompt: str, payload: dict[str, Any], *, max_tokens: int) -> dict[str, Any]:
        response = self._client.chat.completions.create(
            model=self._model,
            temperature=self._temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
        )
        content = response.choices[0].message.content or ""
        if not content.strip():
            raise ValueError("DeepSeek returned empty content.")
        return json.loads(content)


class RuleBasedPsychAnalyzer:
    def analyze(
        self,
        profile_packet: ProfilePacket,
        *,
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
    ) -> PsychPacket:
        memory_facts = memory_facts or []
        highlights = profile_packet.highlight_moments
        evidence_index: dict[str, list[str]] = {}

        hypotheses: list[PsychHypothesis] = []
        talents: list[TalentTag] = []
        identity_anchors: list[IdentityAnchorRecord] = []
        work_style_signals: list[WorkStyleSignal] = []
        risk_flags: list[RiskFlag] = []

        expression_evidence = collect_evidence_lines(
            profile_packet,
            categories={"content", "leadership"},
            keywords=("写", "表达", "分享", "采访", "解释", "咨询", "帮助别人", "内容"),
        )
        project_evidence = collect_evidence_lines(
            profile_packet,
            categories={"project", "achievement", "career"},
            keywords=("项目", "上线", "推进", "负责", "协调", "产品", "落地"),
        )
        transition_evidence = collect_evidence_lines(
            profile_packet,
            categories={"transition", "personal_growth"},
            keywords=("转", "换方向", "改变", "重新", "低谷", "burnout", "受挫", "压力"),
        )

        if expression_evidence:
            confidence = score_from_evidence(expression_evidence)
            hypotheses.append(
                PsychHypothesis(
                    hypothesis_id="psy_h_001",
                    label="表达驱动型成就感",
                    hypothesis="用户更可能在兼具表达、解释和帮助他人理解的角色中获得持续能量。",
                    confidence=confidence,
                    supporting_evidence=expression_evidence,
                    needs_validation=confidence < 0.72,
                )
            )
            identity_anchors.append(
                IdentityAnchorRecord(
                    anchor="把复杂事情讲清楚的人",
                    confidence=confidence,
                    evidence=expression_evidence[:3],
                )
            )
            work_style_signals.append(
                WorkStyleSignal(
                    signal="偏好带有表达、解释或帮助他人理解的工作内容。",
                    confidence=confidence,
                    evidence=expression_evidence[:3],
                )
            )
            evidence_index["psych_hypotheses.psy_h_001"] = collect_evidence_refs(
                highlights,
                categories={"content", "leadership"},
                keywords=("写", "表达", "分享", "采访", "解释", "咨询"),
            )
            evidence_index["identity_anchors[0]"] = evidence_index["psych_hypotheses.psy_h_001"]

        if project_evidence:
            confidence = score_from_evidence(project_evidence, base=0.66)
            hypotheses.append(
                PsychHypothesis(
                    hypothesis_id="psy_h_002",
                    label="复杂协作与整合能力",
                    hypothesis="用户具备处理复杂协作、跨角色推进和抽象信息整合的能力。",
                    confidence=confidence,
                    supporting_evidence=project_evidence,
                    needs_validation=confidence < 0.72,
                )
            )
            identity_anchors.append(
                IdentityAnchorRecord(
                    anchor="能把复杂事情推进落地的人",
                    confidence=confidence,
                    evidence=project_evidence[:3],
                )
            )
            work_style_signals.append(
                WorkStyleSignal(
                    signal="能够承担复杂协作和推进责任，但更需要看到工作的意义与影响。",
                    confidence=confidence,
                    evidence=project_evidence[:3],
                )
            )
            evidence_index["psych_hypotheses.psy_h_002"] = collect_evidence_refs(
                highlights,
                categories={"project", "achievement", "career"},
                keywords=("项目", "上线", "推进", "负责", "协调", "产品"),
            )

        if transition_evidence:
            confidence = score_from_evidence(transition_evidence, base=0.64)
            hypotheses.append(
                PsychHypothesis(
                    hypothesis_id="psy_h_003",
                    label="角色匹配度敏感",
                    hypothesis="用户对角色是否匹配自身价值感和长期能量较为敏感，出现偏差时会主动反思并寻求调整。",
                    confidence=confidence,
                    supporting_evidence=transition_evidence,
                    needs_validation=confidence < 0.72,
                )
            )
            identity_anchors.append(
                IdentityAnchorRecord(
                    anchor="会主动反思并调整方向的人",
                    confidence=confidence,
                    evidence=transition_evidence[:3],
                )
            )
            work_style_signals.append(
                WorkStyleSignal(
                    signal="对长期能量消耗和角色错配较敏感，适合定期校准方向。",
                    confidence=confidence,
                    evidence=transition_evidence[:3],
                )
            )
            evidence_index["psych_hypotheses.psy_h_003"] = collect_evidence_refs(
                highlights,
                categories={"transition", "personal_growth"},
                keywords=("转", "改变", "重新", "低谷", "burnout", "受挫", "压力"),
            )
            risk_flags.append(
                RiskFlag(
                    risk="长期角色错配风险",
                    severity="high",
                    confidence=confidence,
                    evidence=transition_evidence[:3],
                )
            )

        focus_text = build_focus_text(profile_packet)
        if any(token in focus_text for token in ("还是", "转向", "继续", "换方向", "职业问题")):
            evidence = [profile_packet.current_focus.core_question]
            if profile_packet.current_focus.near_term_goal:
                evidence.append(profile_packet.current_focus.near_term_goal)
            risk_flags.append(
                RiskFlag(
                    risk="在方向尚未明确时容易持续内耗",
                    severity="medium",
                    confidence=0.71,
                    evidence=[item for item in evidence if item][:2],
                )
            )

        if not hypotheses:
            fallback_evidence = collect_generic_evidence(profile_packet, memory_summary, memory_facts)
            hypotheses.append(
                PsychHypothesis(
                    hypothesis_id="psy_h_000",
                    label="信息不足下的初步行为假设",
                    hypothesis="当前材料显示用户正在寻找更匹配自身动机和长期方向的角色，但仍需要更多证据验证。",
                    confidence=0.58,
                    supporting_evidence=fallback_evidence,
                    needs_validation=True,
                )
            )

        talents = infer_talents(
            profile_packet,
            expression_evidence=expression_evidence,
            project_evidence=project_evidence,
            transition_evidence=transition_evidence,
        )

        completeness_score = round(
            min(
                0.45
                + min(len(hypotheses), 3) * 0.12
                + min(len(talents), 5) * 0.03
                + min(len(identity_anchors), 3) * 0.05
                + min(len(risk_flags), 2) * 0.05,
                0.92,
            ),
            2,
        )
        confidence_score = round(
            sum(item.confidence for item in hypotheses) / len(hypotheses),
            2,
        )
        missing_fields: list[str] = []
        status: PacketStatus = "complete"
        if profile_packet.collection_status != "complete":
            missing_fields.append("profile_packet.collection_status")
            if confidence_score < 0.72:
                status = "partial"

        packet = PsychPacket(
            status=status,
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            missing_fields=missing_fields,
            evidence_index=evidence_index,
            payload=PsychPayload(
                psych_hypotheses=hypotheses[:3],
                talents=talents[:5],
                identity_anchors=dedupe_anchor_records(identity_anchors)[:3],
                work_style_signals=dedupe_signal_records(work_style_signals)[:3],
                risk_flags=dedupe_risk_flags(risk_flags)[:3],
            ),
        )
        return packet


class RuleBasedCareerPlanner:
    def plan(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
    ) -> CareerPacket:
        paths: list[CareerPath] = []

        focus_text = build_focus_text(profile_packet)
        anchors_text = " ".join(item.anchor for item in psych_packet.payload.identity_anchors)
        signals_text = " ".join(item.signal for item in psych_packet.payload.work_style_signals)
        joined_context = " ".join([focus_text, anchors_text, signals_text])

        has_expression = any(token in joined_context for token in ("表达", "写作", "咨询", "讲清楚", "帮助他人", "内容"))
        has_product = any(token in joined_context for token in ("产品", "项目", "推进", "落地", "复杂协作"))

        if has_expression:
            paths.append(
                CareerPath(
                    path_id="career_01",
                    title="表达驱动的顾问 / 教练 / 内容型路径",
                    time_horizon="mid_term",
                    fit_score=0.84,
                    why_fit=[
                        "身份锚点反复指向表达、解释和帮助他人理解。",
                        "工作风格信号显示用户更容易在输出与引导型工作中获得持续能量。",
                        "多个高光时刻与写作、分享或解释复杂问题相关。",
                    ],
                    requirements=[
                        "持续输出可见内容或案例",
                        "形成清晰定位",
                        "通过小规模服务验证价值",
                    ],
                    tradeoffs=[
                        "前期收入与身份稳定性可能波动更大。",
                        "需要更主动地做外部验证和信任积累。",
                    ],
                )
            )

        if has_product:
            paths.append(
                CareerPath(
                    path_id="career_02",
                    title="产品战略 / AI 产品顾问路径",
                    time_horizon="short_term",
                    fit_score=0.8,
                    why_fit=[
                        "用户具备复杂协作、推进和整合能力。",
                        "现有经历里已经有产品与项目落地基础。",
                        "这条路径可以保留已有职业资本，同时向更高价值的问题定义靠近。",
                    ],
                    requirements=[
                        "进一步强化策略表达与案例沉淀",
                        "明确想服务的业务场景或行业",
                        "把执行经验转译成方法论资产",
                    ],
                    tradeoffs=[
                        "如果角色仍然过度偏执行，能量消耗问题可能继续存在。",
                        "需要主动争取更靠近战略与沟通的职责。",
                    ],
                )
            )

        if has_expression and has_product:
            paths.append(
                CareerPath(
                    path_id="career_03",
                    title="产品 + 表达的复合型路径",
                    time_horizon="mid_term",
                    fit_score=0.88,
                    why_fit=[
                        "用户同时具备复杂推进能力和表达驱动力。",
                        "复合路径可以减少一次性完全转型的风险。",
                        "这条路径更符合从已有职业资本向新身份迁移的节奏。",
                    ],
                    requirements=[
                        "明确复合定位，例如 AI 产品顾问 / 职业表达型顾问",
                        "同步经营案例、内容和方法论",
                        "设计过渡期实验，而不是一次性切换",
                    ],
                    tradeoffs=[
                        "并行路径会带来更高的时间与能量管理压力。",
                        "定位如果不够清晰，外部认知会比较模糊。",
                    ],
                )
            )

        if not paths:
            paths.append(
                CareerPath(
                    path_id="career_00",
                    title="现有职业资本内的探索型过渡路径",
                    time_horizon="short_term",
                    fit_score=0.67,
                    why_fit=[
                        "当前信息还不足以支持激进转向。",
                        "先在现有轨道内做小规模试探，能降低决策成本。",
                    ],
                    requirements=[
                        "明确接下来 4 到 8 周的实验目标",
                        "补齐更多关于动机与能力的验证信息",
                    ],
                    tradeoffs=[
                        "可能无法立刻解决身份焦虑。",
                        "需要接受一段时间的模糊过渡期。",
                    ],
                )
            )

        ranked_paths = sorted(paths, key=lambda item: item.fit_score, reverse=True)
        recommended_path_ids = [item.path_id for item in ranked_paths[: min(2, len(ranked_paths))]]
        next_steps = build_next_steps(ranked_paths[0], psych_packet)
        path_risks = build_path_risks(ranked_paths, psych_packet)

        completeness_score = round(
            min(0.55 + min(len(ranked_paths), 3) * 0.1 + len(next_steps) * 0.04, 0.91),
            2,
        )
        confidence_score = round(
            min(
                0.6
                + psych_packet.confidence_score * 0.25
                + (ranked_paths[0].fit_score - 0.65) * 0.2,
                0.9,
            ),
            2,
        )

        status: PacketStatus = "complete"
        missing_fields: list[str] = []
        if psych_packet.status != "complete":
            status = "partial"
            missing_fields.append("psych_packet.status")

        packet = CareerPacket(
            status=status,
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            missing_fields=missing_fields,
            payload=CareerPayload(
                career_paths=ranked_paths[:3],
                recommended_path_ids=recommended_path_ids,
                next_steps=next_steps,
                path_risks=path_risks,
            ),
        )
        return packet


class RuleBasedNarrativePlanner:
    def plan(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
    ) -> NarrativePacket:
        highlights = profile_packet.highlight_moments
        top_talents = psych_packet.payload.talents[:3]
        top_talent_labels = [item.label for item in top_talents]
        story_highlights = select_story_highlights(highlights)

        narrative_summary = build_narrative_summary(
            profile_packet=profile_packet,
            top_talent_labels=top_talent_labels,
            story_highlights=story_highlights,
        )
        core_narrative = build_core_narrative(
            profile_packet=profile_packet,
            top_talent_labels=top_talent_labels,
            story_highlights=story_highlights,
        )

        themes = build_narrative_themes(
            profile_packet=profile_packet,
            psych_packet=psych_packet,
            story_highlights=story_highlights,
        )
        variants = build_narrative_variants(
            profile_packet=profile_packet,
            psych_packet=psych_packet,
            story_highlights=story_highlights,
        )
        positioning_keywords = dedupe_strings(
            top_talent_labels
            + [item.anchor for item in psych_packet.payload.identity_anchors[:2]]
            + [item.theme for item in themes[:2]]
        )[:6]

        status: PacketStatus = "complete"
        missing_fields: list[str] = []
        if len(highlights) < 3:
            status = "partial"
            missing_fields.append("profile_packet.highlight_moments")

        completeness_score = round(
            min(0.58 + len(themes) * 0.07 + len(variants) * 0.05, 0.9),
            2,
        )
        confidence_score = round(
            min(
                0.6
                + psych_packet.confidence_score * 0.22
                + min(len(story_highlights), 3) * 0.03,
                0.89,
            ),
            2,
        )

        return NarrativePacket(
            status=status,
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            missing_fields=missing_fields,
            payload=NarrativePayload(
                core_narrative=core_narrative,
                narrative_summary=narrative_summary,
                narrative_themes=themes[:3],
                narrative_variants=variants[:3],
                positioning_keywords=positioning_keywords,
            ),
        )


class RuleBasedCreatorPotentialAnalyzer:
    def assess(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
    ) -> CreatorPacket:
        focus_text = build_focus_text(profile_packet)
        talent_labels = [item.label for item in psych_packet.payload.talents]
        highlight_text = " ".join(
            f"{item.title} {item.summary}" for item in profile_packet.highlight_moments
        )
        joined = " ".join([focus_text, highlight_text, " ".join(talent_labels)])

        expression_hits = sum(
            1
            for token in ("写作", "表达", "分享", "内容", "讲清楚", "采访", "职业咨询")
            if token in joined
        )
        talent_hits = sum(
            1
            for label in talent_labels
            if label in {"强表达欲", "强叙事感", "高共情", "高洞察", "共鸣力强", "故事感强"}
        )
        content_highlights = [
            item
            for item in profile_packet.highlight_moments
            if item.category in {"content", "leadership", "transition"}
        ]

        creator_fit_score = round(
            min(0.46 + expression_hits * 0.05 + talent_hits * 0.04 + min(len(content_highlights), 3) * 0.04, 0.91),
            2,
        )
        creator_fit_assessment = build_creator_fit_assessment(
            creator_fit_score=creator_fit_score,
            profile_packet=profile_packet,
            psych_packet=psych_packet,
        )
        directions = build_creator_directions(profile_packet, psych_packet)
        audience_hypotheses = build_audience_hypotheses(profile_packet, psych_packet)
        operating_suggestions = build_operating_suggestions(profile_packet, psych_packet)
        creator_risks = build_creator_risks(psych_packet, creator_fit_score)

        status: PacketStatus = "complete"
        missing_fields: list[str] = []
        if creator_fit_score < 0.62:
            status = "partial"
            missing_fields.append("creator_fit_evidence")

        completeness_score = round(
            min(0.55 + len(directions) * 0.08 + len(audience_hypotheses) * 0.03, 0.9),
            2,
        )
        confidence_score = round(
            min(0.58 + creator_fit_score * 0.28 + psych_packet.confidence_score * 0.1, 0.88),
            2,
        )

        return CreatorPacket(
            status=status,
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            missing_fields=missing_fields,
            payload=CreatorPayload(
                creator_fit_score=creator_fit_score,
                creator_fit_assessment=creator_fit_assessment,
                content_directions=directions[:3],
                audience_hypotheses=audience_hypotheses[:3],
                operating_suggestions=operating_suggestions[:3],
                creator_risks=creator_risks[:3],
            ),
        )


class RuleBasedSummaryAgent:
    def summarize(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
        career_packet: CareerPacket,
        narrative_packet: NarrativePacket,
        creator_packet: CreatorPacket,
    ) -> SummaryPacket:
        top_path = career_packet.payload.career_paths[0].title if career_packet.payload.career_paths else "当前过渡路径"
        top_talents = "、".join(item.label for item in psych_packet.payload.talents[:3]) or "表达与洞察"
        creator_assessment = creator_packet.payload.creator_fit_assessment

        summary_overview = (
            f"用户当前处在职业重新定位阶段。心理分析显示其更稳定的优势集中在 {top_talents}，"
            f"职业规划最推荐的方向是“{top_path}”。个人叙事已经形成围绕关键转折与表达能力展开的主线，"
            f"而创作者分析认为：{creator_assessment}"
        )

        top_takeaways = dedupe_strings([
            f"职业方向上当前最值得优先验证的是：{top_path}",
            f"个人叙事的主线应围绕 {narrative_packet.payload.narrative_themes[0].theme}" if narrative_packet.payload.narrative_themes else "个人叙事已形成明确主线",
            creator_assessment,
        ])[:3]

        cross_agent_signals = dedupe_strings([
            "三个推荐分支都建立在同一份 profile_packet 和 psych_packet 之上",
            f"Agent 2 与 Agent 4 都把 {top_talents.split('、')[0]} 视为关键优势" if top_talents else "Agent 2 与 Agent 4 都指向稳定优势",
            f"Agent 3 与 Agent 5 都认为表达与解释能力是未来路径的重要杠杆" if any(
                token in summary_overview for token in ("表达", "讲清楚", "内容")
            ) else "职业路径与创作者方向需要继续验证共同杠杆",
        ])[:3]

        export_sections = [
            "career_packet",
            "narrative_packet",
            "creator_packet",
            "summary_packet",
        ]

        missing_fields: list[str] = []
        if not career_packet.payload.career_paths:
            missing_fields.append("career_packet.payload.career_paths")

        status: PacketStatus = "complete"
        if missing_fields:
            status = "partial"

        completeness_score = round(
            min(
                0.62
                + len(top_takeaways) * 0.06
                + len(cross_agent_signals) * 0.04,
                0.9,
            ),
            2,
        )
        confidence_score = round(
            min(
                (
                    psych_packet.confidence_score
                    + career_packet.confidence_score
                    + narrative_packet.confidence_score
                    + creator_packet.confidence_score
                ) / 4,
                0.89,
            ),
            2,
        )

        return SummaryPacket(
            status=status,
            completeness_score=completeness_score,
            confidence_score=confidence_score,
            missing_fields=missing_fields,
            payload=SummaryPayload(
                summary_overview=summary_overview,
                top_takeaways=top_takeaways,
                cross_agent_signals=cross_agent_signals,
                export_sections=export_sections,
            ),
        )


class DeepSeekPsychAnalyzer:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedPsychAnalyzer | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedPsychAnalyzer()

    def analyze(
        self,
        profile_packet: ProfilePacket,
        *,
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
    ) -> PsychPacket:
        fallback_packet = self._fallback.analyze(
            profile_packet,
            memory_summary=memory_summary,
            memory_facts=memory_facts,
        )
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "Produce a psychological-analysis packet grounded only in the provided user facts. "
                "Do not diagnose or give career advice."
            ),
            "constraints": [
                "all conclusions must be hypotheses, not diagnoses",
                "talents must be selected from the provided fixed lexicon only",
                "return exactly top 5 talents",
                "preserve factual grounding in evidence",
            ],
            "allowed_talent_lexicon": [item["label"] for item in TALENT_LEXICON],
            "profile_packet": profile_packet.model_dump(),
            "memory_summary": memory_summary,
            "memory_facts": memory_facts or [],
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": PsychPacket.model_json_schema(),
        }
        system_prompt = (
            "You are the Psychological Analysis Agent in a career-identity workflow. "
            "Return JSON only. "
            "Your job is to transform factual highlights into grounded psychological hypotheses, top-5 talent tags, identity anchors, work-style signals, and risk flags. "
            "Never invent facts. Never output clinical labels. Never give career recommendations."
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = PsychPacket.model_validate(data)
            return sanitize_psych_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekCareerPlanner:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedCareerPlanner | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedCareerPlanner()

    def plan(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
    ) -> CareerPacket:
        fallback_packet = self._fallback.plan(profile_packet, psych_packet)
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "Generate a career planning packet with 2 to 3 realistic path options, ranked recommendations, next steps, and path risks."
            ),
            "constraints": [
                "do not rewrite facts or psych conclusions",
                "do not produce personal narrative copy",
                "focus on path comparison and near-term validation steps",
            ],
            "profile_packet": profile_packet.model_dump(),
            "psych_packet": psych_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": CareerPacket.model_json_schema(),
        }
        system_prompt = (
            "You are the Career Planning Agent in a career-identity workflow. "
            "Return JSON only. "
            "Generate 2-3 plausible career directions based on the profile and psychological analysis. "
            "Be explicit about fit, tradeoffs, and concrete next steps."
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = CareerPacket.model_validate(data)
            return sanitize_career_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekNarrativePlanner:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedNarrativePlanner | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedNarrativePlanner()

    def plan(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
    ) -> NarrativePacket:
        fallback_packet = self._fallback.plan(profile_packet, psych_packet)
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "Create a personal narrative packet that connects talent labels from psychological analysis with concrete highlight moments from the profile."
            ),
            "constraints": [
                "do not invent events",
                "all narrative claims must be traceable to highlight moments",
                "focus on coherent self-story and positioning keywords, not career advice",
            ],
            "profile_packet": profile_packet.model_dump(),
            "psych_packet": psych_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": NarrativePacket.model_json_schema(),
        }
        system_prompt = (
            "You are the Personal Narrative Agent in a career-identity workflow. "
            "Return JSON only. "
            "Connect talents and highlight moments into a coherent, evidence-backed self-story. "
            "Do not invent biography. Do not give career path advice."
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = NarrativePacket.model_validate(data)
            return sanitize_narrative_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekCreatorPotentialAnalyzer:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedCreatorPotentialAnalyzer | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedCreatorPotentialAnalyzer()

    def assess(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
    ) -> CreatorPacket:
        fallback_packet = self._fallback.assess(profile_packet, psych_packet)
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "Assess creator potential, likely content directions, audience hypotheses, operating suggestions, and creator-specific risks."
            ),
            "constraints": [
                "focus on content and audience fit, not final report writing",
                "ground all directions in the user's actual profile and talents",
                "avoid generic influencer advice",
            ],
            "profile_packet": profile_packet.model_dump(),
            "psych_packet": psych_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": CreatorPacket.model_json_schema(),
        }
        system_prompt = (
            "You are the Creator Potential Agent in a career-identity workflow. "
            "Return JSON only. "
            "Assess whether the user is suited to creator-style output, what kinds of content fit naturally, and what risks or operating constraints matter."
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=2200)
            packet = CreatorPacket.model_validate(data)
            return sanitize_creator_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class DeepSeekSummaryAgent:
    def __init__(
        self,
        *,
        client: DeepSeekBackendClient,
        fallback: RuleBasedSummaryAgent | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedSummaryAgent()

    def summarize(
        self,
        profile_packet: ProfilePacket,
        psych_packet: PsychPacket,
        career_packet: CareerPacket,
        narrative_packet: NarrativePacket,
        creator_packet: CreatorPacket,
    ) -> SummaryPacket:
        fallback_packet = self._fallback.summarize(
            profile_packet,
            psych_packet,
            career_packet,
            narrative_packet,
            creator_packet,
        )
        payload = {
            "instruction": "Return valid json only.",
            "task": (
                "Produce an export-only summary packet that compresses the parallel agent outputs into one overview."
            ),
            "constraints": [
                "do not add new facts or judgments beyond existing packets",
                "this is export-only, not a replacement for the three frontend subviews",
                "focus on top takeaways and cross-agent signals",
            ],
            "profile_packet": profile_packet.model_dump(),
            "psych_packet": psych_packet.model_dump(),
            "career_packet": career_packet.model_dump(),
            "narrative_packet": narrative_packet.model_dump(),
            "creator_packet": creator_packet.model_dump(),
            "fallback_packet_shape": fallback_packet.model_dump(),
            "required_output_json_schema": SummaryPacket.model_json_schema(),
        }
        system_prompt = (
            "You are the Summary Agent in a career-identity workflow. "
            "Return JSON only. "
            "Compress the existing outputs into an export-friendly summary. "
            "Do not rewrite facts. Do not replace the detailed packets."
        )
        try:
            data = self._client.chat_json(system_prompt, payload, max_tokens=1800)
            packet = SummaryPacket.model_validate(data)
            return sanitize_summary_packet(packet, fallback_packet)
        except Exception:
            return fallback_packet


class TalentBackendWorkflow:
    def __init__(
        self,
        *,
        llm_mode: BackendLLMMode = "auto",
        psych_analyzer: RuleBasedPsychAnalyzer | None = None,
        career_planner: RuleBasedCareerPlanner | None = None,
        narrative_planner: RuleBasedNarrativePlanner | None = None,
        creator_analyzer: RuleBasedCreatorPotentialAnalyzer | None = None,
        summary_agent: RuleBasedSummaryAgent | None = None,
    ) -> None:
        load_dotenv()
        defaults = resolve_backend_components(llm_mode)
        self._psych_analyzer = psych_analyzer or defaults["psych_analyzer"]
        self._career_planner = career_planner or defaults["career_planner"]
        self._narrative_planner = narrative_planner or defaults["narrative_planner"]
        self._creator_analyzer = creator_analyzer or defaults["creator_analyzer"]
        self._summary_agent = summary_agent or defaults["summary_agent"]
        self._graph = build_backend_workflow_graph(
            psych_analyzer=self._psych_analyzer,
            career_planner=self._career_planner,
            narrative_planner=self._narrative_planner,
            creator_analyzer=self._creator_analyzer,
            summary_agent=self._summary_agent,
        ).compile()

    def run(
        self,
        *,
        profile_packet: dict[str, Any],
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
    ) -> dict[str, Any]:
        initial_state: BackendWorkflowState = {
            "profile_packet": profile_packet,
            "memory_summary": memory_summary,
            "memory_facts": memory_facts or [],
        }
        return self._graph.invoke(initial_state)


def build_backend_workflow_graph(
    *,
    psych_analyzer: RuleBasedPsychAnalyzer | None = None,
    career_planner: RuleBasedCareerPlanner | None = None,
    narrative_planner: RuleBasedNarrativePlanner | None = None,
    creator_analyzer: RuleBasedCreatorPotentialAnalyzer | None = None,
    summary_agent: RuleBasedSummaryAgent | None = None,
) -> StateGraph:
    psych_analyzer = psych_analyzer or RuleBasedPsychAnalyzer()
    career_planner = career_planner or RuleBasedCareerPlanner()
    narrative_planner = narrative_planner or RuleBasedNarrativePlanner()
    creator_analyzer = creator_analyzer or RuleBasedCreatorPotentialAnalyzer()
    summary_agent = summary_agent or RuleBasedSummaryAgent()

    graph = StateGraph(BackendWorkflowState)
    graph.add_node("backend_entry", backend_entry)
    graph.add_node(
        "psychological_analysis",
        lambda state: psychological_analysis(state, psych_analyzer),
    )
    graph.add_node(
        "career_planning",
        lambda state: career_planning(state, career_planner),
    )
    graph.add_node(
        "personal_narrative",
        lambda state: personal_narrative(state, narrative_planner),
    )
    graph.add_node(
        "creator_potential",
        lambda state: creator_potential(state, creator_analyzer),
    )
    graph.add_node("recommendation_merge", recommendation_merge)
    graph.add_node(
        "summary_agent",
        lambda state: summary_agent_node(state, summary_agent),
    )
    graph.add_edge(START, "backend_entry")
    graph.add_conditional_edges(
        "backend_entry",
        route_after_backend_entry,
        {
            "psychological_analysis": "psychological_analysis",
            "end": END,
        },
    )
    graph.add_edge("psychological_analysis", "career_planning")
    graph.add_edge("psychological_analysis", "personal_narrative")
    graph.add_edge("psychological_analysis", "creator_potential")
    graph.add_edge("career_planning", "recommendation_merge")
    graph.add_edge("personal_narrative", "recommendation_merge")
    graph.add_edge("creator_potential", "recommendation_merge")
    graph.add_edge("recommendation_merge", "summary_agent")
    graph.add_edge("summary_agent", END)
    return graph


def backend_entry(state: BackendWorkflowState) -> BackendWorkflowState:
    safe_state = ensure_backend_defaults(state)
    try:
        validated_profile = ProfilePacket.model_validate(safe_state["profile_packet"]).model_dump()
    except ValidationError as exc:
        errors = list(safe_state["errors"])
        errors.append(f"Invalid profile_packet: {exc}")
        return {
            "workflow_status": "failed",
            "errors": errors,
        }
    return {
        "profile_packet": validated_profile,
        "workflow_status": "in_progress",
    }


def route_after_backend_entry(state: BackendWorkflowState) -> str:
    if state.get("workflow_status") == "failed":
        return "end"
    return "psychological_analysis"


def psychological_analysis(
    state: BackendWorkflowState,
    analyzer: RuleBasedPsychAnalyzer,
) -> BackendWorkflowState:
    profile_packet = ProfilePacket.model_validate(state["profile_packet"])
    packet = analyzer.analyze(
        profile_packet,
        memory_summary=state.get("memory_summary", ""),
        memory_facts=state.get("memory_facts", []),
    )
    return {"psych_packet": packet.model_dump()}


def career_planning(
    state: BackendWorkflowState,
    planner: RuleBasedCareerPlanner,
) -> BackendWorkflowState:
    profile_packet = ProfilePacket.model_validate(state["profile_packet"])
    psych_packet = PsychPacket.model_validate(state["psych_packet"])
    packet = planner.plan(profile_packet, psych_packet)
    return {"career_packet": packet.model_dump()}


def personal_narrative(
    state: BackendWorkflowState,
    planner: RuleBasedNarrativePlanner,
) -> BackendWorkflowState:
    profile_packet = ProfilePacket.model_validate(state["profile_packet"])
    psych_packet = PsychPacket.model_validate(state["psych_packet"])
    packet = planner.plan(profile_packet, psych_packet)
    return {
        "narrative_packet": packet.model_dump(),
    }


def creator_potential(
    state: BackendWorkflowState,
    analyzer: RuleBasedCreatorPotentialAnalyzer,
) -> BackendWorkflowState:
    profile_packet = ProfilePacket.model_validate(state["profile_packet"])
    psych_packet = PsychPacket.model_validate(state["psych_packet"])
    packet = analyzer.assess(profile_packet, psych_packet)
    return {
        "creator_packet": packet.model_dump(),
    }


def recommendation_merge(state: BackendWorkflowState) -> BackendWorkflowState:
    return {
        "workflow_status": "in_progress",
    }


def summary_agent_node(
    state: BackendWorkflowState,
    agent: RuleBasedSummaryAgent,
) -> BackendWorkflowState:
    profile_packet = ProfilePacket.model_validate(state["profile_packet"])
    psych_packet = PsychPacket.model_validate(state["psych_packet"])
    career_packet = CareerPacket.model_validate(state["career_packet"])
    narrative_packet = NarrativePacket.model_validate(state["narrative_packet"])
    creator_packet = CreatorPacket.model_validate(state["creator_packet"])
    packet = agent.summarize(
        profile_packet,
        psych_packet,
        career_packet,
        narrative_packet,
        creator_packet,
    )
    return {
        "summary_packet": packet.model_dump(),
        "workflow_status": "complete",
    }


def ensure_backend_defaults(state: BackendWorkflowState) -> BackendWorkflowState:
    safe = dict(state)
    safe.setdefault("profile_packet", {})
    safe.setdefault("memory_summary", "")
    safe.setdefault("memory_facts", [])
    safe.setdefault("psych_packet", {})
    safe.setdefault("career_packet", {})
    safe.setdefault("narrative_packet", {})
    safe.setdefault("creator_packet", {})
    safe.setdefault("summary_packet", {})
    safe.setdefault("workflow_status", "in_progress")
    safe.setdefault("errors", [])
    return safe


def resolve_backend_components(llm_mode: BackendLLMMode) -> dict[str, Any]:
    if llm_mode == "rule":
        return {
            "psych_analyzer": RuleBasedPsychAnalyzer(),
            "career_planner": RuleBasedCareerPlanner(),
            "narrative_planner": RuleBasedNarrativePlanner(),
            "creator_analyzer": RuleBasedCreatorPotentialAnalyzer(),
            "summary_agent": RuleBasedSummaryAgent(),
        }

    if llm_mode == "deepseek":
        client = DeepSeekBackendClient.from_env()
        return build_deepseek_components(client)

    if os.getenv("DEEPSEEK_API_KEY"):
        client = DeepSeekBackendClient.from_env()
        return build_deepseek_components(client)

    return resolve_backend_components("rule")


def build_deepseek_components(client: DeepSeekBackendClient) -> dict[str, Any]:
    rule_psych = RuleBasedPsychAnalyzer()
    rule_career = RuleBasedCareerPlanner()
    rule_narrative = RuleBasedNarrativePlanner()
    rule_creator = RuleBasedCreatorPotentialAnalyzer()
    rule_summary = RuleBasedSummaryAgent()
    return {
        "psych_analyzer": DeepSeekPsychAnalyzer(client=client, fallback=rule_psych),
        "career_planner": DeepSeekCareerPlanner(client=client, fallback=rule_career),
        "narrative_planner": DeepSeekNarrativePlanner(client=client, fallback=rule_narrative),
        "creator_analyzer": DeepSeekCreatorPotentialAnalyzer(client=client, fallback=rule_creator),
        "summary_agent": DeepSeekSummaryAgent(client=client, fallback=rule_summary),
    }


def sanitize_psych_packet(packet: PsychPacket, fallback: PsychPacket) -> PsychPacket:
    allowed_labels = {item["label"] for item in TALENT_LEXICON}
    talents = [item for item in packet.payload.talents if item.label in allowed_labels][:5]
    if len(talents) < 3:
        talents = fallback.payload.talents[:5]
    hypotheses = packet.payload.psych_hypotheses[:3] or fallback.payload.psych_hypotheses[:3]
    identity_anchors = packet.payload.identity_anchors[:3] or fallback.payload.identity_anchors[:3]
    work_style_signals = packet.payload.work_style_signals[:3] or fallback.payload.work_style_signals[:3]
    risk_flags = packet.payload.risk_flags[:3] or fallback.payload.risk_flags[:3]
    return PsychPacket(
        status=packet.status,
        completeness_score=packet.completeness_score,
        confidence_score=packet.confidence_score,
        missing_fields=packet.missing_fields,
        evidence_index=packet.evidence_index or fallback.evidence_index,
        payload=PsychPayload(
            psych_hypotheses=hypotheses,
            talents=talents,
            identity_anchors=identity_anchors,
            work_style_signals=work_style_signals,
            risk_flags=risk_flags,
        ),
    )


def sanitize_career_packet(packet: CareerPacket, fallback: CareerPacket) -> CareerPacket:
    paths = packet.payload.career_paths[:3] or fallback.payload.career_paths[:3]
    recommended = packet.payload.recommended_path_ids[:2] or fallback.payload.recommended_path_ids[:2]
    next_steps = packet.payload.next_steps[:3] or fallback.payload.next_steps[:3]
    path_risks = packet.payload.path_risks[:3] or fallback.payload.path_risks[:3]
    return CareerPacket(
        status=packet.status,
        completeness_score=packet.completeness_score,
        confidence_score=packet.confidence_score,
        missing_fields=packet.missing_fields,
        payload=CareerPayload(
            career_paths=paths,
            recommended_path_ids=recommended,
            next_steps=next_steps,
            path_risks=path_risks,
        ),
    )


def sanitize_narrative_packet(packet: NarrativePacket, fallback: NarrativePacket) -> NarrativePacket:
    return NarrativePacket(
        status=packet.status,
        completeness_score=packet.completeness_score,
        confidence_score=packet.confidence_score,
        missing_fields=packet.missing_fields,
        payload=NarrativePayload(
            core_narrative=packet.payload.core_narrative or fallback.payload.core_narrative,
            narrative_summary=packet.payload.narrative_summary or fallback.payload.narrative_summary,
            narrative_themes=packet.payload.narrative_themes[:3] or fallback.payload.narrative_themes[:3],
            narrative_variants=packet.payload.narrative_variants[:3] or fallback.payload.narrative_variants[:3],
            positioning_keywords=packet.payload.positioning_keywords[:6] or fallback.payload.positioning_keywords[:6],
        ),
    )


def sanitize_creator_packet(packet: CreatorPacket, fallback: CreatorPacket) -> CreatorPacket:
    directions = packet.payload.content_directions[:3] or fallback.payload.content_directions[:3]
    audience = packet.payload.audience_hypotheses[:3] or fallback.payload.audience_hypotheses[:3]
    suggestions = packet.payload.operating_suggestions[:3] or fallback.payload.operating_suggestions[:3]
    risks = packet.payload.creator_risks[:3] or fallback.payload.creator_risks[:3]
    fit_score = packet.payload.creator_fit_score if packet.payload.creator_fit_score > 0 else fallback.payload.creator_fit_score
    fit_assessment = packet.payload.creator_fit_assessment or fallback.payload.creator_fit_assessment
    return CreatorPacket(
        status=packet.status,
        completeness_score=packet.completeness_score,
        confidence_score=packet.confidence_score,
        missing_fields=packet.missing_fields,
        payload=CreatorPayload(
            creator_fit_score=fit_score,
            creator_fit_assessment=fit_assessment,
            content_directions=directions,
            audience_hypotheses=audience,
            operating_suggestions=suggestions,
            creator_risks=risks,
        ),
    )


def sanitize_summary_packet(packet: SummaryPacket, fallback: SummaryPacket) -> SummaryPacket:
    export_sections = packet.payload.export_sections or fallback.payload.export_sections
    return SummaryPacket(
        status=packet.status,
        completeness_score=packet.completeness_score,
        confidence_score=packet.confidence_score,
        missing_fields=packet.missing_fields,
        payload=SummaryPayload(
            summary_overview=packet.payload.summary_overview or fallback.payload.summary_overview,
            top_takeaways=packet.payload.top_takeaways[:3] or fallback.payload.top_takeaways[:3],
            cross_agent_signals=packet.payload.cross_agent_signals[:3] or fallback.payload.cross_agent_signals[:3],
            export_sections=export_sections,
        ),
    )


def load_dotenv(dotenv_path: str | None = None) -> None:
    path = Path(dotenv_path) if dotenv_path else Path(__file__).resolve().parent.parent / ".env"
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def build_focus_text(profile_packet: ProfilePacket) -> str:
    parts = [
        profile_packet.current_focus.core_question,
        profile_packet.current_focus.current_stage,
        profile_packet.current_focus.near_term_goal,
        *profile_packet.basic_info.goals,
        *profile_packet.basic_info.interests,
        *profile_packet.basic_info.skills,
    ]
    return " ".join(item for item in parts if item)


def collect_evidence_lines(
    profile_packet: ProfilePacket,
    *,
    categories: set[str],
    keywords: tuple[str, ...],
) -> list[str]:
    evidence: list[str] = []
    for highlight in profile_packet.highlight_moments:
        text = f"{highlight.title} {highlight.summary}"
        if highlight.category in categories or any(token in text for token in keywords):
            evidence.append(evidence_from_highlight(highlight))
    focus_text = build_focus_text(profile_packet)
    if any(token in focus_text for token in keywords):
        evidence.append(profile_packet.current_focus.core_question or profile_packet.current_focus.near_term_goal)
    return dedupe_strings([item for item in evidence if item])[:4]


def collect_evidence_refs(
    highlights: list[HighlightMoment],
    *,
    categories: set[str],
    keywords: tuple[str, ...],
) -> list[str]:
    refs: list[str] = []
    for highlight in highlights:
        text = f"{highlight.title} {highlight.summary}"
        if highlight.category in categories or any(token in text for token in keywords):
            refs.append(f"profile.highlight_moments.{highlight.id}")
    return refs[:3]


def collect_generic_evidence(
    profile_packet: ProfilePacket,
    memory_summary: str,
    memory_facts: list[str],
) -> list[str]:
    evidence: list[str] = []
    if profile_packet.current_focus.core_question:
        evidence.append(profile_packet.current_focus.core_question)
    if profile_packet.basic_info.current_role_or_stage:
        evidence.append(profile_packet.basic_info.current_role_or_stage)
    evidence.extend(memory_facts[:2])
    if memory_summary:
        evidence.append(memory_summary[:80])
    return dedupe_strings([item for item in evidence if item])[:3]


def evidence_from_highlight(highlight: HighlightMoment) -> str:
    title = highlight.title.strip()
    summary = highlight.summary.strip()
    if title and title in summary:
        return summary
    if title:
        return f"{title}: {summary}"
    return summary


def score_from_evidence(
    evidence: list[str],
    *,
    base: float = 0.68,
) -> float:
    return round(min(base + len(evidence) * 0.05, 0.88), 2)


def dedupe_strings(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        normalized = item.strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def dedupe_anchor_records(items: list[IdentityAnchorRecord]) -> list[IdentityAnchorRecord]:
    seen: set[str] = set()
    result: list[IdentityAnchorRecord] = []
    for item in items:
        if item.anchor not in seen:
            seen.add(item.anchor)
            result.append(item)
    return result


def dedupe_signal_records(items: list[WorkStyleSignal]) -> list[WorkStyleSignal]:
    seen: set[str] = set()
    result: list[WorkStyleSignal] = []
    for item in items:
        if item.signal not in seen:
            seen.add(item.signal)
            result.append(item)
    return result


def dedupe_risk_flags(items: list[RiskFlag]) -> list[RiskFlag]:
    seen: set[str] = set()
    result: list[RiskFlag] = []
    for item in items:
        if item.risk not in seen:
            seen.add(item.risk)
            result.append(item)
    return result


def infer_talents(
    profile_packet: ProfilePacket,
    *,
    expression_evidence: list[str],
    project_evidence: list[str],
    transition_evidence: list[str],
) -> list[TalentTag]:
    all_highlight_text = " ".join(
        f"{item.title} {item.summary}" for item in profile_packet.highlight_moments
    )
    focus_text = build_focus_text(profile_packet)
    full_text = " ".join([all_highlight_text, focus_text])
    manual_boosts = {
        "高共情": expression_evidence + transition_evidence,
        "高洞察": transition_evidence + expression_evidence,
        "强叙事感": expression_evidence,
        "高审美": expression_evidence,
        "强整合力": project_evidence,
        "高敏感": transition_evidence,
        "反思力强": transition_evidence,
        "组织力强": project_evidence,
        "方法论意识强": expression_evidence + project_evidence,
        "审题能力强": expression_evidence + project_evidence,
    }

    manual_boosts = {
        "高共情": expression_evidence + transition_evidence,
        "高洞察": transition_evidence + expression_evidence,
        "高敏感": transition_evidence,
        "高感知力": transition_evidence + expression_evidence,
        "观察力强": expression_evidence,
        "强表达欲": expression_evidence,
        "强叙事感": expression_evidence,
        "共鸣力强": expression_evidence + transition_evidence,
        "连接力强": expression_evidence + project_evidence,
        "主体性强": transition_evidence,
        "反思力强": transition_evidence,
        "复盘力强": transition_evidence + project_evidence,
        "强整合力": project_evidence,
        "创造力强": expression_evidence,
        "学习力强": transition_evidence + project_evidence,
        "生命力强": transition_evidence,
        "故事感强": expression_evidence,
    }

    scored_candidates: list[tuple[float, TalentTag]] = []
    for spec in TALENT_LEXICON:
        evidence = collect_evidence_lines(
            profile_packet,
            categories=set(spec["categories"]),
            keywords=tuple(spec["keywords"]),
        )
        boosted = manual_boosts.get(spec["label"], [])
        merged_evidence = dedupe_strings(evidence + boosted)
        keyword_hits = sum(1 for token in spec["keywords"] if token in full_text)
        category_hits = sum(
            1 for item in profile_packet.highlight_moments if item.category in set(spec["categories"])
        )
        if not merged_evidence and keyword_hits == 0 and category_hits == 0:
            continue

        confidence = min(
            spec["base"]
            + min(len(merged_evidence), 3) * 0.04
            + min(keyword_hits, 3) * 0.015
            + min(category_hits, 2) * 0.015,
            0.89,
        )
        tag = TalentTag(
            label=spec["label"],
            confidence=round(confidence, 2),
            evidence=merged_evidence[:3] or collect_generic_evidence(profile_packet, "", [])[:2],
            needs_validation=confidence < 0.72,
        )
        scored_candidates.append((confidence, tag))

    ranked = sorted(
        dedupe_ranked_talent_tags(scored_candidates),
        key=lambda item: (-item[0], item[1].label),
    )
    return [item[1] for item in ranked[:5]]


def dedupe_talent_tags(items: list[TalentTag]) -> list[TalentTag]:
    seen: set[str] = set()
    result: list[TalentTag] = []
    for item in items:
        if item.label not in seen:
            seen.add(item.label)
            result.append(item)
    return result


def dedupe_ranked_talent_tags(
    items: list[tuple[float, TalentTag]],
) -> list[tuple[float, TalentTag]]:
    seen: set[str] = set()
    result: list[tuple[float, TalentTag]] = []
    for score, item in items:
        if item.label not in seen:
            seen.add(item.label)
            result.append((score, item))
    return result


def build_next_steps(top_path: CareerPath, psych_packet: PsychPacket) -> list[str]:
    if top_path.path_id == "career_03":
        return [
            "用 4 周做一轮复合路径实验，同时保留现有职业资本并测试表达型输出。",
            "整理 3 个过往案例，把产品推进经验转译成可被外界理解的方法论。",
            "记录每种工作形式带来的能量变化和外部反馈，再决定下一步是否加速转向。",
        ]
    if top_path.path_id == "career_01":
        return [
            "在接下来 4 周内完成 3 次小规模写作、咨询或教学实验。",
            "整理一版清晰的定位描述和代表性案例素材。",
            "验证哪种输出形式最能同时带来持续能量和外部需求。",
        ]
    if top_path.path_id == "career_02":
        return [
            "盘点现有产品与项目经历，提炼 2 到 3 个可复用的方法论案例。",
            "主动争取更靠近策略、沟通或顾问型的职责，而不是继续停留在纯执行位。",
            "验证自己在更高层次问题定义工作中的能量与优势是否稳定。",
        ]
    return [
        "先定义一个 4 到 8 周的低成本试探计划，而不是立刻做不可逆转向。",
        "补充更多关于动机、优势和外部反馈的证据。",
        "每周复盘一次哪类工作更能带来持续投入感。",
    ]


def build_path_risks(
    paths: list[CareerPath],
    psych_packet: PsychPacket,
) -> list[CareerPathRisk]:
    risks: list[CareerPathRisk] = []
    path_ids = [item.path_id for item in paths]
    for flag in psych_packet.payload.risk_flags:
        risks.append(
            CareerPathRisk(
                risk=flag.risk,
                severity=flag.severity,
                related_path_ids=path_ids[:2],
                rationale="该风险来自心理分析层，意味着路径选择需要兼顾长期能量与角色匹配。",
            )
        )
    if any(item.path_id == "career_03" for item in paths):
        risks.append(
            CareerPathRisk(
                risk="并行路径带来的能量分散风险",
                severity="medium",
                related_path_ids=["career_03"],
                rationale="复合型路径的优势是过渡平滑，但也更容易因为并行经营而增加认知负担。",
            )
        )
    return risks[:3]


def select_story_highlights(highlights: list[HighlightMoment]) -> list[HighlightMoment]:
    preferred_categories = ["content", "project", "transition", "leadership", "achievement"]
    selected: list[HighlightMoment] = []
    seen_ids: set[str] = set()
    for category in preferred_categories:
        for item in highlights:
            if item.category == category and item.id not in seen_ids:
                selected.append(item)
                seen_ids.add(item.id)
                break
    for item in highlights:
        if item.id not in seen_ids:
            selected.append(item)
            seen_ids.add(item.id)
        if len(selected) >= 4:
            break
    return selected[:4]


def build_narrative_summary(
    *,
    profile_packet: ProfilePacket,
    top_talent_labels: list[str],
    story_highlights: list[HighlightMoment],
) -> str:
    highlight_titles = "、".join(item.title for item in story_highlights[:3])
    talents = "、".join(top_talent_labels[:3])
    return (
        f"这条叙事主线可以概括为：用户从 {highlight_titles} 这些关键节点中，逐步确认了自己更稳定的优势并不只是执行，"
        f"而是通过 {talents} 这些特质，把复杂问题讲清楚、帮助他人理解并形成价值。"
    )


def build_core_narrative(
    *,
    profile_packet: ProfilePacket,
    top_talent_labels: list[str],
    story_highlights: list[HighlightMoment],
) -> str:
    opening = profile_packet.current_focus.core_question or "重新理解自己的职业方向"
    if len(story_highlights) >= 3:
        middle = f"从 {story_highlights[0].title} 到 {story_highlights[1].title}，再到 {story_highlights[2].title}"
    else:
        middle = "从几次关键经历的积累与转折"
    traits = "、".join(top_talent_labels[:2]) or "表达与洞察"
    return (
        f"用户当前围绕“{opening}”展开重新定位。{middle}，让他越来越确认自己适合发挥 {traits} 这样的优势，"
        "把经历沉淀成可以被他人理解、借鉴和信任的表达。"
    )


def build_narrative_themes(
    *,
    profile_packet: ProfilePacket,
    psych_packet: PsychPacket,
    story_highlights: list[HighlightMoment],
) -> list[NarrativeTheme]:
    themes: list[NarrativeTheme] = []
    if story_highlights:
        themes.append(
            NarrativeTheme(
                theme="把复杂问题讲清楚",
                confidence=0.82,
                related_highlight_ids=[item.id for item in story_highlights[:2]],
            )
        )
    if any(item.category in {"transition", "personal_growth"} for item in story_highlights):
        themes.append(
            NarrativeTheme(
                theme="在转折里重新校准方向",
                confidence=0.79,
                related_highlight_ids=[item.id for item in story_highlights if item.category in {"transition", "personal_growth"}][:2],
            )
        )
    if any(label in {"高共情", "高洞察", "共鸣力强"} for label in [item.label for item in psych_packet.payload.talents]):
        themes.append(
            NarrativeTheme(
                theme="通过理解他人建立价值感",
                confidence=0.78,
                related_highlight_ids=[item.id for item in story_highlights[:2]],
            )
        )
    return themes[:3]


def build_narrative_variants(
    *,
    profile_packet: ProfilePacket,
    psych_packet: PsychPacket,
    story_highlights: list[HighlightMoment],
) -> list[NarrativeVariant]:
    highlight_ids = [item.id for item in story_highlights[:3]]
    talent_labels = [item.label for item in psych_packet.payload.talents[:3]]
    return [
        NarrativeVariant(
            name="成长转向型",
            summary="从高投入的产品与项目推进者，逐步转向更匹配内在动机的表达与引导型角色。",
            supporting_talent_labels=talent_labels[:2],
            supporting_highlight_ids=highlight_ids,
        ),
        NarrativeVariant(
            name="复杂问题解释者",
            summary="擅长把复杂事情拆解并讲清楚，让别人更快看见重点、理解脉络并采取行动。",
            supporting_talent_labels=talent_labels[:3],
            supporting_highlight_ids=highlight_ids[:2],
        ),
        NarrativeVariant(
            name="表达型顾问原型",
            summary="把真实经历、方法感和对人的理解结合起来，形成有辨识度的职业表达与顾问雏形。",
            supporting_talent_labels=talent_labels[:2],
            supporting_highlight_ids=highlight_ids[1:],
        ),
    ]


def build_creator_fit_assessment(
    *,
    creator_fit_score: float,
    profile_packet: ProfilePacket,
    psych_packet: PsychPacket,
) -> str:
    if creator_fit_score >= 0.8:
        return "用户具备较强的内容表达潜力，尤其适合做低频但高质量、基于真实经历与方法沉淀的内容路线。"
    if creator_fit_score >= 0.68:
        return "用户有明确的创作者潜力，但更适合从案例复盘、职业表达或知识解释切入，而不是一开始追求高频输出。"
    return "用户具备一定表达基础，但当前更适合先通过小规模内容实验验证持续输出意愿和反馈闭环。"


def build_creator_directions(
    profile_packet: ProfilePacket,
    psych_packet: PsychPacket,
) -> list[CreatorDirection]:
    directions = [
        CreatorDirection(
            direction="职业转型与自我定位内容",
            rationale=[
                "当前核心问题本身就围绕职业方向重估展开。",
                "高光时刻里存在明显的转折、burnout 和重新校准素材。",
            ],
            sample_topics=[
                "从 burnout 到重新理解职业方向",
                "产品人如何判断自己是否该转向表达型工作",
            ],
        ),
        CreatorDirection(
            direction="复杂问题解释型内容",
            rationale=[
                "心理画像里反复出现表达、洞察和整合能力。",
                "多个高光节点都指向把复杂事讲清楚这件事。",
            ],
            sample_topics=[
                "把复杂 AI/产品问题讲给非专业人听",
                "如何把做项目的经验翻译成别人能直接拿走的方法",
            ],
        ),
        CreatorDirection(
            direction="真实经历驱动的成长复盘内容",
            rationale=[
                "转折和低谷经历具备内容张力。",
                "用户的天赋标签和故事线适合做高可信度的经验型表达。",
            ],
            sample_topics=[
                "为什么高投入的人也会突然对工作失去感觉",
                "如何从一次职业低谷里重建判断力",
            ],
        ),
    ]
    return directions


def build_audience_hypotheses(
    profile_packet: ProfilePacket,
    psych_packet: PsychPacket,
) -> list[str]:
    return [
        "正在经历职业转型、想重新判断方向的知识工作者",
        "想把复杂问题讲清楚、但还没形成稳定表达框架的产品或项目从业者",
        "对个人定位、表达能力和职业路径同时感到卡住的人",
    ]


def build_operating_suggestions(
    profile_packet: ProfilePacket,
    psych_packet: PsychPacket,
) -> list[str]:
    return [
        "优先做低频深度内容，而不是一开始追求日更或高密度运营。",
        "先从真实案例、亲历节点和方法复盘切入，减少空泛观点表达。",
        "把内容和咨询/顾问型验证动作联动起来，观察哪类主题最能同时带来能量和反馈。",
    ]


def build_creator_risks(
    psych_packet: PsychPacket,
    creator_fit_score: float,
) -> list[CreatorRisk]:
    risks: list[CreatorRisk] = [
        CreatorRisk(
            risk="过早把内容当成唯一职业出口",
            severity="medium",
            rationale="创作者潜力不等于立刻适合全职转型，更稳的方式是先做低成本验证。",
        )
    ]
    for flag in psych_packet.payload.risk_flags[:2]:
        risks.append(
            CreatorRisk(
                risk=flag.risk,
                severity=flag.severity,
                rationale="这个风险会直接影响内容路线的持续性和输出节奏。",
            )
        )
    if creator_fit_score >= 0.78:
        risks.append(
            CreatorRisk(
                risk="因为早期正反馈而过度扩张选题",
                severity="medium",
                rationale="当表达获得反馈后，容易同时铺开太多方向，反而削弱定位清晰度。",
            )
        )
    return risks[:3]
