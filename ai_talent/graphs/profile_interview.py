from __future__ import annotations

import uuid
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from ..runtime import ExtractedInterviewSignal, InterviewRuntimeState, RuntimeConfig
from ..schemas.profile import AgentTurn, HighlightMoment, ProfilePacket
from ..services.llm import PROFILE_EXIT_TOKENS, create_profile_interview_llm, normalize_text
from ..services.trace_recorder import TraceRecorder

COMPLETE_HIGHLIGHT_TARGET = 5


def bootstrap_interview(_: InterviewRuntimeState) -> dict[str, Any]:
    return {
        "collection_status": "in_progress",
        "asked_question_types": [],
        "highlight_inventory": [],
        "contradiction_flags": [],
        "quality_flags": [],
        "coverage": {"highlight_count": 0, "has_core_question": False},
        "basic_info": {},
        "current_focus": {},
        "missing_fields": ["current_focus.core_question"],
        "completeness_score": 0.0,
    }


def plan_question_node(state: InterviewRuntimeState, llm: Any) -> dict[str, Any]:
    if "low_signal" in state.get("quality_flags", []):
        question_type = "low_signal_recovery"
        pending_question = "Take your time. Even a small concrete moment is enough."
        question_goal = "recover_signal"
    else:
        plan = llm.prepare_question(state)
        question_type = plan.get("question_type", "life_map")
        pending_question = plan.get("next_question", "Tell me about one experience that matters here.")
        question_goal = "gather_next_signal"

    asked_question_types = list(state.get("asked_question_types", []))
    if question_type not in asked_question_types:
        asked_question_types.append(question_type)

    return {
        "question_type": question_type,
        "question_goal": question_goal,
        "pending_question": pending_question,
        "conversation_history": [{"role": "assistant", "content": pending_question}],
        "asked_question_types": asked_question_types,
    }


def await_user_node(state: InterviewRuntimeState) -> dict[str, Any]:
    latest_user_message = interrupt({"question": state.get("pending_question"), "question_type": state.get("question_type")})
    return {"latest_user_message": latest_user_message}


def ingest_user_reply_node(state: InterviewRuntimeState) -> dict[str, Any]:
    normalized_user_text = normalize_text(state.get("latest_user_message", ""))
    return {
        "normalized_user_text": normalized_user_text,
        "conversation_history": [{"role": "user", "content": normalized_user_text}],
    }


def extract_signal_node(state: InterviewRuntimeState, llm: Any) -> dict[str, Any]:
    text = normalize_text(state.get("normalized_user_text", ""))
    if text in PROFILE_EXIT_TOKENS:
        signal = ExtractedInterviewSignal(user_stop_intent=True)
    elif len(text) < 2:
        signal = ExtractedInterviewSignal(energy_observation="LOW_SIGNAL", quality_flags=["low_signal"])
    else:
        extraction = llm.extract(text, state)
        signal = ExtractedInterviewSignal(
            highlight_candidates=extraction.highlight_candidates,
            contradiction_flags=extraction.contradiction_flags,
            energy_observation=extraction.energy_observation,
            quality_flags=["low_signal"] if extraction.low_signal else [],
            user_stop_intent=extraction.user_requested_stop,
        )
    return {"latest_signal": signal.model_dump()}


def merge_profile_memory_node(state: InterviewRuntimeState) -> dict[str, Any]:
    signal = ExtractedInterviewSignal.model_validate(state.get("latest_signal", {}))
    highlights = _merge_highlights(
        state.get("highlight_inventory", []),
        signal.highlight_candidates,
    )
    contradiction_flags = list(dict.fromkeys(state.get("contradiction_flags", []) + signal.contradiction_flags))
    basic_info, current_focus = _merge_profile_fields(
        state.get("basic_info", {}),
        state.get("current_focus", {}),
        state.get("question_type", ""),
        state.get("normalized_user_text", ""),
        signal,
    )

    coverage = {
        "highlight_count": len(highlights),
        "has_core_question": bool(current_focus.get("core_question")),
    }
    missing_fields = []
    if not current_focus.get("core_question"):
        missing_fields.append("current_focus.core_question")
    completeness = round(min(len(highlights) / COMPLETE_HIGHLIGHT_TARGET, 1.0), 2) if highlights else 0.0

    return {
        "highlight_inventory": highlights,
        "contradiction_flags": contradiction_flags,
        "quality_flags": signal.quality_flags,
        "energy_observation": signal.energy_observation or state.get("energy_observation"),
        "basic_info": basic_info,
        "current_focus": current_focus,
        "missing_fields": missing_fields,
        "coverage": coverage,
        "completeness_score": completeness,
        "collection_status": _collection_status(signal.user_stop_intent, len(highlights)),
    }


def route_interview_node(state: InterviewRuntimeState) -> dict[str, Any]:
    if state.get("collection_status") in ("complete", "partial"):
        return {"next_step": "finalize_profile", "route_reason": "profile_complete_enough"}
    return {"next_step": "plan_question", "route_reason": "need_more_signal"}


def select_interview_next_step(state: InterviewRuntimeState) -> str:
    return state.get("next_step", "plan_question")


def finalize_profile_node(state: InterviewRuntimeState) -> dict[str, Any]:
    return {"profile_packet": _build_profile_packet(state).model_dump()}


def create_profile_interview_graph(llm_mode: str = "deepseek", *, allow_provider_fallback: bool = False):
    llm = create_profile_interview_llm(llm_mode, allow_provider_fallback=allow_provider_fallback)
    builder = StateGraph(InterviewRuntimeState)
    builder.add_node("bootstrap_interview", bootstrap_interview)
    builder.add_node("plan_question", lambda state: plan_question_node(state, llm))
    builder.add_node("await_user", await_user_node)
    builder.add_node("ingest_user_reply", ingest_user_reply_node)
    builder.add_node("extract_signal", lambda state: extract_signal_node(state, llm))
    builder.add_node("merge_profile_memory", merge_profile_memory_node)
    builder.add_node("route_interview", route_interview_node)
    builder.add_node("finalize_profile", finalize_profile_node)

    builder.add_edge(START, "bootstrap_interview")
    builder.add_edge("bootstrap_interview", "plan_question")
    builder.add_edge("plan_question", "await_user")
    builder.add_edge("await_user", "ingest_user_reply")
    builder.add_edge("ingest_user_reply", "extract_signal")
    builder.add_edge("extract_signal", "merge_profile_memory")
    builder.add_edge("merge_profile_memory", "route_interview")
    builder.add_conditional_edges(
        "route_interview",
        select_interview_next_step,
        {"plan_question": "plan_question", "finalize_profile": "finalize_profile"},
    )
    builder.add_edge("finalize_profile", END)
    return builder.compile(checkpointer=MemorySaver())


def start_profile_interview(graph: Any, thread_id: str, recorder: TraceRecorder | None = None) -> AgentTurn:
    runtime = RuntimeConfig(thread_id=thread_id)
    config = runtime.as_runnable_config()
    _stream_to_pause(graph, {}, config, recorder)
    state = graph.get_state(config).values or {}
    return AgentTurn(status="awaiting_user", message=state.get("pending_question"), state=state)


def reply_profile_interview(
    graph: Any,
    thread_id: str,
    text: str,
    recorder: TraceRecorder | None = None,
) -> AgentTurn:
    runtime = RuntimeConfig(thread_id=thread_id)
    config = runtime.as_runnable_config()
    _stream_to_pause(graph, Command(resume=text), config, recorder)
    state = graph.get_state(config).values or {}
    profile_packet = state.get("profile_packet")
    status = "completed" if profile_packet else "awaiting_user"
    return AgentTurn(
        status=status,
        message=state.get("pending_question"),
        state=state,
        profile_packet=profile_packet,
    )


def run_profile_interview(
    answers: list[str],
    llm_mode: str = "deepseek",
    *,
    allow_provider_fallback: bool = False,
) -> ProfilePacket | None:
    graph = create_profile_interview_graph(llm_mode, allow_provider_fallback=allow_provider_fallback)
    thread_id = str(uuid.uuid4())
    turn = start_profile_interview(graph, thread_id)
    for answer in answers:
        turn = reply_profile_interview(graph, thread_id, answer)
        if turn.profile_packet:
            return ProfilePacket.model_validate(turn.profile_packet)

    if turn.state.get("highlight_inventory"):
        partial_state = dict(turn.state)
        partial_state["collection_status"] = "partial"
        return _build_profile_packet(partial_state)
    return None


def _stream_to_pause(graph: Any, payload: Any, config: dict[str, Any], recorder: TraceRecorder | None) -> None:
    before_state = graph.get_state(config).values or {}
    for chunk in graph.stream(payload, config):
        node_name = next(iter(chunk))
        if node_name == "__interrupt__":
            continue
        after_state = graph.get_state(config).values or {}
        if recorder is not None:
            metadata = {"route_decision": after_state.get("next_step")} if node_name == "route_interview" else None
            recorder.record(node_name, before_state, after_state, metadata)
        before_state = after_state


def _merge_highlights(existing: list[dict[str, Any]], candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in [*existing, *candidates]:
        normalized = _normalize_highlight(item)
        dedupe_key = normalized["title"].lower()
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        merged.append(normalized)
    return merged[:10]


def _normalize_highlight(item: dict[str, Any]) -> dict[str, Any]:
    title = normalize_text(item.get("title")) or normalize_text(item.get("summary"))[:48] or "Career moment"
    summary = normalize_text(item.get("summary")) or title
    evidence = item.get("evidence") or [summary]
    return {
        "id": item.get("id") or f"h_{uuid.uuid4().hex[:8]}",
        "title": title,
        "summary": summary,
        "category": item.get("category") or "achievement",
        "evidence": evidence,
        "confidence": item.get("confidence", 1.0),
        "meaning_note": item.get("meaning_note"),
    }


def _merge_profile_fields(
    basic_info: dict[str, Any],
    current_focus: dict[str, Any],
    question_type: str,
    latest_user_message: str,
    signal: ExtractedInterviewSignal,
) -> tuple[dict[str, Any], dict[str, Any]]:
    merged_basic_info = dict(basic_info)
    merged_current_focus = dict(current_focus)
    merged_basic_info.update(signal.basic_info_patch)
    merged_current_focus.update(signal.current_focus_patch)

    if question_type == "opening_current_focus" and latest_user_message and not merged_current_focus.get("core_question"):
        merged_current_focus["core_question"] = latest_user_message[:240]
    if merged_current_focus.get("core_question") and not merged_basic_info.get("goals"):
        merged_basic_info["goals"] = [merged_current_focus["core_question"]]

    return merged_basic_info, merged_current_focus


def _collection_status(user_stop_intent: bool, highlight_count: int) -> str:
    if user_stop_intent:
        return "partial"
    if highlight_count >= COMPLETE_HIGHLIGHT_TARGET:
        return "complete"
    return "in_progress"


def _build_profile_packet(state: InterviewRuntimeState) -> ProfilePacket:
    highlights = [HighlightMoment.model_validate(item) for item in state.get("highlight_inventory", [])]
    completeness = state.get("completeness_score")
    if completeness is None:
        completeness = round(min(len(highlights) / COMPLETE_HIGHLIGHT_TARGET, 1.0), 2) if highlights else 0.0
    return ProfilePacket(
        collection_status=state.get("collection_status", "partial"),
        completeness_score=completeness,
        highlight_moments=highlights,
        energy_observation=state.get("energy_observation"),
        contradiction_flags=state.get("contradiction_flags", []),
        basic_info=state.get("basic_info", {}),
        current_focus=state.get("current_focus", {}),
        missing_fields=state.get("missing_fields", []),
    )
