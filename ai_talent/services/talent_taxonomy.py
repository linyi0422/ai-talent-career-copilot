from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class TalentDefinition:
    talent_id: str
    name: str
    category: str
    track_affinities: tuple[str, ...]
    aliases: tuple[str, ...]
    related_signals: tuple[str, ...] = ()
    description: str = ""


DOMAIN_TRACKS: dict[str, tuple[str, ...]] = {
    "executing": ("product", "brand"),
    "influencing": ("content", "brand"),
    "relationship_building": ("content", "brand"),
    "strategic_thinking": ("product", "brand"),
}

CLIFTON_RULES: dict[str, dict[str, object]] = {
    "成就": {
        "aliases": ("achiever", "ship", "deliver", "hands-on", "execution", "落地", "实战", "提效"),
        "description": "会天然追着进展跑，越把事情做成越有能量。",
    },
    "统筹": {
        "aliases": ("arranger", "orchestration", "cross-functional", "coordination", "operator", "统筹", "推进", "协同"),
        "related_signals": ("brand launch orchestration", "cross-functional launch leadership"),
        "description": "擅长把复杂资源和多人协作收成一个能往前走的盘子。",
    },
    "信仰": {
        "aliases": ("belief", "value", "mission", "原则", "价值观"),
        "description": "做判断时很依赖内在原则，不容易被短期噪音带偏。",
    },
    "公平": {
        "aliases": ("consistency", "fairness", "rule", "规则", "公平"),
        "description": "会主动追求一致标准，讨厌明显失衡和随意性。",
    },
    "审慎": {
        "aliases": ("deliberative", "risk", "calm", "steady", "judgment", "审慎", "稳", "风险"),
        "related_signals": ("calm execution under pressure",),
        "description": "在压力下也会先看风险和边界，再决定怎么往前走。",
    },
    "纪律": {
        "aliases": ("discipline", "cadence", "system", "rhythm", "discipline", "纪律", "节奏", "流程"),
        "related_signals": ("operating cadence design", "scalable people systems"),
        "description": "喜欢把混乱收成节奏和机制，让事情能稳定复用。",
    },
    "专注": {
        "aliases": ("focus", "priority", "deep work", "专注", "优先级"),
        "description": "擅长锁住最重要的目标，不容易被旁支干扰。",
    },
    "责任": {
        "aliases": ("responsibility", "ownership", "commitment", "责任", "承诺", "owner"),
        "description": "一旦接住事情，就会默认自己要把它带到可交付状态。",
    },
    "排难": {
        "aliases": ("restorative", "fix", "repair", "debug", "solve", "排难", "修复", "拆问题"),
        "description": "会自然被问题吸过去，擅长把卡点拆开并处理掉。",
    },
    "活泼": {
        "aliases": ("activator", "momentum", "start", "launch", "move", "活泼", "启动", "破局"),
        "description": "不喜欢一直停在讨论里，更擅长把事情点火启动。",
    },
    "沟通": {
        "aliases": ("communication", "writing", "explain", "story", "voice", "写作", "表达", "讲明白"),
        "related_signals": ("translating complexity into clear writing",),
        "track_affinities": ("content", "product"),
        "description": "能把复杂感觉和复杂问题说到别人一下就懂。",
    },
    "竞争": {
        "aliases": ("competition", "win", "growth", "revenue", "monetize", "竞争", "赢", "商业"),
        "description": "对结果、排名和赢面敏感，天然会盯着结果盘。",
    },
    "完美": {
        "aliases": ("maximizer", "taste", "aesthetic", "craft", "style", "美学", "审美", "风格"),
        "related_signals": ("aesthetic intuition translated into strategy",),
        "track_affinities": ("brand", "content"),
        "description": "对质感和完成度要求高，会把普通做成更值得被记住的版本。",
    },
    "自信": {
        "aliases": ("self-assurance", "confidence", "presence", "self-trust", "自信", "气场"),
        "description": "更敢相信自己的判断，也更能扛住外界噪音。",
    },
    "统率": {
        "aliases": ("command", "lead", "decide", "influence", "统率", "主导", "拿捏"),
        "description": "在关键时刻敢于接管局面，让方向快速清晰下来。",
    },
    "取悦": {
        "aliases": ("woo", "audience", "network", "presence", "取悦", "破冰", "链接"),
        "track_affinities": ("content", "brand"),
        "description": "擅长打开社交场和陌生关系，让人愿意靠近和回应。",
    },
    "适应": {
        "aliases": ("adaptability", "flexible", "change", "适应", "灵活"),
        "description": "面对变化时反应快，不会死守原计划。",
    },
    "关联": {
        "aliases": ("connectedness", "connection", "meaning", "pattern", "关联", "连接"),
        "description": "容易看到人、事、背景之间更深的联系和意义。",
    },
    "伯乐": {
        "aliases": ("developer", "coach", "teaching", "mentor", "伯乐", "带人", "教练"),
        "related_signals": ("coaching through ambiguity", "systems-minded coaching"),
        "track_affinities": ("content", "product"),
        "description": "会本能地看到一个人还可以长出来的部分，并愿意扶她一把。",
    },
    "共情": {
        "aliases": ("empathy", "feeling", "care", "support", "共情", "情绪", "陪伴"),
        "track_affinities": ("content",),
        "description": "对别人的情绪和张力感知很快，知道人到底卡在哪。",
    },
    "和谐": {
        "aliases": ("harmony", "calm", "reduce friction", "和谐", "稳住"),
        "description": "倾向于降低摩擦，让协作关系回到可持续状态。",
    },
    "包容": {
        "aliases": ("includer", "community", "belonging", "包容", "拉人进来"),
        "track_affinities": ("content", "brand"),
        "description": "会主动把边缘人群和被忽略的人拉进同一个场域。",
    },
    "个别": {
        "aliases": ("individualization", "user insight", "individual", "个别", "洞察人"),
        "related_signals": ("customer-informed product improvement",),
        "track_affinities": ("product", "content"),
        "description": "不爱把人看成平均值，更擅长抓住不同人之间的细微差异。",
    },
    "积极": {
        "aliases": ("positivity", "energy", "optimism", "积极", "高能量"),
        "track_affinities": ("content", "brand"),
        "description": "会把场子点亮，也会把低能量状态往上提。",
    },
    "交往": {
        "aliases": ("relator", "community", "relationship", "trust", "交往", "社群", "熟人关系"),
        "track_affinities": ("content", "brand"),
        "description": "擅长把浅连接发展成更深的信任关系。",
    },
    "分析": {
        "aliases": ("analytical", "analysis", "logic", "evidence", "分析", "逻辑", "结构"),
        "related_signals": ("customer feedback synthesis", "customer-informed product improvement", "systems-led operational judgment"),
        "description": "会习惯性地抓证据、拆因果、压缩复杂度。",
    },
    "背景": {
        "aliases": ("context", "history", "origin", "背景", "来路"),
        "description": "做判断时会先回头看来龙去脉，不轻易脱离上下文。",
    },
    "远见": {
        "aliases": ("futuristic", "future", "vision", "long-term", "远见", "未来", "长期"),
        "related_signals": ("brand world building",),
        "description": "更容易看到前方几年后会长成什么样，而不只盯眼前一步。",
    },
    "搜集": {
        "aliases": ("input", "research", "collect", "curation", "搜集", "研究", "资料"),
        "track_affinities": ("product", "content"),
        "description": "会不断吸收样本、信息和素材，靠积累建立判断。",
    },
    "理念": {
        "aliases": ("ideation", "idea", "concept", "worldview", "理念", "概念", "世界观"),
        "related_signals": ("narrative clarity under ambiguity", "aesthetic intuition translated into strategy"),
        "track_affinities": ("brand", "product"),
        "description": "擅长从杂乱材料里长出新概念、新视角和新框架。",
    },
    "学习": {
        "aliases": ("learner", "learning", "curious", "学习", "好学"),
        "track_affinities": ("product", "content"),
        "description": "会被学习和升级本身驱动，而不只是被结果驱动。",
    },
    "战略": {
        "aliases": ("strategic", "wedge", "path", "option", "战略", "切口", "路径"),
        "related_signals": ("brand world building",),
        "track_affinities": ("product", "brand"),
        "description": "会很快看到几条可能路径，并知道哪一条更值得走。",
    },
    "思维": {
        "aliases": ("intellection", "thinking", "reflection", "deep thinking", "思维", "思考"),
        "description": "喜欢反复推演和思考，先把问题在脑子里走深一层。",
    },
}

LEGACY_TO_CLIFTON: dict[str, str] = {
    "审美溢出": "完美",
    "审美力在线": "完美",
    "职业操盘手": "统筹",
    "流量操盘手": "活泼",
    "个人品牌主理人": "沟通",
    "逻辑怪": "分析",
    "认知觉醒": "理念",
    "人间清醒": "审慎",
    "成长教练": "伯乐",
    "精神避难所": "共情",
    "不被定义的自己": "个别",
    "搞钱脑": "竞争",
    "实战派": "成就",
    "共情力满格": "共情",
    "战略远见": "远见",
    "自由职业者": "专注",
    "破局者": "活泼",
    "拿捏者": "统率",
    "内耗终结者": "和谐",
    "效率狂魔": "成就",
    "互联网嘴替": "沟通",
    "内容敏感度": "搜集",
    "高能量女性": "积极",
    "叙事组织者": "沟通",
    "品牌世界观搭建者": "远见",
    "研究型判断者": "分析",
    "系统搭建者": "纪律",
    "协同推进者": "统筹",
    "用户洞察者": "个别",
    "决策加速器": "活泼",
    "复杂问题翻译官": "沟通",
    "风格放大器": "完美",
    "长期主义者": "远见",
    "社群牵引者": "交往",
    "节奏搭建者": "纪律",
    "机会捕手": "战略",
}


def load_talent_library() -> list[dict[str, object]]:
    return [asdict(talent) for talent in _talent_library()]


def infer_talent_scores(strength_signals: Iterable[str], texts: Iterable[str]) -> dict[str, int]:
    normalized_texts = [_normalize(text) for text in texts if _normalize(text)]
    normalized_signals = [_normalize(signal) for signal in strength_signals if _normalize(signal)]
    scores: Counter[str] = Counter()

    for talent in _talent_library():
        signal_score = 0
        related_signals = {_normalize(item) for item in talent.related_signals}
        for signal in normalized_signals:
            if signal in related_signals:
                signal_score += 8
            elif any(alias in signal for alias in talent.aliases):
                signal_score += 4
        text_score = sum(1 for text in normalized_texts if any(alias in text for alias in talent.aliases))
        total = signal_score + text_score
        if total > 0:
            scores[talent.name] = total

    return dict(sorted(scores.items(), key=lambda item: (-item[1], _talent_order(item[0]))))


def rank_user_talents(strength_signals: Iterable[str], texts: Iterable[str], limit: int = 6) -> list[str]:
    return list(infer_talent_scores(strength_signals, texts).keys())[:limit]


def infer_signal_talents(signal: str, limit: int = 5) -> list[str]:
    normalized_signal = _normalize(signal)
    if not normalized_signal:
        return []
    scores: Counter[str] = Counter()
    for talent in _talent_library():
        related_signals = {_normalize(item) for item in talent.related_signals}
        if normalized_signal in related_signals:
            scores[talent.name] += 8
        elif any(alias in normalized_signal for alias in talent.aliases):
            scores[talent.name] += 4
    ranked = sorted(scores.items(), key=lambda item: (-item[1], _talent_order(item[0])))
    return [name for name, _ in ranked[:limit]]


def infer_track_scores(talent_scores: dict[str, int]) -> dict[str, int]:
    track_scores: Counter[str] = Counter()
    by_name = _talent_by_name()
    for talent_name, score in talent_scores.items():
        talent = by_name.get(canonicalize_talent_name(talent_name))
        if not talent:
            continue
        for track in talent.track_affinities:
            track_scores[track] += score
    return dict(track_scores)


def canonicalize_talent_name(name: str) -> str:
    clean = _normalize(name)
    if not clean:
        return ""
    by_name = _talent_by_name()
    for talent_name in by_name:
        if _normalize(talent_name) == clean:
            return talent_name
    for legacy_name, canonical in LEGACY_TO_CLIFTON.items():
        if _normalize(legacy_name) == clean:
            return canonical
    return name.strip()


def canonicalize_talent_list(names: Iterable[str], limit: int | None = None) -> list[str]:
    canonical_names: list[str] = []
    seen: set[str] = set()
    for name in names:
        canonical = canonicalize_talent_name(name)
        normalized = _normalize(canonical)
        if not normalized or normalized in seen or canonical not in _talent_by_name():
            continue
        seen.add(normalized)
        canonical_names.append(canonical)
        if limit is not None and len(canonical_names) >= limit:
            break
    return canonical_names


@lru_cache(maxsize=1)
def _talent_library() -> tuple[TalentDefinition, ...]:
    data = json.loads(_reference_path().read_text(encoding="utf-8"))
    framework = data["frameworks"]["clifton_strengths"]
    definitions: list[TalentDefinition] = []
    counter = 1
    for domain_id, domain in framework["domains"].items():
        for name in domain["talents"]:
            rule = CLIFTON_RULES.get(name, {})
            aliases = tuple(_normalize_aliases((name, *tuple(rule.get("aliases", ())))))
            definitions.append(
                TalentDefinition(
                    talent_id=f"clifton_{counter:03d}",
                    name=name,
                    category=domain_id,
                    track_affinities=tuple(rule.get("track_affinities", DOMAIN_TRACKS.get(domain_id, ("product", "brand")))),
                    aliases=aliases,
                    related_signals=tuple(rule.get("related_signals", ())),
                    description=str(rule.get("description", f"属于{domain['label']}维度的稳定天赋。")),
                )
            )
            counter += 1
    return tuple(definitions)


@lru_cache(maxsize=1)
def _talent_by_name() -> dict[str, TalentDefinition]:
    return {talent.name: talent for talent in _talent_library()}


def _reference_path() -> Path:
    return Path(__file__).resolve().parent.parent / "references" / "talent_ontology.json"


def _talent_order(name: str) -> int:
    canonical = canonicalize_talent_name(name)
    for index, talent in enumerate(_talent_library()):
        if talent.name == canonical:
            return index
    return len(_talent_library())


def _normalize_aliases(values: Iterable[str]) -> list[str]:
    aliases: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = _normalize(value)
        if normalized and normalized not in seen:
            aliases.append(normalized)
            seen.add(normalized)
    return aliases


def _normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())
