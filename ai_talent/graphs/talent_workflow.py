from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from ..runtime import RuntimeConfig, StageSubgraphState, WorkflowRuntimeState
from ..schemas.profile import ProfilePacket
from ..schemas.workflow import (
    ContentDirectionHypothesis,
    CreatorRiskRecord,
    CreatorStrengthPacketV2,
    IntakePacket,
    MatchedMentor,
    MentorMatchingPacket,
    NarrativePacketV2,
    ProductWorkflowMode,
    StrengthRecord,
    WorkplaceStrengthPacket,
)
from ..services.llm import (
    DeepSeekStructuredClient,
    WORKFLOW_PROMPTS,
    WorkflowStageSpec,
    execute_structured_stage,
    execute_structured_stage_result,
    normalize_text,
    sanitize_passthrough,
)
from ..services.mentors import load_mentor_library
from ..services.talent_taxonomy import infer_signal_talents, infer_talent_scores, infer_track_scores

INTAKE_SPEC = WorkflowStageSpec(
    "intake",
    WORKFLOW_PROMPTS["intake_system"],
    WORKFLOW_PROMPTS["intake_task"],
    IntakePacket,
    sanitize_passthrough,
)
NARRATIVE_SPEC = WorkflowStageSpec(
    "narrative",
    WORKFLOW_PROMPTS["narrative_system"],
    WORKFLOW_PROMPTS["narrative_task"],
    NarrativePacketV2,
    sanitize_passthrough,
)
WORKPLACE_SPEC = WorkflowStageSpec(
    "workplace",
    WORKFLOW_PROMPTS["workplace_system"],
    WORKFLOW_PROMPTS["workplace_task"],
    WorkplaceStrengthPacket,
    sanitize_passthrough,
)
CREATOR_SPEC = WorkflowStageSpec(
    "creator",
    WORKFLOW_PROMPTS["creator_system"],
    WORKFLOW_PROMPTS["creator_task"],
    CreatorStrengthPacketV2,
    sanitize_passthrough,
)
MENTOR_SPEC = WorkflowStageSpec(
    "mentor",
    WORKFLOW_PROMPTS["mentor_system"],
    WORKFLOW_PROMPTS["mentor_task"],
    MentorMatchingPacket,
    sanitize_passthrough,
)

CONTENT_MENTOR_IDS = ("m_010", "m_008", "m_029")
PRODUCT_MENTOR_IDS = ("m_007", "m_026", "m_003")
BRAND_MENTOR_IDS = ("m_001", "m_025", "m_030")
DEFAULT_MENTOR_IDS = ("m_001", "m_007", "m_010")
TRACK_MENTOR_IDS = {
    "brand": BRAND_MENTOR_IDS,
    "content": CONTENT_MENTOR_IDS,
    "product": PRODUCT_MENTOR_IDS,
}

CONTENT_KEYWORDS = ("content", "creator", "story", "media", "writing", "teaching", "newsletter", "advisory")
CONTENT_NEGATIONS = (
    "do not feel much pull toward public creator work",
    "do not want creator work",
    "do not want content work",
    "not creator work",
)
PRODUCT_KEYWORDS = ("product", "software", "pm", "tech", "ai", "operations", "operational", "operator", "systems", "execution")
BRAND_KEYWORDS = ("brand", "fashion", "beauty", "aesthetic", "merchandising", "community")
GOAL_PREFIXES = ("i want ", "i need ", "how do i ")
SIGNAL_PATTERNS = (
    (("beauty", "launch"), "brand launch orchestration"),
    (("cross-functional", "launch"), "cross-functional launch leadership"),
    (("engineering", "design"), "cross-functional launch leadership"),
    (("customer", "feedback"), "customer feedback synthesis"),
    (("onboarding", "customer"), "customer-informed product improvement"),
    (("operating", "review"), "operating cadence design"),
    (("hiring", "onboarding"), "scalable people systems"),
    (("execution", "risk"), "calm execution under pressure"),
    (("internal", "guides"), "translating complexity into clear writing"),
    (("messy", "topics"), "translating complexity into clear writing"),
    (("messy", "idea"), "narrative clarity under ambiguity"),
    (("coach", "ambiguous"), "coaching through ambiguity"),
    (("aesthetic", "brief"), "aesthetic intuition translated into strategy"),
    (("brand", "world"), "brand world building"),
    (("brand", "building"), "brand world building"),
    (("systems", "coaching"), "systems-minded coaching"),
    (("systems", "execution"), "systems-led operational judgment"),
)

@dataclass(frozen=True)
class StageDefinition:
    stage_id: str
    output_key: str
    spec: WorkflowStageSpec
    fallback_builder: Callable[[IntakePacket], BaseModel]
    payload_builder: Callable[[IntakePacket], dict[str, Any]]


def create_talent_workflow_graph(
    llm_mode: ProductWorkflowMode = "deepseek",
    *,
    allow_provider_fallback: bool = False,
):
    client = DeepSeekStructuredClient.from_env() if llm_mode == "deepseek" else None
    mentor_library = load_mentor_library()
    stage_definitions = _build_stage_definitions(mentor_library)

    graph = StateGraph(WorkflowRuntimeState)
    graph.add_node("bootstrap_workflow", bootstrap_workflow_node)
    graph.add_node(
        "build_intake",
        lambda state: _run_intake_stage(
                state["profile_packet"],
                state.get("memory_summary", ""),
                state.get("memory_facts", []),
                llm_mode,
                client,
                allow_provider_fallback,
            ),
    )
    graph.add_node("dispatch_stage_subgraphs", lambda _: {})
    for definition in stage_definitions:
        stage_subgraph = _create_stage_subgraph(definition, llm_mode, client, allow_provider_fallback)
        graph.add_node(
            f"{definition.stage_id}_subgraph",
            _create_stage_runner_node(stage_subgraph),
        )
    graph.add_node("collect_stage_results", collect_stage_results_node)
    graph.add_node("finalize_workflow", finalize_workflow_node)

    graph.add_edge(START, "bootstrap_workflow")
    graph.add_edge("bootstrap_workflow", "build_intake")
    graph.add_edge("build_intake", "dispatch_stage_subgraphs")
    for definition in stage_definitions:
        graph.add_edge("dispatch_stage_subgraphs", f"{definition.stage_id}_subgraph")
        graph.add_edge(f"{definition.stage_id}_subgraph", "collect_stage_results")
    graph.add_edge("collect_stage_results", "finalize_workflow")
    graph.add_edge("finalize_workflow", END)
    return graph.compile(checkpointer=MemorySaver())


def run_talent_workflow(
    profile_packet: dict[str, Any] | ProfilePacket,
    *,
    llm_mode: ProductWorkflowMode = "deepseek",
    allow_provider_fallback: bool = False,
    memory_summary: str = "",
    memory_facts: list[str] | None = None,
) -> dict[str, Any]:
    packet = ProfilePacket.model_validate(profile_packet)
    graph = create_talent_workflow_graph(llm_mode, allow_provider_fallback=allow_provider_fallback)
    runtime = RuntimeConfig(
        llm_mode=llm_mode,
        allow_provider_fallback=allow_provider_fallback,
        memory_summary=memory_summary,
        memory_facts=tuple(memory_facts or []),
    )
    final_state = graph.invoke(
        {
            "llm_mode": llm_mode,
            "provider": "deepseek" if llm_mode == "deepseek" else "rule",
            "model": "deepseek-chat" if llm_mode == "deepseek" else "rule",
            "allow_provider_fallback": allow_provider_fallback,
            "profile_packet": packet,
            "memory_summary": memory_summary,
            "memory_facts": memory_facts or [],
        },
        runtime.as_runnable_config(),
    )
    return serialize_workflow_result(final_state)


def serialize_workflow_result(state: TalentWorkflowState) -> dict[str, Any]:
    provider_events = state.get("provider_events", [])
    result = {
        "workflow_status": state.get("workflow_status"),
        "provider_metadata": {
            "llm_mode": state.get("llm_mode", "rule"),
            "provider": state.get("provider", "rule"),
            "model": _provider_model(state),
            "allow_provider_fallback": state.get("allow_provider_fallback", False),
            "fallback_used": any(event.get("fallback_used") for event in provider_events),
            "stage_events": provider_events,
            "stage_warnings": state.get("workflow_warnings", []),
            "stage_errors": state.get("workflow_errors", []),
        },
    }
    for key in (
        "intake_packet",
        "narrative_packet_v2",
        "workplace_strength_packet",
        "creator_strength_packet_v2",
        "mentor_matching_packet",
    ):
        if key in state:
            result[key] = state[key].model_dump()
    return result


def bootstrap_workflow_node(state: WorkflowRuntimeState) -> dict[str, Any]:
    return {
        "llm_mode": state.get("llm_mode", "rule"),
        "provider": state.get("provider", "rule"),
        "model": state.get("model", "rule"),
        "allow_provider_fallback": state.get("allow_provider_fallback", False),
        "workflow_status": "in_progress",
        "completed_stages": [],
        "workflow_warnings": [],
        "workflow_errors": [],
        "provider_events": [],
    }


def _provider_model(state: TalentWorkflowState) -> str:
    events = state.get("provider_events", [])
    for event in events:
        if event.get("model"):
            return str(event["model"])
    return str(state.get("model", "rule"))


def collect_stage_results_node(state: WorkflowRuntimeState) -> dict[str, Any]:
    required_packets = (
        "narrative_packet_v2",
        "workplace_strength_packet",
        "creator_strength_packet_v2",
        "mentor_matching_packet",
    )
    missing = [key for key in required_packets if key not in state]
    if missing:
        return {
            "workflow_status": "failed",
            "workflow_errors": [f"missing_stage_output:{packet_key}" for packet_key in missing],
        }
    return {"workflow_status": "in_progress"}


def finalize_workflow_node(state: WorkflowRuntimeState) -> dict[str, Any]:
    if state.get("workflow_errors"):
        return {"workflow_status": "failed"}
    return {"workflow_status": "complete"}


def _build_stage_definitions(mentor_library: list[dict[str, Any]]) -> tuple[StageDefinition, ...]:
    return (
        StageDefinition(
            stage_id="narrative",
            output_key="narrative_packet_v2",
            spec=NARRATIVE_SPEC,
            fallback_builder=_rule_narrative,
            payload_builder=lambda intake_packet: {"intake_packet": intake_packet.model_dump()},
        ),
        StageDefinition(
            stage_id="workplace",
            output_key="workplace_strength_packet",
            spec=WORKPLACE_SPEC,
            fallback_builder=_rule_workplace,
            payload_builder=lambda intake_packet: {"intake_packet": intake_packet.model_dump()},
        ),
        StageDefinition(
            stage_id="creator",
            output_key="creator_strength_packet_v2",
            spec=CREATOR_SPEC,
            fallback_builder=_rule_creator,
            payload_builder=lambda intake_packet: {"intake_packet": intake_packet.model_dump()},
        ),
        StageDefinition(
            stage_id="mentor",
            output_key="mentor_matching_packet",
            spec=MENTOR_SPEC,
            fallback_builder=lambda intake_packet: _rule_mentor_matching(intake_packet, mentor_library),
            payload_builder=lambda intake_packet: {
                "intake_packet": intake_packet.model_dump(),
                "mentor_library": mentor_library,
            },
        ),
    )


def _create_stage_subgraph(
    definition: StageDefinition,
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
    allow_provider_fallback: bool,
):
    graph = StateGraph(StageSubgraphState)
    graph.add_node("prepare_stage_input", lambda state: prepare_stage_input_node(state, definition))
    graph.add_node(
        "generate_stage_candidate",
        lambda state: generate_stage_candidate_node(state, definition, llm_mode, client, allow_provider_fallback),
    )
    graph.add_node("validate_or_heal_stage", lambda state: validate_or_heal_stage_node(state, definition))
    graph.add_node("finalize_stage_packet", lambda state: finalize_stage_packet_node(state, definition))
    graph.add_edge(START, "prepare_stage_input")
    graph.add_edge("prepare_stage_input", "generate_stage_candidate")
    graph.add_edge("generate_stage_candidate", "validate_or_heal_stage")
    graph.add_edge("validate_or_heal_stage", "finalize_stage_packet")
    graph.add_edge("finalize_stage_packet", END)
    return graph.compile()


def _create_stage_runner_node(stage_subgraph: Any):
    def run_stage(state: WorkflowRuntimeState) -> dict[str, Any]:
        result = stage_subgraph.invoke({"intake_packet": state["intake_packet"]})
        return {
            key: value
            for key, value in result.items()
            if key not in {"intake_packet", "stage_request", "stage_candidate", "validated_packet"}
        }

    return run_stage


def prepare_stage_input_node(state: StageSubgraphState, definition: StageDefinition) -> dict[str, Any]:
    intake_packet = IntakePacket.model_validate(state["intake_packet"])
    return {"stage_request": definition.payload_builder(intake_packet)}


def generate_stage_candidate_node(
    state: StageSubgraphState,
    definition: StageDefinition,
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
    allow_provider_fallback: bool,
) -> dict[str, Any]:
    intake_packet = IntakePacket.model_validate(state["intake_packet"])
    fallback_packet = definition.fallback_builder(intake_packet)
    if llm_mode == "rule" or client is None:
        return {
            "stage_candidate": fallback_packet.model_dump(),
            "fallback_used": False,
            "provider_events": [
                _provider_event(
                    definition.stage_id,
                    provider="rule",
                    model="rule",
                    fallback_used=False,
                )
            ],
        }

    result = execute_structured_stage_result(
        definition.spec,
        payload=state.get("stage_request", {}),
        fallback_packet=fallback_packet,
        client=client,
        allow_provider_fallback=allow_provider_fallback,
    )
    warnings = []
    if result.fallback_used:
        warnings.append(f"{definition.stage_id}:provider_fallback")
    if result.error:
        warnings.append(f"{definition.stage_id}:{result.error}")
    return {
        "stage_candidate": result.packet.model_dump(),
        "fallback_used": result.fallback_used,
        "stage_error": result.error,
        "stage_warning_messages": warnings,
        "provider_events": [
            _provider_event(
                definition.stage_id,
                provider=client.provider_name,
                model=client.model_name,
                fallback_used=result.fallback_used,
                error=result.error,
            )
        ],
    }


def validate_or_heal_stage_node(state: StageSubgraphState, definition: StageDefinition) -> dict[str, Any]:
    packet = definition.spec.output_model.model_validate(state.get("stage_candidate", {}))
    return {"validated_packet": packet}


def finalize_stage_packet_node(state: StageSubgraphState, definition: StageDefinition) -> dict[str, Any]:
    return {
        definition.output_key: state.get("validated_packet"),
        "completed_stages": [definition.stage_id],
        "workflow_warnings": state.get("stage_warning_messages", []),
        "provider_events": state.get("provider_events", []),
    }


def _provider_event(
    stage_id: str,
    *,
    provider: str,
    model: str,
    fallback_used: bool,
    error: str | None = None,
) -> dict[str, Any]:
    event: dict[str, Any] = {
        "stage_id": stage_id,
        "provider": provider,
        "model": model,
        "fallback_used": fallback_used,
    }
    if error:
        event["error"] = error
    return event


def _run_intake_stage(
    profile_packet: ProfilePacket,
    memory_summary: str,
    memory_facts: list[str],
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
    allow_provider_fallback: bool,
) -> dict[str, Any]:
    fallback = _rule_intake(profile_packet, memory_summary=memory_summary, memory_facts=memory_facts)
    if llm_mode == "rule" or client is None:
        return {
            "intake_packet": fallback,
            "provider_events": [
                _provider_event("intake", provider="rule", model="rule", fallback_used=False)
            ],
        }
    result = execute_structured_stage_result(
        INTAKE_SPEC,
        payload={
            "profile_packet": profile_packet.model_dump(),
            "memory_summary": memory_summary,
            "memory_facts": memory_facts,
        },
        fallback_packet=fallback,
        client=client,
        allow_provider_fallback=allow_provider_fallback,
    )
    warnings = ["intake:provider_fallback"] if result.fallback_used else []
    if result.error:
        warnings.append(f"intake:{result.error}")
    return {
        "intake_packet": result.packet,
        "workflow_warnings": warnings,
        "provider_events": [
            _provider_event(
                "intake",
                provider=client.provider_name,
                model=client.model_name,
                fallback_used=result.fallback_used,
                error=result.error,
            )
        ],
    }


def _run_narrative_stage(
    intake_packet: IntakePacket,
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
) -> NarrativePacketV2:
    fallback = _rule_narrative(intake_packet)
    if llm_mode == "rule" or client is None:
        return fallback
    return execute_structured_stage(
        NARRATIVE_SPEC,
        payload={"intake_packet": intake_packet.model_dump()},
        fallback_packet=fallback,
        client=client,
    )


def _run_workplace_stage(
    intake_packet: IntakePacket,
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
) -> WorkplaceStrengthPacket:
    fallback = _rule_workplace(intake_packet)
    if llm_mode == "rule" or client is None:
        return fallback
    return execute_structured_stage(
        WORKPLACE_SPEC,
        payload={"intake_packet": intake_packet.model_dump()},
        fallback_packet=fallback,
        client=client,
    )


def _run_creator_stage(
    intake_packet: IntakePacket,
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
) -> CreatorStrengthPacketV2:
    fallback = _rule_creator(intake_packet)
    if llm_mode == "rule" or client is None:
        return fallback
    return execute_structured_stage(
        CREATOR_SPEC,
        payload={"intake_packet": intake_packet.model_dump()},
        fallback_packet=fallback,
        client=client,
    )


def _run_mentor_stage(
    intake_packet: IntakePacket,
    mentor_library: list[dict[str, Any]],
    llm_mode: ProductWorkflowMode,
    client: DeepSeekStructuredClient | None,
) -> MentorMatchingPacket:
    fallback = _rule_mentor_matching(intake_packet, mentor_library)
    if llm_mode == "rule" or client is None:
        return fallback
    return execute_structured_stage(
        MENTOR_SPEC,
        payload={"intake_packet": intake_packet.model_dump(), "mentor_library": mentor_library},
        fallback_packet=fallback,
        client=client,
    )


def _rule_intake(
    profile_packet: ProfilePacket,
    *,
    memory_summary: str = "",
    memory_facts: list[str] | None = None,
) -> IntakePacket:
    highlights = profile_packet.highlight_moments
    background = [normalize_text(item.summary or item.title) for item in highlights]
    background = [item for item in background if item]
    if memory_summary:
        background.insert(0, normalize_text(memory_summary))
    if memory_facts:
        background.extend(normalize_text(item) for item in memory_facts if normalize_text(item))

    goals = list(profile_packet.basic_info.goals[:2])
    if not goals and profile_packet.current_focus.core_question:
        goals = [normalize_text(profile_packet.current_focus.core_question)]

    strength_signals = _extract_strength_signals(highlights)
    evidence_index = {
        normalize_text(item.title) or f"highlight_{index}": item.evidence or [item.summary]
        for index, item in enumerate(highlights, start=1)
    }
    dissatisfaction = [
        item.summary
        for item in highlights
        if any(token in item.summary.lower() for token in ("burnout", "stuck", "blocked", "焦虑", "厌倦"))
    ][:2]
    constraints = profile_packet.current_focus.constraints[:3]
    unresolved_questions = [] if goals else ["Career goal still needs clarification."]

    return IntakePacket(
        completeness_score=round(max(profile_packet.completeness_score, 0.5), 2),
        confidence_score=0.55,
        current_background=background[:5],
        career_goal=goals,
        dissatisfaction=dissatisfaction,
        constraints=constraints,
        strength_signals=strength_signals[:5],
        unresolved_questions=unresolved_questions,
        evidence_index=evidence_index,
    )


def _rule_narrative(intake_packet: IntakePacket) -> NarrativePacketV2:
    goal = _rewrite_goal(intake_packet.career_goal[0] if intake_packet.career_goal else "a clearer next-step direction")
    themes = [_signal_label_from_text(theme) for theme in intake_packet.strength_signals[:3] if _signal_label_from_text(theme)] or [
        "pattern recognition",
    ]
    lead_signal = themes[0]
    support_signal = themes[1] if len(themes) > 1 and themes[1] != lead_signal else "repeatable judgment under ambiguity"
    third_signal = themes[2] if len(themes) > 2 and themes[2] not in {lead_signal, support_signal} else "clear operating taste"
    supporting_evidence = _flatten_evidence(intake_packet.evidence_index)
    return NarrativePacketV2(
        completeness_score=0.65,
        confidence_score=0.55,
        core_narrative=(
            f"A repeatable pattern keeps showing up: {lead_signal} paired with {support_signal}. "
            f"That mix gives you real credibility for {goal}, especially if you keep building around {third_signal}."
        ),
        narrative_summary=f"You already create leverage through {lead_signal}. Paired with {support_signal}, it points toward {goal}.",
        narrative_themes=themes,
        supporting_evidence=supporting_evidence[:3],
    )


def _rule_workplace(intake_packet: IntakePacket) -> WorkplaceStrengthPacket:
    strengths = intake_packet.strength_signals or ["structured communication", "cross-functional execution"]
    core = _make_strength_record(
        strengths[0],
        _select_evidence_for_signal(strengths[0], intake_packet.evidence_index),
    )
    secondary_label = strengths[1] if len(strengths) > 1 else "problem decomposition"
    secondary = _make_strength_record(
        secondary_label,
        _select_evidence_for_signal(secondary_label, intake_packet.evidence_index),
    )
    return WorkplaceStrengthPacket(
        completeness_score=0.6,
        confidence_score=0.5,
        core_strengths=[core],
        secondary_strengths=[secondary],
        evidence_index=intake_packet.evidence_index,
    )


def _rule_creator(intake_packet: IntakePacket) -> CreatorStrengthPacketV2:
    creator_signal = _select_creator_signal(intake_packet.strength_signals)
    creator_strength = _make_strength_record(
        creator_signal,
        _select_evidence_for_signal(creator_signal, intake_packet.evidence_index),
    )
    direction = _rewrite_goal(intake_packet.career_goal[0] if intake_packet.career_goal else "career reflection")
    return CreatorStrengthPacketV2(
        completeness_score=0.55,
        confidence_score=0.45,
        creator_strengths=[creator_strength],
        content_direction_hypotheses=[
            ContentDirectionHypothesis(
                direction=direction,
                why_fit=intake_packet.strength_signals[:2] or ["existing signals point to teachable lived experience"],
                first_formats=_suggest_first_formats(direction, creator_signal),
            )
        ],
        creator_risks=[
            CreatorRiskRecord(
                risk="direction is still early",
                severity="medium",
                rationale="The current direction is coherent, but it still needs repeated output before it becomes an owned lane.",
            )
        ],
        evidence_index=intake_packet.evidence_index,
    )


def _rule_mentor_matching(
    intake_packet: IntakePacket,
    mentor_library: list[dict[str, Any]],
) -> MentorMatchingPacket:
    source_fragments = [
        *intake_packet.career_goal,
        *intake_packet.strength_signals,
        *intake_packet.current_background,
        *_flatten_evidence(intake_packet.evidence_index),
    ]
    source_text = " ".join(source_fragments).lower()
    talent_scores = infer_talent_scores(intake_packet.strength_signals, source_fragments)
    preferred_tracks = _ordered_track_preferences(talent_scores, source_text)

    primary_track = preferred_tracks[0] if preferred_tracks else _primary_track_from_ids(_select_preferred_mentor_ids(source_text))
    preferred_ids = TRACK_MENTOR_IDS.get(primary_track or "", DEFAULT_MENTOR_IDS)
    selected = [_mentor_by_id(mentor_library, mentor_id) for mentor_id in preferred_ids]
    selected = [mentor for mentor in selected if mentor is not None]
    selected = sorted(
        selected,
        key=lambda mentor: _mentor_match_sort_key(mentor, talent_scores, preferred_tracks),
    )[:3]

    mentors = [
        MatchedMentor(
            mentor_id=mentor["id"],
            mentor_name=mentor.get("name", mentor["id"]),
            matching_rationale=_mentor_rationale(mentor, intake_packet),
            grounding_signals=_mentor_grounding_signals(mentor, intake_packet),
            energy_resonance_score=round(0.78 + (index * 0.04), 2),
            atomic_actions=_mentor_actions(mentor, intake_packet),
        )
        for index, mentor in enumerate(selected)
    ]
    return MentorMatchingPacket(mentors=mentors)

    if any(token in source_text for token in ("content", "creator", "story", "media", "写作", "表达")):
        preferred = ("m_010", "m_008", "m_029")
    elif any(token in source_text for token in ("product", "software", "pm", "tech", "ai", "产品", "技术")):
        preferred = ("m_007", "m_026", "m_003")
    elif any(token in source_text for token in ("brand", "fashion", "beauty", "aesthetic", "品牌", "美学")):
        preferred = ("m_001", "m_025", "m_030")
    else:
        preferred = DEFAULT_MENTOR_IDS

    selected = [_mentor_by_id(mentor_library, mentor_id) for mentor_id in preferred]
    selected = [mentor for mentor in selected if mentor is not None][:3]
    if len(selected) < 3:
        seen = {mentor["id"] for mentor in selected}
        for mentor in mentor_library:
            mentor_id = mentor.get("id")
            if mentor_id and mentor_id not in seen:
                selected.append(mentor)
                seen.add(mentor_id)
            if len(selected) == 3:
                break

    mentors = [
        MatchedMentor(
            mentor_id=mentor["id"],
            mentor_name=mentor.get("name", mentor["id"]),
            matching_rationale=_mentor_rationale(mentor, intake_packet),
            energy_resonance_score=round(0.78 + (index * 0.04), 2),
            atomic_actions=_mentor_actions(mentor, intake_packet),
        )
        for index, mentor in enumerate(selected)
    ]
    return MentorMatchingPacket(mentors=mentors)


def _make_strength_record(label: str, evidence: str) -> StrengthRecord:
    clean_label = _signal_label_from_text(label) or "strength signal"
    clean_evidence = normalize_text(evidence) or "Grounded in interview evidence."
    return StrengthRecord(
        strength=clean_label,
        rationale=_strength_rationale(clean_label, clean_evidence),
        supporting_evidence=[clean_evidence],
    )


def _flatten_evidence(evidence_index: dict[str, list[str]]) -> list[str]:
    flattened: list[str] = []
    for values in evidence_index.values():
        flattened.extend(values)
    return [normalize_text(item) for item in flattened if normalize_text(item)]


def _extract_strength_signals(highlights: list[Any]) -> list[str]:
    labels: list[str] = []
    for item in highlights:
        title = normalize_text(item.title)
        summary = normalize_text(item.summary)
        source = " ".join(part for part in (title, summary) if part)
        if not source:
            continue
        if title.lower().startswith(GOAL_PREFIXES):
            continue
        label = _signal_label_from_text(source)
        if label and label not in labels:
            labels.append(label)
    return labels[:5]


def _condense_phrase(text: str, limit: int) -> str:
    clean = normalize_text(text).strip(".")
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


def _signal_label_from_text(text: str) -> str:
    clean = normalize_text(text)
    lowered = clean.lower()
    for tokens, label in SIGNAL_PATTERNS:
        if all(token in lowered for token in tokens):
            return label
    return _condense_phrase(clean, 44)


def _rewrite_goal(text: str) -> str:
    lowered = normalize_text(text).lower()
    if "brand" in lowered and ("beauty" in lowered or "fashion" in lowered):
        return "a long-horizon brand-building path in beauty and fashion"
    if "writing" in lowered and "product" in lowered:
        return "a path that combines product leadership with visible writing"
    if "operational" in lowered or "operator" in lowered or "operations" in lowered:
        return "a sharper operator leadership path"
    if "creator" in lowered or "content" in lowered:
        return "a creator path with real operating credibility"
    condensed = _condense_phrase(text, 64)
    article = condensed.lower()
    return condensed if article.startswith(("a ", "an ", "the ")) else f"a clearer path around {condensed}"


def _strength_rationale(label: str, evidence: str) -> str:
    lowered = label.lower()
    evidence_clause = _condense_phrase(evidence, 72).lower()
    if "launch" in lowered:
        insight = "You naturally align multiple moving pieces without losing the story of the work."
    elif "feedback" in lowered:
        insight = "You close the loop between customer signal and strategic direction."
    elif "writing" in lowered:
        insight = "People rely on you to turn complexity into language they can immediately use."
    elif "coaching" in lowered:
        insight = "You create calm and momentum for other people when the path is still ambiguous."
    elif "brand" in lowered or "aesthetic" in lowered:
        insight = "You can hold taste, signal, and strategic intent in the same frame."
    elif "systems" in lowered or "operational" in lowered or "cadence" in lowered:
        insight = "You stabilize execution by turning chaos into a repeatable operating rhythm."
    else:
        insight = "This shows up as a repeatable pattern, not a one-off win."
    return f"{insight} It shows up in moments like {evidence_clause}."


def _select_creator_signal(strength_signals: list[str]) -> str:
    for signal in strength_signals:
        lowered = signal.lower()
        if any(token in lowered for token in ("writing", "brand", "aesthetic", "story", "feedback", "teaching")):
            return signal
    return strength_signals[0] if strength_signals else "clear point of view with operational backing"


def _suggest_first_formats(direction: str, creator_signal: str) -> list[str]:
    lowered = f"{direction} {creator_signal}".lower()
    if "brand" in lowered or "beauty" in lowered or "fashion" in lowered:
        return ["brand memo", "taste teardown", "campaign note"]
    if "writing" in lowered or "teaching" in lowered or "content" in lowered:
        return ["short essay", "operator note", "teaching thread"]
    return ["operating memo", "decision note", "weekly field note"]


def _mentor_by_id(mentor_library: list[dict[str, Any]], mentor_id: str) -> dict[str, Any] | None:
    for mentor in mentor_library:
        if mentor.get("id") == mentor_id:
            return mentor
    return None


def _contains_any(text: str, tokens: tuple[str, ...]) -> bool:
    return any(token in text for token in tokens)


def _select_preferred_mentor_ids(source_text: str) -> tuple[str, str, str]:
    if _contains_any(source_text, BRAND_KEYWORDS):
        return BRAND_MENTOR_IDS
    if _contains_any(source_text, CONTENT_KEYWORDS) and not _contains_any(source_text, CONTENT_NEGATIONS):
        return CONTENT_MENTOR_IDS
    if _contains_any(source_text, PRODUCT_KEYWORDS):
        return PRODUCT_MENTOR_IDS
    return DEFAULT_MENTOR_IDS


def _ordered_track_preferences(talent_scores: dict[str, int], source_text: str) -> tuple[str, ...]:
    ordered = [
        track
        for track, _ in sorted(
            infer_track_scores(talent_scores).items(),
            key=lambda item: (-item[1], _track_order(item[0])),
        )
    ]
    fallback_track = _primary_track_from_ids(_select_preferred_mentor_ids(source_text))
    if fallback_track:
        ordered = [track for track in ordered if track != fallback_track]
        ordered.insert(0, fallback_track)
    for track in TRACK_MENTOR_IDS:
        if track not in ordered:
            ordered.append(track)
    return tuple(ordered)


def _mentor_match_sort_key(
    mentor: dict[str, Any],
    talent_scores: dict[str, int],
    preferred_tracks: tuple[str, ...],
) -> tuple[int, int, int, int, str]:
    mentor_id = mentor.get("id", "")
    mentor_talents = _mentor_primary_talents(mentor)
    overlap_total = sum(talent_scores.get(talent, 0) for talent in mentor_talents)
    overlap_count = sum(1 for talent in mentor_talents if talent_scores.get(talent, 0) > 0)
    return (
        _mentor_track_rank(mentor_id, preferred_tracks),
        _curated_mentor_rank(mentor_id, preferred_tracks),
        -overlap_total,
        -overlap_count,
        mentor_id,
    )


def _mentor_primary_talents(mentor: dict[str, Any]) -> list[str]:
    profile = mentor.get("matching_profile", {})
    primary_talents = profile.get("primary_talents", []) if isinstance(profile, dict) else []
    return [normalize_text(talent) for talent in primary_talents if normalize_text(talent)]


def _mentor_track_rank(mentor_id: str, preferred_tracks: tuple[str, ...]) -> int:
    for index, track in enumerate(preferred_tracks):
        if mentor_id in TRACK_MENTOR_IDS.get(track, ()):
            return index
    return len(preferred_tracks)


def _curated_mentor_rank(mentor_id: str, preferred_tracks: tuple[str, ...]) -> int:
    ordered_ids: list[str] = []
    for track in preferred_tracks:
        for candidate in TRACK_MENTOR_IDS.get(track, ()):
            if candidate not in ordered_ids:
                ordered_ids.append(candidate)
    for candidate in DEFAULT_MENTOR_IDS:
        if candidate not in ordered_ids:
            ordered_ids.append(candidate)
    return ordered_ids.index(mentor_id) if mentor_id in ordered_ids else len(ordered_ids)


def _primary_track_from_ids(mentor_ids: tuple[str, str, str]) -> str | None:
    for track, candidate_ids in TRACK_MENTOR_IDS.items():
        if mentor_ids == candidate_ids:
            return track
    return None


def _track_order(track: str) -> int:
    ordering = ("brand", "content", "product")
    return ordering.index(track) if track in ordering else len(ordering)


def _mentor_grounding_signals(mentor: dict[str, Any], intake_packet: IntakePacket) -> list[str]:
    signals = [normalize_text(signal) for signal in intake_packet.strength_signals if normalize_text(signal)]
    if not signals:
        return []

    mentor_talents = set(_mentor_primary_talents(mentor))
    if not mentor_talents:
        return list(dict.fromkeys(signals[:2]))

    scored_matches = sorted(
        (
            (
                -len(mentor_talents.intersection(infer_signal_talents(signal))),
                index,
                signal,
            )
            for index, signal in enumerate(signals)
            if mentor_talents.intersection(infer_signal_talents(signal))
        ),
    )
    matched = [signal for _, _, signal in scored_matches]
    grounding = matched[:2] or signals[:2]
    return list(dict.fromkeys(grounding))


def _mentor_rationale(mentor: dict[str, Any], intake_packet: IntakePacket) -> str:
    goal = _rewrite_goal(intake_packet.career_goal[0] if intake_packet.career_goal else "your current direction")
    grounding = _mentor_grounding_signals(mentor, intake_packet)
    lens = _mentor_lens_phrase(mentor.get("id", ""))
    if grounding:
        signal_text = grounding[0] if len(grounding) == 1 else f"{grounding[0]} with {grounding[1]}"
        return f"Your {signal_text} already point toward {goal}. This mentor is useful because they show how that pattern scales into {lens}."
    return f"This mentor is useful for pressure-testing {goal} against a larger operating standard."


def _mentor_actions(mentor: dict[str, Any], intake_packet: IntakePacket) -> list[str]:
    mentor_id = mentor.get("id", "")
    action_map = {
        "m_001": [
            "Draft a one-page brand world brief that defines the audience, taste, and promise you want to own.",
            "Write down the category you want people to place you in before you design the tactics.",
        ],
        "m_025": [
            "Turn one aesthetic instinct into a creative direction memo the whole team could actually build from.",
            "Name the signature taste choices you would repeat until they become recognizable.",
        ],
        "m_030": [
            "List the values your brand should refuse to compromise, then turn them into one operating rule.",
            "Audit one existing project and remove anything that weakens the long-term brand world.",
        ],
        "m_010": [
            "Publish one short note that explains the product pattern you see better than your peers.",
            "Turn your point of view into a weekly format you can keep shipping without friction.",
        ],
        "m_008": [
            "Write one piece that proves your voice can build community, not just broadcast ideas.",
            "Test a small loop where audience feedback sharpens your next piece of writing.",
        ],
        "m_029": [
            "Design one repeatable content ritual that makes your operating taste visible every week.",
            "Turn one work lesson into a teachable artifact someone else could use immediately.",
        ],
        "m_007": [
            "Write the operating memo that defines your next 90 days in one clear page.",
            "Use one live product decision this week to test your judgment in public.",
        ],
        "m_026": [
            "Write down the product principle you want people to associate with your name.",
            "Pressure-test one roadmap choice against that principle before the week ends.",
        ],
        "m_003": [
            "Name the asymmetric advantage you want to compound over the next year, then design around it.",
            "Choose one live decision where you deliberately trade speed for higher-leverage learning.",
        ],
    }
    return action_map.get(
        mentor_id,
        [
            "Write the operating memo that defines your next 90 days in one clear page.",
            "Use one live decision this week to test your point of view in public, not just in planning.",
        ],
    )


def _mentor_lens_phrase(mentor_id: str) -> str:
    lenses = {
        "m_001": "category-defining brand leadership",
        "m_025": "creative authority with commercial gravity",
        "m_030": "an enduring values-led brand system",
        "m_010": "a founder-style product and content voice",
        "m_008": "community-shaped scale with cultural taste",
        "m_029": "experience-led point-of-view building",
        "m_007": "decisive product judgment",
        "m_026": "a product philosophy people follow",
        "m_003": "operator leverage that compounds over time",
    }
    return lenses.get(mentor_id, "a higher-leverage version of your current direction")


def _select_evidence_for_signal(signal: str, evidence_index: dict[str, list[str]]) -> str:
    tokens = [token for token in signal.lower().split() if token not in {"a", "and", "into", "the", "with", "through"}]
    best_candidate = ""
    best_score = -1
    fallback = ""
    for key, values in evidence_index.items():
        for candidate in [key, *values]:
            normalized = normalize_text(candidate)
            if not normalized:
                continue
            lowered = normalized.lower()
            if not fallback and not lowered.startswith(GOAL_PREFIXES):
                fallback = normalized
            score = sum(1 for token in tokens if token in lowered)
            if score > best_score:
                best_candidate = normalized
                best_score = score
    if best_score > 0:
        return best_candidate
    return fallback or next(iter(_flatten_evidence(evidence_index)), "Grounded in interview evidence.")
