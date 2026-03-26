from __future__ import annotations

import json
import os
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from openai import OpenAI
from pydantic import BaseModel, Field


CollectionStatus = Literal["in_progress", "complete", "partial", "stopped_by_user"]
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
    "confirm_highlights",
]

HIGHLIGHT_FAMILY_MAP: dict[str, str] = {
    "achievement": "achievement",
    "project": "achievement",
    "career": "achievement",
    "education": "achievement",
    "transition": "transition",
    "personal_growth": "setback_rebound",
    "leadership": "leadership_expression",
    "content": "leadership_expression",
}

HEURISTIC_QUESTION_TYPES: set[str] = {
    "life_map",
    "achievement",
    "transition",
    "setback_rebound",
    "leadership_expression",
    "identity_anchor",
    "ground_to_scene",
    "confirm_highlights",
}

STOP_MARKERS = (
    "先这样",
    "先到这里",
    "不想继续",
    "直接进入下一步",
    "先进入下一步",
    "我们继续下一个",
    "先不用聊了",
)

SENSITIVE_MARKERS = ("失败", "低谷", "焦虑", "压力", "burnout", "卡住", "受挫")
LOW_SIGNAL_PREFIXES = (
    "我最近最想弄明白的是",
    "我最想弄明白的是",
    "我想弄明白的是",
    "我想弄明白",
    "如果要挑几段经历",
    "最能证明我能力的一次",
    "真正让我意识到",
    "如果要说不太顺利的一段",
    "开始被别人看见",
    "还有一个我不想漏掉的节点",
    "如果只留几个节点",
)


class EvidenceRecord(BaseModel):
    source: str
    quote: str
    confidence: float


class HighlightMoment(BaseModel):
    id: str
    title: str
    summary: str
    category: str
    timeframe: str = "unknown"
    evidence: list[str] = Field(default_factory=list)
    confidence: float = 0.8
    meaning_note: str | None = None


class CurrentFocus(BaseModel):
    core_question: str = ""
    current_stage: str = ""
    near_term_goal: str = ""
    constraints: list[str] = Field(default_factory=list)


class BasicInfo(BaseModel):
    name: str | None = None
    age_range: str | None = None
    location: str | None = None
    education: list[str] = Field(default_factory=list)
    current_role_or_stage: str = ""
    career_history_summary: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class UserLanguageNotes(BaseModel):
    self_descriptions: list[str] = Field(default_factory=list)
    repeated_phrases: list[str] = Field(default_factory=list)
    sensitive_topics: list[str] = Field(default_factory=list)


class ProfilePacket(BaseModel):
    collection_status: CollectionStatus
    completeness_score: float
    current_focus: CurrentFocus
    basic_info: BasicInfo
    highlight_moments: list[HighlightMoment]
    missing_fields: list[str]
    memory_conflicts: list[dict[str, Any]]
    profile_evidence: dict[str, list[EvidenceRecord]]
    user_language_notes: UserLanguageNotes


class ProfileAgentState(TypedDict, total=False):
    conversation_history: list[dict[str, str]]
    memory_summary: str
    memory_facts: list[str]
    profile_snapshots: list[dict[str, Any]]
    current_user_query: str
    dialogue_turn_count: int
    next_question: str
    question_type: QuestionType
    asked_question_types: list[QuestionType]
    latest_user_message: str
    basic_info: dict[str, Any]
    current_focus: dict[str, Any]
    highlight_moments: list[dict[str, Any]]
    missing_fields: list[str]
    clarifying_questions: list[str]
    profile_evidence: dict[str, list[dict[str, Any]]]
    memory_conflicts: list[dict[str, Any]]
    user_language_notes: dict[str, Any]
    latest_extraction: dict[str, Any]
    collection_status: CollectionStatus
    profile_packet: dict[str, Any]
    completion_reason: str
    latest_reply_style: str


@dataclass
class AgentTurn:
    status: Literal["awaiting_user", "completed"]
    message: str | None
    state: dict[str, Any]
    profile_packet: dict[str, Any] | None = None


class LLMQuestionPlan(BaseModel):
    question_type: QuestionType
    next_question: str


class LLMExtractionResult(BaseModel):
    basic_info_updates: dict[str, Any] = Field(default_factory=dict)
    current_focus_updates: dict[str, Any] = Field(default_factory=dict)
    highlight_candidates: list[dict[str, Any]] = Field(default_factory=list)
    profile_evidence_updates: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    memory_conflict_updates: list[dict[str, Any]] = Field(default_factory=list)
    user_language_updates: dict[str, list[str]] = Field(default_factory=dict)
    clarifying_questions: list[str] = Field(default_factory=list)
    user_requested_stop: bool = False
    reply_style: Literal["concrete", "abstract", "mixed"] = "mixed"


class RuleBasedProfileLLM:
    def prepare_question(self, state: ProfileAgentState) -> LLMQuestionPlan:
        question_type = choose_question_type(state)
        question = render_question(question_type, state)
        return LLMQuestionPlan(question_type=question_type, next_question=question)

    def extract_profile_update(self, state: ProfileAgentState) -> LLMExtractionResult:
        text = state.get("latest_user_message", "").strip()
        question_type = state["question_type"]
        return LLMExtractionResult(
            basic_info_updates=extract_basic_info_updates(text),
            current_focus_updates=extract_current_focus_updates(text, question_type, state),
            highlight_candidates=extract_highlight_candidates(text, question_type, state),
            profile_evidence_updates=build_evidence_updates(text, question_type, state),
            memory_conflict_updates=detect_memory_conflicts(text, state),
            user_language_updates=extract_user_language_updates(text),
            clarifying_questions=[],
            user_requested_stop=detect_stop_request(text),
            reply_style=infer_reply_style(text),
        )


class DeepSeekProfileLLM:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-chat",
        temperature: float = 0.3,
        fallback: RuleBasedProfileLLM | None = None,
    ) -> None:
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model = model
        self._temperature = temperature
        self._fallback = fallback or RuleBasedProfileLLM()

    @classmethod
    def from_env(cls) -> DeepSeekProfileLLM:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY is required for deepseek mode.")
        return cls(
            api_key=api_key,
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            temperature=float(os.getenv("DEEPSEEK_TEMPERATURE", "0.3")),
        )

    def prepare_question(self, state: ProfileAgentState) -> LLMQuestionPlan:
        safe_state = ensure_defaults(state)
        fallback = self._fallback.prepare_question(safe_state)
        if fallback.question_type not in HEURISTIC_QUESTION_TYPES:
            return fallback
        payload = {
            "instruction": "Output valid json only.",
            "persona": {
                "role": "structured profile discovery guide",
                "style": [
                    "heuristic questioning",
                    "structured and curious",
                    "concrete and concise",
                    "one question at a time",
                ],
                "avoid": [
                    "recruiter tone",
                    "clinical diagnosis",
                    "interrogation",
                    "checklist phrasing",
                    "over-soothing therapy language",
                ],
            },
            "current_focus": safe_state["current_focus"],
            "basic_info": safe_state["basic_info"],
            "highlight_count": len(safe_state["highlight_moments"]),
            "highlight_categories": [item["category"] for item in safe_state["highlight_moments"]],
            "missing_fields": safe_state["missing_fields"],
            "latest_reply_style": safe_state.get("latest_reply_style", ""),
            "latest_user_message": safe_state.get("latest_user_message", ""),
            "question_type_hint": fallback.question_type,
            "fallback_question": fallback.next_question,
            "required_output_json_schema": {
                "question_type": "one of life_map, achievement, transition, setback_rebound, leadership_expression, identity_anchor, ground_to_scene, confirm_highlights",
                "next_question": "string",
            },
        }
        system_prompt = (
            "You generate the next user-facing question for a structured profile discovery guide. "
            "Return json only. Keep the language natural, clear, and concise. "
            "Ask exactly one question. Use heuristic questioning to gather useful user information. "
            "Prefer concrete experiences, decisions, goals, constraints, and turning points over emotional soothing. "
            "If the user shares something vulnerable, acknowledge it briefly and continue toward specifics."
        )
        try:
            data = self._chat_json(system_prompt, payload, max_tokens=500)
            return LLMQuestionPlan.model_validate(data)
        except Exception:
            return fallback

    def extract_profile_update(self, state: ProfileAgentState) -> LLMExtractionResult:
        safe_state = ensure_defaults(state)
        text = safe_state.get("latest_user_message", "").strip()
        fallback = self._fallback.extract_profile_update(safe_state)
        if safe_state["question_type"] not in HEURISTIC_QUESTION_TYPES:
            return fallback
        payload = {
            "instruction": "Output valid json only.",
            "task": "Extract factual profile updates from the latest user answer without psychological diagnosis.",
            "latest_user_message": text,
            "question_type": safe_state["question_type"],
            "current_focus": safe_state["current_focus"],
            "basic_info": safe_state["basic_info"],
            "existing_highlights": safe_state["highlight_moments"],
            "required_output_json_schema": {
                "basic_info_updates": {},
                "current_focus_updates": {},
                "highlight_candidates": [
                    {
                        "id": "string",
                        "title": "string",
                        "summary": "string",
                        "category": "string",
                        "timeframe": "string",
                        "evidence": ["string"],
                        "confidence": 0.0,
                        "meaning_note": "string or null",
                    }
                ],
                "profile_evidence_updates": {},
                "memory_conflict_updates": [],
                "user_language_updates": {
                    "self_descriptions": ["string"],
                    "repeated_phrases": ["string"],
                    "sensitive_topics": ["string"],
                },
                "clarifying_questions": ["string"],
                "user_requested_stop": False,
                "reply_style": "concrete|abstract|mixed",
            },
        }
        system_prompt = (
            "You extract structured profile updates from a Chinese user interview. "
            "Return json only. Keep the output factual and user-grounded. "
            "Do not infer psychology, destiny, or personality labels. "
            "Highlight moments may include achievements, transitions, setbacks, rebounds, expression, and identity anchors."
        )
        try:
            data = self._chat_json(system_prompt, payload, max_tokens=1400)
            result = LLMExtractionResult.model_validate(data)
            result = sanitize_extraction_result(result, fallback, text)
            if safe_state["question_type"] == "opening_current_focus":
                result.highlight_candidates = fallback.highlight_candidates
            if not result.current_focus_updates.get("near_term_goal") and result.current_focus_updates.get("core_question"):
                result.current_focus_updates["near_term_goal"] = result.current_focus_updates["core_question"]
            if not result.reply_style:
                result.reply_style = fallback.reply_style
            if not result.profile_evidence_updates:
                result.profile_evidence_updates = fallback.profile_evidence_updates
            result.user_requested_stop = result.user_requested_stop or fallback.user_requested_stop
            return result
        except Exception:
            return fallback

    def _chat_json(self, system_prompt: str, payload: dict[str, Any], *, max_tokens: int) -> dict[str, Any]:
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


def build_profile_interview_graph(
    llm: RuleBasedProfileLLM | DeepSeekProfileLLM | None = None,
) -> StateGraph:
    llm = llm or RuleBasedProfileLLM()
    graph = StateGraph(ProfileAgentState)
    graph.add_node("profile_entry", profile_entry)
    graph.add_node("prepare_question", lambda state: prepare_question(state, llm))
    graph.add_node("ask_user", ask_user)
    graph.add_node("extract_profile_update", lambda state: extract_profile_update(state, llm))
    graph.add_node("merge_profile_state", merge_profile_state)
    graph.add_node("evaluate_completion", evaluate_completion)
    graph.add_node("profile_exit", profile_exit)
    graph.add_edge(START, "profile_entry")
    graph.add_edge("profile_entry", "prepare_question")
    graph.add_edge("prepare_question", "ask_user")
    graph.add_edge("ask_user", "extract_profile_update")
    graph.add_edge("extract_profile_update", "merge_profile_state")
    graph.add_edge("merge_profile_state", "evaluate_completion")
    graph.add_conditional_edges(
        "evaluate_completion",
        route_after_evaluation,
        {
            "prepare_question": "prepare_question",
            "profile_exit": "profile_exit",
        },
    )
    graph.add_edge("profile_exit", END)
    return graph


class ProfileInterviewAgent:
    """Human-in-the-loop wrapper around the first profile interview agent."""

    def __init__(
        self,
        *,
        llm_mode: Literal["auto", "rule", "deepseek"] = "auto",
        llm: RuleBasedProfileLLM | DeepSeekProfileLLM | None = None,
    ) -> None:
        self._checkpointer = MemorySaver()
        self._llm = llm or resolve_llm(llm_mode)
        self._graph = build_profile_interview_graph(self._llm).compile(checkpointer=self._checkpointer)

    def start(
        self,
        thread_id: str | None = None,
        *,
        memory_summary: str = "",
        memory_facts: list[str] | None = None,
        profile_snapshots: list[dict[str, Any]] | None = None,
        current_user_query: str = "",
    ) -> AgentTurn:
        session_id = thread_id or str(uuid.uuid4())
        initial_state: ProfileAgentState = {
            "conversation_history": [],
            "memory_summary": memory_summary,
            "memory_facts": memory_facts or [],
            "profile_snapshots": profile_snapshots or [],
            "current_user_query": current_user_query,
        }
        return self._advance(initial_state, session_id)

    def reply(self, thread_id: str, user_message: str) -> AgentTurn:
        return self._advance(Command(resume=user_message), thread_id)

    def get_state(self, thread_id: str) -> dict[str, Any]:
        snapshot = self._graph.get_state(self._config(thread_id))
        return dict(snapshot.values)

    def _advance(self, payload: dict[str, Any] | Command, thread_id: str) -> AgentTurn:
        chunks = list(self._graph.stream(payload, self._config(thread_id)))
        interrupt_message: str | None = None
        for chunk in chunks:
            if "__interrupt__" in chunk:
                interrupt_message = str(chunk["__interrupt__"][0].value)
        state = self.get_state(thread_id)
        if interrupt_message is not None:
            return AgentTurn(
                status="awaiting_user",
                message=interrupt_message,
                state=state,
                profile_packet=state.get("profile_packet"),
            )
        return AgentTurn(
            status="completed",
            message=None,
            state=state,
            profile_packet=state.get("profile_packet"),
        )

    @staticmethod
    def _config(thread_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": thread_id}}


def profile_entry(state: ProfileAgentState) -> ProfileAgentState:
    return ensure_defaults(state)


def prepare_question(
    state: ProfileAgentState,
    llm: RuleBasedProfileLLM | DeepSeekProfileLLM | None = None,
) -> ProfileAgentState:
    safe_state = ensure_defaults(state)
    planner = llm or RuleBasedProfileLLM()
    plan = planner.prepare_question(safe_state)
    return {
        "question_type": plan.question_type,
        "next_question": plan.next_question,
        "collection_status": safe_state["collection_status"],
    }


def ask_user(state: ProfileAgentState) -> ProfileAgentState:
    safe_state = ensure_defaults(state)
    question = safe_state["next_question"]
    user_reply = interrupt(question)
    history = list(safe_state["conversation_history"])
    history.append({"role": "assistant", "content": question})
    history.append({"role": "user", "content": str(user_reply)})
    asked = list(safe_state["asked_question_types"])
    asked.append(safe_state["question_type"])
    return {
        "latest_user_message": str(user_reply),
        "dialogue_turn_count": safe_state["dialogue_turn_count"] + 1,
        "conversation_history": history,
        "asked_question_types": asked,
    }


def extract_profile_update(
    state: ProfileAgentState,
    llm: RuleBasedProfileLLM | DeepSeekProfileLLM | None = None,
) -> ProfileAgentState:
    safe_state = ensure_defaults(state)
    extractor = llm or RuleBasedProfileLLM()
    extraction = extractor.extract_profile_update(safe_state)
    latest_extraction = extraction.model_dump()
    return {"latest_extraction": latest_extraction, "latest_reply_style": extraction.reply_style}


def merge_profile_state(state: ProfileAgentState) -> ProfileAgentState:
    safe_state = ensure_defaults(state)
    extraction = safe_state.get("latest_extraction", {})
    basic_info = merge_basic_info(safe_state["basic_info"], extraction.get("basic_info_updates", {}))
    current_focus = merge_current_focus(
        safe_state["current_focus"], extraction.get("current_focus_updates", {})
    )
    highlights = merge_highlights(
        safe_state["highlight_moments"], extraction.get("highlight_candidates", [])
    )
    evidence = merge_profile_evidence(
        safe_state["profile_evidence"], extraction.get("profile_evidence_updates", {})
    )
    conflicts = merge_unique_dict_items(
        safe_state["memory_conflicts"], extraction.get("memory_conflict_updates", [])
    )
    language_notes = merge_user_language_notes(
        safe_state["user_language_notes"], extraction.get("user_language_updates", {})
    )
    missing_fields = compute_missing_fields(basic_info, current_focus, highlights)
    clarifying_questions = build_clarifying_questions(missing_fields, highlights)
    return {
        "basic_info": basic_info,
        "current_focus": current_focus,
        "highlight_moments": highlights,
        "profile_evidence": evidence,
        "memory_conflicts": conflicts,
        "user_language_notes": language_notes,
        "missing_fields": missing_fields,
        "clarifying_questions": clarifying_questions,
    }


def evaluate_completion(state: ProfileAgentState) -> ProfileAgentState:
    safe_state = ensure_defaults(state)
    minimum_ready = meets_minimum_handoff_threshold(safe_state)
    preferred_ready = meets_preferred_completion(safe_state)
    user_requested_stop = safe_state.get("latest_extraction", {}).get("user_requested_stop", False)

    if preferred_ready:
        status: CollectionStatus = "complete"
        reason = "preferred_coverage_reached"
    elif user_requested_stop and minimum_ready:
        status = "stopped_by_user"
        reason = "user_requested_stop_after_minimum_handoff"
    elif safe_state["dialogue_turn_count"] >= 10:
        status = "partial"
        reason = "turn_limit_reached"
    else:
        status = "in_progress"
        reason = "continue_collection"

    return {
        "collection_status": status,
        "completion_reason": reason,
        "profile_packet": build_profile_packet(
            safe_state,
            collection_status=status,
            completeness_score=calculate_completeness_score(safe_state),
        ),
    }


def route_after_evaluation(state: ProfileAgentState) -> str:
    status = state.get("collection_status", "in_progress")
    if status in {"complete", "partial", "stopped_by_user"}:
        return "profile_exit"
    return "prepare_question"


def profile_exit(state: ProfileAgentState) -> ProfileAgentState:
    safe_state = ensure_defaults(state)
    return {
        "profile_packet": build_profile_packet(
            safe_state,
            collection_status=safe_state["collection_status"],
            completeness_score=calculate_completeness_score(safe_state),
        )
    }


def ensure_defaults(state: ProfileAgentState) -> ProfileAgentState:
    safe_state = dict(state)
    safe_state.setdefault("conversation_history", [])
    safe_state.setdefault("memory_summary", "")
    safe_state.setdefault("memory_facts", [])
    safe_state.setdefault("profile_snapshots", [])
    safe_state.setdefault("current_user_query", "")
    safe_state.setdefault("dialogue_turn_count", 0)
    safe_state.setdefault("next_question", "")
    safe_state.setdefault("question_type", "opening_current_focus")
    safe_state.setdefault("asked_question_types", [])
    safe_state.setdefault("latest_user_message", "")
    safe_state.setdefault("basic_info", BasicInfo().model_dump())
    safe_state.setdefault("current_focus", CurrentFocus().model_dump())
    safe_state.setdefault("highlight_moments", [])
    safe_state.setdefault("missing_fields", [])
    safe_state.setdefault("clarifying_questions", [])
    safe_state.setdefault("profile_evidence", {})
    safe_state.setdefault("memory_conflicts", [])
    safe_state.setdefault("user_language_notes", UserLanguageNotes().model_dump())
    safe_state.setdefault("latest_extraction", {})
    safe_state.setdefault("collection_status", "in_progress")
    safe_state.setdefault("profile_packet", {})
    safe_state.setdefault("completion_reason", "")
    safe_state.setdefault("latest_reply_style", "")
    return safe_state  # type: ignore[return-value]


def resolve_llm(
    llm_mode: Literal["auto", "rule", "deepseek"],
) -> RuleBasedProfileLLM | DeepSeekProfileLLM:
    load_dotenv()
    if llm_mode == "rule":
        return RuleBasedProfileLLM()
    if llm_mode == "deepseek":
        return DeepSeekProfileLLM.from_env()
    if os.getenv("DEEPSEEK_API_KEY"):
        return DeepSeekProfileLLM.from_env()
    return RuleBasedProfileLLM()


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


def choose_question_type(state: ProfileAgentState) -> QuestionType:
    asked = set(state["asked_question_types"])
    highlights = state["highlight_moments"]
    current_focus = state["current_focus"]
    basic_info = state["basic_info"]
    reply_style = state.get("latest_reply_style", "")

    if not current_focus.get("core_question"):
        return "opening_current_focus"
    if (
        not current_focus.get("current_stage")
        and not basic_info.get("current_role_or_stage")
        and "current_stage" not in asked
    ):
        return "current_stage"
    if reply_style == "abstract" and "ground_to_scene" not in asked:
        return "ground_to_scene"

    covered_families = highlight_families(highlights)
    if not highlights:
        return "life_map"
    if "achievement" not in covered_families and "achievement" not in asked:
        return "achievement"
    if "transition" not in covered_families and "transition" not in asked:
        return "transition"
    if "setback_rebound" not in covered_families and "setback_rebound" not in asked:
        return "setback_rebound"
    if "leadership_expression" not in covered_families and "leadership_expression" not in asked:
        return "leadership_expression"
    if len(highlights) < 5:
        return "identity_anchor"
    return "confirm_highlights"


def render_question(question_type: QuestionType, state: ProfileAgentState) -> str:
    questions: dict[QuestionType, str] = {
        "opening_current_focus": (
            "我想先快速建立一个准确的背景图，再往下看关键经历。"
            "我们先从你现在最想解决的职业问题开始：你这次最想弄明白什么？"
        ),
        "current_stage": (
            "先补一条基础信息：你现在大概在哪个城市或阶段，"
            "目前主要在做什么角色、工作，或者处在什么状态？"
        ),
        "life_map": (
            "为了更快抓到你的主线，如果只挑 3 到 5 段最能解释今天的你的经历，会是哪几段？"
        ),
        "achievement": (
            "我想补一个最能证明你能力的节点。哪段经历最能说明你做成过一件有难度的事？"
            "当时你负责什么，结果是什么？"
        ),
        "transition": (
            "我想补一个方向变化的节点。什么时候你开始意识到，"
            "自己的方向、标准，或者想要的工作方式在变化？"
        ),
        "setback_rebound": (
            "再补一个低谷或受挫后的转折。有没有一段不太顺利，"
            "但后来明显改变了你做选择方式的经历？"
        ),
        "leadership_expression": (
            "再补一个影响力节点。什么时候你开始更明显地影响别人、"
            "带人，或者通过表达被别人看见？"
        ),
        "identity_anchor": (
            "如果最后只保留几个最能解释今天的你的节点，还有哪一段一定不能少？"
        ),
        "ground_to_scene": (
            "我们先别总结太大。选一个具体阶段就好："
            "学生时期、第一份工作，还是最近两年里的某个节点？"
        ),
        "confirm_highlights": (
            "我现在在收束关键节点。不是选最好看的经历，而是选最能解释今天的你的 5 个时刻。"
            "如果还差一个必须留下的节点，会是什么？"
        ),
    }
    if question_type == "transition" and state["current_focus"].get("core_question"):
        return (
            "听起来你现在最在意的是接下来往哪里走。"
            "我想往回补一个关键转折："
            "有没有一个阶段让你开始意识到，自己的方向、标准，或者想要的工作方式在变化？"
        )
    return questions[question_type]


def extract_basic_info_updates(text: str) -> dict[str, Any]:
    clauses = split_clauses(text)
    updates: dict[str, Any] = {}

    location = extract_location(text)
    if location:
        updates["location"] = location

    education = extract_education_items(text)
    if education:
        updates["education"] = education

    role = extract_current_stage(text)
    if role:
        updates["current_role_or_stage"] = role

    career_history = [
        clean_clause(clause)
        for clause in clauses
        if any(marker in clause for marker in ("大学", "工作", "项目", "创业", "写作", "媒体", "产品"))
        and not is_low_signal_clause(clause)
    ]
    if career_history:
        updates["career_history_summary"] = career_history[:5]

    skills = extract_list_by_markers(text, ("擅长", "会", "熟悉", "强项"))
    if skills:
        updates["skills"] = skills[:6]

    interests = extract_list_by_markers(text, ("喜欢", "感兴趣", "有能量", "热爱"))
    if interests:
        updates["interests"] = interests[:6]

    goals = extract_goal_clauses(text)
    if goals:
        updates["goals"] = goals[:4]

    constraints = extract_constraint_clauses(text)
    if constraints:
        updates["constraints"] = constraints[:4]

    return updates


def extract_current_focus_updates(
    text: str, question_type: QuestionType, state: ProfileAgentState
) -> dict[str, Any]:
    focus: dict[str, Any] = {}

    if question_type == "opening_current_focus":
        core_question = extract_core_question(text)
        if core_question:
            focus["core_question"] = core_question
    goal = first_or_empty(extract_goal_clauses(text))
    if goal:
        focus["near_term_goal"] = goal

    stage = extract_current_stage(text)
    if stage:
        focus["current_stage"] = stage

    constraints = extract_constraint_clauses(text)
    if constraints:
        focus["constraints"] = constraints[:4]

    if not focus.get("core_question") and state.get("current_user_query"):
        focus["core_question"] = state["current_user_query"]
    return focus


def extract_highlight_candidates(
    text: str, question_type: QuestionType, state: ProfileAgentState
) -> list[dict[str, Any]]:
    if question_type in {"opening_current_focus", "current_stage"}:
        return []

    if question_type in {"life_map", "identity_anchor", "ground_to_scene", "confirm_highlights"}:
        summaries = extract_moment_segments(text)
    else:
        summaries = [text.strip()] if len(text.strip()) >= 12 else []

    turn = state["dialogue_turn_count"]
    candidates: list[dict[str, Any]] = []
    for index, summary in enumerate(summaries, start=1):
        if len(summary) < 8:
            continue
        candidates.append(
            HighlightMoment(
                id=f"hm_{turn:02d}_{index:02d}",
                title=build_highlight_title(summary),
                summary=summary,
                category=infer_highlight_category(summary, question_type),
                timeframe=infer_timeframe(summary),
                evidence=[f"conversation_turn_{turn:02d}"],
                confidence=0.82 if question_type not in {"life_map", "confirm_highlights"} else 0.74,
                meaning_note=build_meaning_note(question_type),
            ).model_dump()
        )
    return candidates


def build_evidence_updates(
    text: str, question_type: QuestionType, state: ProfileAgentState
) -> dict[str, list[dict[str, Any]]]:
    source = f"conversation_turn_{state['dialogue_turn_count']:02d}"
    quote = text.strip()[:160]
    record = EvidenceRecord(source=source, quote=quote, confidence=0.82).model_dump()
    updates: dict[str, list[dict[str, Any]]] = {}
    if question_type == "opening_current_focus":
        updates["current_focus"] = [record]
    if question_type == "current_stage":
        updates["basic_info.current_role_or_stage"] = [record]
    if extract_current_stage(text):
        updates["basic_info.current_role_or_stage"] = [record]
    if extract_goal_clauses(text):
        updates["basic_info.goals"] = [record]
    if question_type in HEURISTIC_QUESTION_TYPES:
        updates["highlight_moments"] = [record]
    return updates


def detect_memory_conflicts(text: str, state: ProfileAgentState) -> list[dict[str, Any]]:
    current_goal = state["current_focus"].get("near_term_goal", "")
    new_goal = first_or_empty(extract_goal_clauses(text))
    if current_goal and new_goal and current_goal != new_goal and not similar_text(current_goal, new_goal):
        return [
            {
                "field": "near_term_goal",
                "source_a": "existing_profile",
                "source_b": f"conversation_turn_{state['dialogue_turn_count']:02d}",
                "conflict": f"Existing goal '{current_goal}' differs from latest goal '{new_goal}'.",
            }
        ]
    return []


def extract_user_language_updates(text: str) -> dict[str, list[str]]:
    clauses = split_clauses(text)
    updates: dict[str, list[str]] = {
        "self_descriptions": [],
        "repeated_phrases": [],
        "sensitive_topics": [],
    }
    for clause in clauses:
        if any(marker in clause for marker in ("我一直", "我总是", "我比较", "我更喜欢")):
            updates["self_descriptions"].append(clause)
        if any(marker in clause for marker in ("想换方向", "表达", "写作", "产品", "职业")):
            updates["repeated_phrases"].append(clause)
        if any(marker in clause.lower() for marker in SENSITIVE_MARKERS):
            updates["sensitive_topics"].append(clause)
    return updates


def merge_basic_info(existing: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    merged = BasicInfo.model_validate(existing).model_dump()
    for key, value in updates.items():
        if isinstance(value, list):
            merged[key] = dedupe_preserve_order(merged.get(key, []) + value)
        elif value:
            merged[key] = value
    return merged


def merge_current_focus(existing: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    merged = CurrentFocus.model_validate(existing).model_dump()
    for key, value in updates.items():
        if isinstance(value, list):
            merged[key] = dedupe_preserve_order(merged.get(key, []) + value)
        elif value and not merged.get(key):
            merged[key] = value
        elif value and key == "near_term_goal":
            merged[key] = value
    return merged


def merge_highlights(
    existing: list[dict[str, Any]], candidates: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    merged = list(existing)
    signatures = {highlight_signature(item["summary"], item["category"]) for item in existing}
    for candidate in candidates:
        signature = highlight_signature(candidate["summary"], candidate["category"])
        if signature in signatures:
            continue
        signatures.add(signature)
        merged.append(candidate)
    return merged


def merge_profile_evidence(
    existing: dict[str, list[dict[str, Any]]], updates: dict[str, list[dict[str, Any]]]
) -> dict[str, list[dict[str, Any]]]:
    merged = {key: list(value) for key, value in existing.items()}
    for key, value in updates.items():
        merged.setdefault(key, [])
        merged[key].extend(value)
    return merged


def merge_user_language_notes(existing: dict[str, Any], updates: dict[str, list[str]]) -> dict[str, Any]:
    notes = UserLanguageNotes.model_validate(existing).model_dump()
    for key, value in updates.items():
        notes[key] = dedupe_preserve_order(notes.get(key, []) + value)
    return notes


def merge_unique_dict_items(
    existing: list[dict[str, Any]], new_items: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    merged = list(existing)
    signatures = {str(item) for item in existing}
    for item in new_items:
        signature = str(item)
        if signature not in signatures:
            signatures.add(signature)
            merged.append(item)
    return merged


def compute_missing_fields(
    basic_info: dict[str, Any], current_focus: dict[str, Any], highlights: list[dict[str, Any]]
) -> list[str]:
    missing: list[str] = []
    if not current_focus.get("core_question"):
        missing.append("current_focus.core_question")
    if not current_focus.get("current_stage") and not basic_info.get("current_role_or_stage"):
        missing.append("current_focus.current_stage")
    if not current_focus.get("near_term_goal"):
        missing.append("current_focus.near_term_goal")
    if len(highlights) < 5:
        missing.append("highlight_moments")
    for family in ("achievement", "transition", "setback_rebound", "leadership_expression"):
        if family not in highlight_families(highlights):
            missing.append(f"highlight_family.{family}")
    return missing


def build_clarifying_questions(
    missing_fields: list[str], highlights: list[dict[str, Any]]
) -> list[str]:
    clarifying: list[str] = []
    if "highlight_moments" in missing_fields:
        clarifying.append("还有没有一个同样关键、但目前还没说到的人生节点？")
    if "current_focus.near_term_goal" in missing_fields:
        clarifying.append("如果把时间放到接下来半年到一年，你最想弄明白或推进的是什么？")
    if "current_focus.current_stage" in missing_fields:
        clarifying.append("如果用一句话说，你觉得自己现在大概处在一个什么阶段？")
    if len(highlights) < 3:
        clarifying.append("如果只留下几段最能解释今天的你的经历，还会有哪些？")
    return clarifying[:3]


def meets_minimum_handoff_threshold(state: ProfileAgentState) -> bool:
    current_focus = state["current_focus"]
    basic_info = state["basic_info"]
    highlights = state["highlight_moments"]
    return bool(
        current_focus.get("core_question")
        and (current_focus.get("current_stage") or basic_info.get("current_role_or_stage"))
        and len(highlights) >= 3
    )


def meets_preferred_completion(state: ProfileAgentState) -> bool:
    current_focus = state["current_focus"]
    basic_info = state["basic_info"]
    highlights = state["highlight_moments"]
    families = highlight_families(highlights)
    return bool(
        state["dialogue_turn_count"] >= 5
        and current_focus.get("core_question")
        and (current_focus.get("current_stage") or basic_info.get("current_role_or_stage"))
        and current_focus.get("near_term_goal")
        and len(highlights) >= 5
        and len(families) >= 3
    )


def calculate_completeness_score(state: ProfileAgentState) -> float:
    score = 0.0
    current_focus = state["current_focus"]
    basic_info = state["basic_info"]
    highlight_count = len(state["highlight_moments"])
    family_count = len(highlight_families(state["highlight_moments"]))
    if current_focus.get("core_question"):
        score += 0.25
    if current_focus.get("near_term_goal"):
        score += 0.15
    if current_focus.get("current_stage") or basic_info.get("current_role_or_stage"):
        score += 0.15
    score += min(highlight_count, 5) / 5 * 0.30
    score += min(family_count, 4) / 4 * 0.15
    return round(min(score, 1.0), 2)


def build_profile_packet(
    state: ProfileAgentState,
    *,
    collection_status: CollectionStatus,
    completeness_score: float,
) -> dict[str, Any]:
    packet = ProfilePacket(
        collection_status=collection_status,
        completeness_score=completeness_score,
        current_focus=CurrentFocus.model_validate(state["current_focus"]),
        basic_info=BasicInfo.model_validate(state["basic_info"]),
        highlight_moments=[HighlightMoment.model_validate(item) for item in state["highlight_moments"]],
        missing_fields=state["missing_fields"],
        memory_conflicts=state["memory_conflicts"],
        profile_evidence={
            key: [EvidenceRecord.model_validate(record) for record in records]
            for key, records in state["profile_evidence"].items()
        },
        user_language_notes=UserLanguageNotes.model_validate(state["user_language_notes"]),
    )
    return packet.model_dump()


def sanitize_extraction_result(
    result: LLMExtractionResult,
    fallback: LLMExtractionResult,
    source_text: str,
) -> LLMExtractionResult:
    data = result.model_dump()

    sanitized_focus: dict[str, Any] = {}
    for key, value in data["current_focus_updates"].items():
        if isinstance(value, str) and is_text_grounded(value, source_text):
            sanitized_focus[key] = value
        elif isinstance(value, list):
            grounded = [item for item in value if isinstance(item, str) and is_text_grounded(item, source_text)]
            if grounded:
                sanitized_focus[key] = grounded
    for key, value in fallback.current_focus_updates.items():
        if key not in sanitized_focus and value:
            sanitized_focus[key] = value
    data["current_focus_updates"] = sanitized_focus

    sanitized_basic: dict[str, Any] = {}
    for key, value in data["basic_info_updates"].items():
        if isinstance(value, str) and is_text_grounded(value, source_text):
            sanitized_basic[key] = value
        elif isinstance(value, list):
            grounded = [item for item in value if isinstance(item, str) and is_text_grounded(item, source_text)]
            if grounded:
                sanitized_basic[key] = grounded
    for key, value in fallback.basic_info_updates.items():
        if key not in sanitized_basic and value:
            sanitized_basic[key] = value
    data["basic_info_updates"] = sanitized_basic

    grounded_highlights = []
    for item in data["highlight_candidates"]:
        summary = item.get("summary", "")
        if is_text_grounded(summary, source_text):
            grounded_highlights.append(item)
    if not grounded_highlights and fallback.highlight_candidates:
        grounded_highlights = fallback.highlight_candidates
    data["highlight_candidates"] = grounded_highlights

    if data["profile_evidence_updates"] and not any(
        list(data["current_focus_updates"].values())
    ) and not data["highlight_candidates"]:
        data["profile_evidence_updates"] = fallback.profile_evidence_updates

    language = data.get("user_language_updates") or {}
    language.setdefault("self_descriptions", [])
    language.setdefault("repeated_phrases", [])
    language.setdefault("sensitive_topics", [])
    data["user_language_updates"] = language

    if data.get("reply_style") not in {"concrete", "abstract", "mixed"}:
        data["reply_style"] = fallback.reply_style

    return LLMExtractionResult.model_validate(data)


def split_clauses(text: str) -> list[str]:
    parts = re.split(r"[。！？；;\n]+", text)
    clauses: list[str] = []
    for part in parts:
        subparts = re.split(r"[，,、]|然后|后来|再后来|以及|还有", part)
        clauses.extend(piece.strip() for piece in subparts if piece.strip())
    return clauses


def extract_moment_segments(text: str) -> list[str]:
    return [clause for clause in split_clauses(text) if len(clause) >= 8][:3]


def clean_clause(text: str) -> str:
    cleaned = text.strip("，,。：:；;！？!？ ")
    for prefix in LOW_SIGNAL_PREFIXES:
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip("，,。：:；;！？!？ ")
    return cleaned


def is_low_signal_clause(text: str) -> bool:
    cleaned = clean_clause(text)
    if len(cleaned) < 4:
        return True
    return cleaned in {"我最近", "我现在", "后来", "当时"}


def normalize_text(text: str) -> str:
    return "".join(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]+", text)).lower()


def text_bigrams(text: str) -> set[str]:
    normalized = normalize_text(text)
    if len(normalized) < 2:
        return {normalized} if normalized else set()
    return {normalized[index : index + 2] for index in range(len(normalized) - 1)}


def grounding_score(candidate: str, source: str) -> float:
    candidate_norm = normalize_text(candidate)
    source_norm = normalize_text(source)
    if not candidate_norm:
        return 1.0
    if candidate_norm in source_norm:
        return 1.0
    candidate_pairs = text_bigrams(candidate)
    source_pairs = text_bigrams(source)
    if not candidate_pairs:
        return 0.0
    overlap = candidate_pairs & source_pairs
    return len(overlap) / len(candidate_pairs)


def is_text_grounded(candidate: str, source: str, *, min_ratio: float = 0.34) -> bool:
    candidate_norm = normalize_text(candidate)
    if len(candidate_norm) <= 2:
        return candidate_norm in normalize_text(source)
    return grounding_score(candidate, source) >= min_ratio


def extract_location(text: str) -> str | None:
    match = re.search(
        r"(?:在|住在|目前在)(新加坡|上海|北京|深圳|广州|杭州|香港|台北|东京|伦敦|纽约)",
        text,
    )
    return match.group(1) if match else None


def extract_education_items(text: str) -> list[str]:
    return [
        clean_clause(clause)
        for clause in split_clauses(text)
        if any(token in clause for token in ("大学", "本科", "硕士", "博士", "研究生", "校园"))
    ][:3]


def extract_current_stage(text: str) -> str | None:
    clauses = split_clauses(text)
    for clause in clauses:
        if any(token in clause for token in ("现在", "目前", "这段时间", "最近")):
            cleaned = clean_clause(clause)
            if not is_low_signal_clause(cleaned):
                return cleaned
    for clause in clauses:
        cleaned = clean_clause(clause)
        if is_low_signal_clause(cleaned):
            continue
        if re.search(r"(在.+做|正在做|主要在做|担任|是一名|负责|就职于|供职于)", cleaned):
            return cleaned
    return None


def extract_goal_clauses(text: str) -> list[str]:
    goals: list[str] = []
    core_question = extract_core_question(text)
    if core_question:
        goals.append(core_question)
    for clause in split_clauses(text):
        cleaned = clean_clause(clause)
        if is_low_signal_clause(cleaned):
            continue
        if any(token in cleaned for token in ("想", "希望", "目标", "转向", "继续")):
            goals.append(cleaned)
    return dedupe_preserve_order(goals)[:3]


def extract_constraint_clauses(text: str) -> list[str]:
    return [
        clean_clause(clause)
        for clause in split_clauses(text)
        if any(token in clause for token in ("但是", "不过", "担心", "顾虑", "限制", "卡住", "压力"))
        and not is_low_signal_clause(clause)
    ][:3]


def extract_list_by_markers(text: str, markers: tuple[str, ...]) -> list[str]:
    return [
        clean_clause(clause)
        for clause in split_clauses(text)
        if any(marker in clause for marker in markers) and not is_low_signal_clause(clause)
    ][:4]


def infer_reply_style(text: str) -> str:
    abstract_markers = ("迷茫", "很多事情", "挺复杂", "说不清", "不太好说")
    concrete_markers = ("有一次", "当时", "后来", "项目", "开始", "第一次", "那段时间")
    if any(marker in text for marker in concrete_markers):
        return "concrete"
    if any(marker in text for marker in abstract_markers):
        return "abstract"
    return "mixed"


def detect_stop_request(text: str) -> bool:
    lowered = text.lower()
    return any(marker in text or marker in lowered for marker in STOP_MARKERS)


def extract_core_question(text: str) -> str:
    first_sentence = re.split(r"[。！？!\?]", text, maxsplit=1)[0]
    patterns = [
        r"最想弄明白的是[：:，,]?(.*)",
        r"想弄明白的是[：:，,]?(.*)",
        r"想弄明白[：:，,]?(.*)",
    ]
    for pattern in patterns:
        match = re.search(pattern, first_sentence)
        if match:
            candidate = clean_clause(match.group(1))
            if candidate:
                return candidate
    clauses = [clean_clause(clause) for clause in split_clauses(first_sentence)]
    clauses = [clause for clause in clauses if not is_low_signal_clause(clause)]
    return clauses[0] if clauses else ""


def infer_highlight_category(summary: str, question_type: QuestionType) -> str:
    lowered = summary.lower()
    if question_type == "transition" or any(token in summary for token in ("转", "换方向", "改变", "重新")):
        return "transition"
    if question_type == "setback_rebound" or any(token in lowered for token in ("失败", "低谷", "burnout", "挫折", "压力")):
        return "personal_growth"
    if question_type == "leadership_expression":
        if any(token in summary for token in ("写", "分享", "表达", "内容", "文章", "采访")):
            return "content"
        return "leadership"
    if question_type == "achievement":
        if any(token in summary for token in ("项目", "上线", "推进", "负责", "协调")):
            return "project"
        return "achievement"
    if any(token in summary for token in ("大学", "本科", "校园")):
        return "education"
    if any(token in summary for token in ("写", "分享", "内容", "采访")):
        return "content"
    if any(token in summary for token in ("团队", "带", "领导", "管理", "影响")):
        return "leadership"
    if any(token in summary for token in ("项目", "产品", "创业")):
        return "project"
    return "career"


def infer_timeframe(summary: str) -> str:
    year_match = re.search(r"(20\d{2})", summary)
    if year_match:
        return year_match.group(1)
    for marker in ("大学", "第一份工作", "最近", "后来", "那段时间", "学生时期"):
        if marker in summary:
            return marker
    return "unknown"


def build_highlight_title(summary: str) -> str:
    title = split_clauses(summary)[0] if split_clauses(summary) else summary.strip()
    title = re.sub(r"^[我当时后来开始如果]+", "", title).strip()
    return title[:28] if len(title) > 28 else title


def build_meaning_note(question_type: QuestionType) -> str:
    mapping: dict[QuestionType, str] = {
        "current_stage": "A direct profile field collection turn for the user's current stage.",
        "life_map": "A broader life chapter that helps explain the user's path.",
        "achievement": "A proof-of-capability moment.",
        "transition": "A turning point that affected direction or standards.",
        "setback_rebound": "A difficult period that changed the user's way of seeing work or self.",
        "leadership_expression": "A visible moment of influence, leadership, or expression.",
        "identity_anchor": "A moment the user sees as representative of who they are.",
        "ground_to_scene": "A concrete scene that helps the user move from abstraction to lived experience.",
        "confirm_highlights": "A confirmed or refined highlight chosen for the final portrait.",
        "opening_current_focus": "The present question that frames the interview.",
    }
    return mapping[question_type]


def highlight_families(highlights: list[dict[str, Any]]) -> set[str]:
    families = set()
    for item in highlights:
        family = HIGHLIGHT_FAMILY_MAP.get(item.get("category", ""))
        if family:
            families.add(family)
    return families


def highlight_signature(summary: str, category: str) -> str:
    return f"{category}:{re.sub(r'\\s+', '', summary)[:48]}"


def similar_text(left: str, right: str) -> bool:
    return left in right or right in left


def dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        normalized = item.strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def first_or_empty(items: list[str]) -> str:
    return items[0] if items else ""
