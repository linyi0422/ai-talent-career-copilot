from __future__ import annotations

from typing import Any

from ..schemas.report import AITalentReport, TalentTag
from ..services import infer_signal_talents, load_talent_library, rank_user_talents
from ..schemas.workflow import (
    CreatorStrengthPacketV2,
    IntakePacket,
    MentorMatchingPacket,
    NarrativePacketV2,
    WorkplaceStrengthPacket,
)

LOCALIZED_SIGNALS = {
    "brand launch orchestration": "品牌发布统筹",
    "cross-functional launch leadership": "跨团队发布领导力",
    "customer feedback synthesis": "用户反馈整合",
    "customer-informed product improvement": "用户反馈驱动的产品迭代",
    "operating cadence design": "运营节奏设计",
    "scalable people systems": "可扩展的人才系统",
    "calm execution under pressure": "压力下的稳定执行",
    "translating complexity into clear writing": "把复杂问题翻译成清晰表达",
    "narrative clarity under ambiguity": "模糊中的叙事清晰度",
    "coaching through ambiguity": "在模糊中带人前进",
    "aesthetic intuition translated into strategy": "审美直觉的战略转译",
    "brand world building": "品牌世界观构建",
    "systems-minded coaching": "系统型教练能力",
    "systems-led operational judgment": "系统驱动的运营判断",
    "clear point of view with operational backing": "有运营支撑的清晰观点",
}

LOCALIZED_DIRECTIONS = {
    "a long-horizon brand-building path in beauty and fashion": "美妆与时尚领域的长期品牌构建路径",
    "a path that combines product leadership with visible writing": "兼具产品领导力与公开表达的路径",
    "a sharper operator leadership path": "更鲜明的运营型领导路径",
    "a creator path with real operating credibility": "兼具经营能力的创作者路径",
}

LOCALIZED_ACTIONS = {
    "Draft a one-page brand world brief that defines the audience, taste, and promise you want to own.": "写一页品牌世界观 brief，明确你要服务的人群、审美和承诺。",
    "Write down the category you want people to place you in before you design the tactics.": "在设计策略前，先写清楚你希望别人如何定义你的品牌类别。",
    "Turn one aesthetic instinct into a creative direction memo the whole team could actually build from.": "把一个审美直觉写成创意方向 memo，让团队可以据此落地。",
    "Name the signature taste choices you would repeat until they become recognizable.": "写下那些值得反复坚持、直到被识别出来的标志性审美选择。",
    "List the values your brand should refuse to compromise, then turn them into one operating rule.": "列出品牌绝不妥协的价值观，再把它们收成一条执行原则。",
    "Audit one existing project and remove anything that weakens the long-term brand world.": "复盘一个现有项目，删掉任何会削弱长期品牌世界观的部分。",
    "Publish one short note that explains the product pattern you see better than your peers.": "写一篇短文，把你比同侪看得更清楚的产品模式讲明白。",
    "Turn your point of view into a weekly format you can keep shipping without friction.": "把你的观点收成一个可以每周稳定输出的固定栏目。",
    "Write one piece that proves your voice can build community, not just broadcast ideas.": "写一篇内容，证明你的表达不只是输出观点，也能聚拢社区。",
    "Test a small loop where audience feedback sharpens your next piece of writing.": "试一个小闭环，让读者反馈直接打磨你的下一篇内容。",
    "Design one repeatable content ritual that makes your operating taste visible every week.": "设计一个可重复的内容 ritual，让你的运营审美每周都能被看见。",
    "Turn one work lesson into a teachable artifact someone else could use immediately.": "把一条工作经验做成可教学的内容，让别人可以立刻拿去用。",
    "Write the operating memo that defines your next 90 days in one clear page.": "写一页运营 memo，把未来 90 天要怎么打讲清楚。",
    "Use one live product decision this week to test your judgment in public.": "这周挑一个真实产品决策，把你的判断公开放到场上验证。",
    "Write down the product principle you want people to associate with your name.": "写下你希望别人一提到你就会想到的产品原则。",
    "Pressure-test one roadmap choice against that principle before the week ends.": "在本周结束前，用这条原则去反压一次 roadmap 选择。",
    "Name the asymmetric advantage you want to compound over the next year, then design around it.": "写清楚未来一年你想持续复利的非对称优势，再围绕它设计打法。",
    "Choose one live decision where you deliberately trade speed for higher-leverage learning.": "挑一个真实决策，刻意用速度换更高杠杆的学习。",
    "Use one live decision this week to test your point of view in public, not just in planning.": "这周用一个真实决策公开测试你的观点，而不只是停留在规划里。",
}

LOCALIZED_MENTOR_LENSES = {
    "m_001": "定义品类的品牌领导力",
    "m_025": "兼具商业重量的创意权威",
    "m_030": "以价值观驱动、可长期成立的品牌系统",
    "m_010": "带有创始人气质的产品与内容表达",
    "m_008": "由社区牵引、带有文化审美的放大路径",
    "m_029": "以体验为中心的观点建立方式",
    "m_007": "果断的产品判断力",
    "m_026": "让人愿意跟随的产品方法论",
    "m_003": "可长期复利的运营杠杆",
}

TALENT_LIBRARY_BY_NAME = {str(item["name"]): item for item in load_talent_library()}


def assemble_talent_report(workflow_result: dict[str, Any]) -> AITalentReport:
    intake = IntakePacket.model_validate(workflow_result.get("intake_packet", {}))
    narrative = NarrativePacketV2.model_validate(workflow_result.get("narrative_packet_v2", {}))
    workplace = WorkplaceStrengthPacket.model_validate(workflow_result.get("workplace_strength_packet", {}))
    creator = CreatorStrengthPacketV2.model_validate(workflow_result.get("creator_strength_packet_v2", {}))
    mentor_packet = MentorMatchingPacket.model_validate(workflow_result.get("mentor_matching_packet", {}))

    direction_signals = _build_direction_signals(intake, creator)
    talent_tags = _build_talent_tags(intake, narrative, workplace, creator)
    workplace_strengths = [_localize_signal_text(strength.strength) for strength in workplace.core_strengths[:3]]
    creator_strengths = [_localize_signal_text(strength.strength) for strength in creator.creator_strengths[:3]]
    mentor_roster = _build_localized_mentor_roster(mentor_packet, direction_signals)
    executive_summary = _build_executive_summary(talent_tags, direction_signals, workplace_strengths, creator_strengths, narrative)
    personal_narrative = _build_personal_narrative(talent_tags, direction_signals, workplace_strengths, creator_strengths, narrative)

    return AITalentReport(
        title="AI Talent 职业信号报告",
        executive_summary=executive_summary,
        personal_narrative=personal_narrative,
        talent_dimension_tags=talent_tags,
        mentor_roster=mentor_roster,
        workplace_strengths=workplace_strengths,
        creator_strengths=creator_strengths,
        direction_signals=direction_signals,
        shareable_summary=_build_shareable_summary(direction_signals, talent_tags, mentor_roster),
        source_packets=["intake", "narrative_v2", "workplace_strength", "creator_strength_v2", "mentor_matching"],
    )


def _build_talent_tags(
    intake: IntakePacket,
    narrative: NarrativePacketV2,
    workplace: WorkplaceStrengthPacket,
    creator: CreatorStrengthPacketV2,
) -> list[TalentTag]:
    tags: list[TalentTag] = []
    seen: set[str] = set()
    candidate_texts = _build_talent_texts(intake, narrative, workplace, creator)
    ranked_talents = rank_user_talents(
        intake.strength_signals,
        candidate_texts,
        limit=5,
    )

    for index, talent_name in enumerate(ranked_talents):
        definition = TALENT_LIBRARY_BY_NAME.get(talent_name, {})
        _append_tag(
            tags,
            seen,
            TalentTag(
                name=talent_name,
                score=max(76.0, 92.0 - (index * 4.0)),
                description=str(definition.get("description") or "这条天赋会在关键场景里反复出现，并且值得继续放大。"),
            ),
        )

    for signal in [
        *intake.strength_signals,
        *(strength.strength for strength in workplace.core_strengths + workplace.secondary_strengths),
        *(strength.strength for strength in creator.creator_strengths),
    ]:
        if len(tags) >= 5:
            break
        for talent_name in infer_signal_talents(signal, limit=2):
            if len(tags) >= 5:
                break
            definition = TALENT_LIBRARY_BY_NAME.get(talent_name, {})
            _append_tag(
                tags,
                seen,
                TalentTag(
                    name=talent_name,
                    score=76.0,
                    description=str(definition.get("description") or "这条天赋会在关键场景里反复出现，并且值得继续放大。"),
                ),
            )
    return tags[:5]


def _build_direction_signals(intake: IntakePacket, creator: CreatorStrengthPacketV2) -> list[str]:
    goal = creator.content_direction_hypotheses[0].direction if creator.content_direction_hypotheses else ""
    if not goal:
        goal = intake.career_goal[0] if intake.career_goal else ""
    creator_directions = [item.direction for item in creator.content_direction_hypotheses[:2]]
    signals = [goal, *creator_directions]
    return [
        localized
        for localized in dict.fromkeys(_localize_direction_signal(_polish_direction_signal(signal)) for signal in signals if signal)
        if localized
    ]


def _build_localized_mentor_roster(
    mentor_packet: MentorMatchingPacket,
    direction_signals: list[str],
) -> list[dict[str, Any]]:
    roster: list[dict[str, Any]] = []
    for mentor in mentor_packet.mentors[:3]:
        grounding_signals = [_localize_signal_text(signal) for signal in mentor.grounding_signals]
        roster.append(
            {
                "mentor_id": mentor.mentor_id,
                "name": mentor.mentor_name,
                "rationale": _build_mentor_rationale(mentor.mentor_id, grounding_signals, direction_signals),
                "grounding_signals": grounding_signals,
                "resonance_score": mentor.energy_resonance_score,
                "atomic_actions": [_localize_action_text(action) for action in mentor.atomic_actions],
            }
        )
    return roster


def _build_executive_summary(
    talent_tags: list[TalentTag],
    direction_signals: list[str],
    workplace_strengths: list[str],
    creator_strengths: list[str],
    narrative: NarrativePacketV2,
) -> str:
    primary = talent_tags[0].name if talent_tags else "核心优势"
    secondary = talent_tags[1].name if len(talent_tags) > 1 else ""
    direction = direction_signals[0] if direction_signals else _localize_direction_signal(narrative.narrative_summary)
    work_anchor = workplace_strengths[0] if workplace_strengths else (creator_strengths[0] if creator_strengths else primary)
    if secondary:
        return f"你身上最稳定的底层组合是{primary}和{secondary}。在工作里，它常常表现为{work_anchor}，并持续指向{direction}。"
    return f"你最稳定的底层优势是{primary}。在工作里，它常常表现为{work_anchor}，并持续指向{direction}。"


def _build_personal_narrative(
    talent_tags: list[TalentTag],
    direction_signals: list[str],
    workplace_strengths: list[str],
    creator_strengths: list[str],
    narrative: NarrativePacketV2,
) -> str:
    primary = talent_tags[0].name if talent_tags else "核心优势"
    secondary = talent_tags[1].name if len(talent_tags) > 1 else "稳定判断"
    tertiary = talent_tags[2].name if len(talent_tags) > 2 else "执行推进"
    direction = direction_signals[0] if direction_signals else _localize_direction_signal(narrative.core_narrative)
    work_anchor = workplace_strengths[0] if workplace_strengths else "稳定工作判断"
    creator_anchor = creator_strengths[0] if creator_strengths else "对外表达"
    return (
        f"反复出现的不是某一次做成事，而是{primary}、{secondary}和{tertiary}这组底层能力。"
        f"你会把{work_anchor}和{creator_anchor}收成同一条线，所以优势不会只停留在局部场景。"
        f"这也是为什么这份报告认为你适合继续走向{direction}，并把这组天赋放大成更稳定、更有辨识度的长期路径。"
    )


def _append_tag(tags: list[TalentTag], seen: set[str], tag: TalentTag) -> None:
    key = tag.name.strip().casefold()
    if not key or key in seen:
        return
    seen.add(key)
    tags.append(tag)


def _build_talent_texts(
    intake: IntakePacket,
    narrative: NarrativePacketV2,
    workplace: WorkplaceStrengthPacket,
    creator: CreatorStrengthPacketV2,
) -> list[str]:
    texts: list[str] = [
        *intake.career_goal,
        *intake.current_background,
        *intake.strength_signals,
        narrative.core_narrative,
        narrative.narrative_summary,
        *narrative.narrative_themes,
        *narrative.supporting_evidence,
    ]
    for strength in workplace.core_strengths + workplace.secondary_strengths + creator.creator_strengths:
        texts.append(strength.strength)
        texts.append(strength.rationale)
        texts.extend(strength.supporting_evidence)
    for hypothesis in creator.content_direction_hypotheses:
        texts.append(hypothesis.direction)
        texts.extend(hypothesis.why_fit)
        texts.extend(hypothesis.first_formats)
    texts.extend(_flatten_evidence(workplace.evidence_index))
    texts.extend(_flatten_evidence(creator.evidence_index))
    texts.extend(_flatten_evidence(intake.evidence_index))
    return [text for text in texts if text and text.strip()]


def _flatten_evidence(evidence_index: dict[str, list[str]]) -> list[str]:
    flattened: list[str] = []
    for key, values in evidence_index.items():
        if key:
            flattened.append(key)
        flattened.extend(value for value in values if value)
    return flattened


def _build_shareable_summary(
    direction_signals: list[str],
    talent_tags: list[TalentTag],
    mentor_roster: list[dict[str, Any]],
) -> str:
    if not mentor_roster:
        return "你的下一步已经更清楚了。"

    anchor_source = direction_signals[0] if direction_signals else (talent_tags[0].name if talent_tags else "你的方向")
    anchor = _short_phrase(anchor_source, 24)
    mentor_name = _display_mentor_name(mentor_roster[0]["name"])
    summary = f"你正在走向{anchor}，{mentor_name}让这条路的放大方式更清晰。"
    if len(summary) <= 100:
        return summary
    trimmed = summary[:99].rstrip("，。；： ")
    return trimmed + "。"


def _polish_direction_signal(text: str) -> str:
    clean = text.strip().strip(".")
    lowered = clean.casefold()
    prefixes = (
        "i want to move toward ",
        "i want to grow into ",
        "i want to grow from ",
        "i want to ",
        "i want ",
        "i need ",
        "how do i ",
    )
    for prefix in prefixes:
        if lowered.startswith(prefix):
            clean = clean[len(prefix) :]
            break
    clean = clean.strip().strip(".")
    if not clean:
        return ""
    return clean[0].upper() + clean[1:]


def _localize_direction_signal(text: str) -> str:
    clean = text.strip().strip(".")
    lowered = clean.casefold()
    if lowered in LOCALIZED_DIRECTIONS:
        return LOCALIZED_DIRECTIONS[lowered]
    if lowered.startswith("a clearer path around "):
        remainder = clean[len("a clearer path around ") :].strip()
        return f"围绕{_localize_signal_text(remainder)}逐渐清晰的职业路径"
    return _localize_signal_text(clean)


def _polish_tag_description(name: str) -> str:
    lowered = name.casefold()
    if "orchestration" in lowered or "sequencing" in lowered or "launch" in lowered:
        return "你能同时抓住策略、节奏和执行，不会在推进中丢掉事情真正的主线。"
    if "feedback" in lowered or "synthesis" in lowered:
        return "你会把用户信号收成判断，而不是把研究当成独立于业务之外的任务。"
    if "intuition" in lowered or "taste" in lowered or "aesthetic" in lowered:
        return "审美不是你的附加项，而是你能稳定转译成方向判断的一部分能力。"
    if "brand world" in lowered or "world building" in lowered or "brand" in lowered:
        return "你想的不是一次 campaign，而是别人能持续识别、信任并回到其中的品牌世界。"
    if "clarity" in lowered or "writing" in lowered:
        return "你能把复杂问题压缩成清楚语言，让别人更容易判断、对齐并行动。"
    if "coach" in lowered or "ambiguity" in lowered:
        return "即使路径还不清楚，你也能给别人提供节奏感、稳定性和前进的方向。"
    if "systems" in lowered or "operational" in lowered or "cadence" in lowered:
        return "你会把混乱收成可重复的节奏与系统，让执行质量稳定下来。"
    return "这条能力不只是一次性的亮点，而是已经反复出现、值得继续放大的稳定模式。"


def _build_mentor_rationale(
    mentor_id: str,
    grounding_signals: list[str],
    direction_signals: list[str],
) -> str:
    direction = direction_signals[0] if direction_signals else "下一阶段方向"
    lens = LOCALIZED_MENTOR_LENSES.get(mentor_id, "你当前方向的更高杠杆版本")
    if grounding_signals:
        signal_text = grounding_signals[0] if len(grounding_signals) == 1 else f"{grounding_signals[0]}与{grounding_signals[1]}"
        return f"你的{signal_text}已经不只是局部优势，它正在指向{direction}。这位导师适合现在出现，因为她能把这条模式放大成{lens}。"
    return f"这位导师适合现在出现，因为她能帮你用更高杠杆的标准重新校准{direction}。"


def _localize_action_text(text: str) -> str:
    localized = LOCALIZED_ACTIONS.get(text)
    if localized:
        return localized
    clean = text.strip()
    return clean if any("\u4e00" <= char <= "\u9fff" for char in clean) else f"把这件事具体化：{clean}"


def _localize_signal_text(text: str) -> str:
    clean = text.strip().strip(".")
    lowered = clean.casefold()
    return LOCALIZED_SIGNALS.get(lowered, clean)


def _short_phrase(text: str, limit: int) -> str:
    clean = text.strip().strip(".")
    prefixes = (
        "I want ",
        "I want to ",
        "I want a ",
        "I need ",
        "How do I ",
        "I led ",
        "I built ",
        "I wrote ",
        "I am ",
        "I enjoy ",
        "People trust me when ",
        "The work gives me energy when ",
    )
    lowered = clean.lower()
    for prefix in prefixes:
        if lowered.startswith(prefix.lower()):
            clean = clean[len(prefix):]
            break
    clean = clean.strip().strip(".")
    return clean[:limit].rstrip(" ,;:-") if len(clean) > limit else clean


def _display_mentor_name(name: str) -> str:
    if "(" in name and ")" in name:
        inner = name.split("(", 1)[1].split(")", 1)[0].strip()
        if inner:
            return inner
    return name.strip()
