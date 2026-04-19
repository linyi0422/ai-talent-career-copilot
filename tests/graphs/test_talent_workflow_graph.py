from __future__ import annotations

import pytest

from ai_talent.graphs import talent_workflow
from ai_talent.graphs import create_talent_workflow_graph, run_talent_workflow


def test_talent_workflow_graph_compiles() -> None:
    graph = create_talent_workflow_graph("rule")
    assert graph is not None


def test_talent_workflow_runs_in_rule_mode(sample_profile_packet: dict) -> None:
    result = run_talent_workflow(sample_profile_packet, llm_mode="rule")

    assert result["workflow_status"] == "complete"
    assert result["provider_metadata"]["llm_mode"] == "rule"
    assert not result["provider_metadata"]["fallback_used"]
    assert result["intake_packet"]["career_goal"]
    assert result["narrative_packet_v2"]["core_narrative"]
    assert len(result["mentor_matching_packet"]["mentors"]) == 3
    assert all(mentor["grounding_signals"] for mentor in result["mentor_matching_packet"]["mentors"])


def test_rule_mentor_matching_prefers_brand_branch_when_brand_signals_exist() -> None:
    profile_packet = {
        "collection_status": "complete",
        "completeness_score": 1.0,
        "basic_info": {
            "name": "Mina",
            "current_role_or_stage": "Brand Strategy Lead",
            "location": "Shanghai",
            "career_history_summary": ["Worked across beauty launches and brand systems."],
            "goals": ["Grow from campaign execution into long-term brand building."],
            "interests": ["brand", "beauty", "community"],
        },
        "current_focus": {
            "core_question": "How do I build a coherent beauty brand world?",
            "current_stage": "growth",
            "constraints": [],
        },
        "highlight_moments": [
            {"id": "h1", "title": "Beauty launch leadership", "summary": "Led a beauty launch.", "category": "achievement", "evidence": ["beauty launch"]},
            {"id": "h2", "title": "Brand system thinking", "summary": "Built a brand system.", "category": "achievement", "evidence": ["brand system"]},
            {"id": "h3", "title": "Aesthetic intuition", "summary": "Turned taste into briefs.", "category": "leadership_expression", "evidence": ["aesthetic briefs"]},
            {"id": "h4", "title": "Community feedback", "summary": "Ran community loops.", "category": "leadership_expression", "evidence": ["community"]},
            {"id": "h5", "title": "Brand world energy", "summary": "Brand building gives me energy.", "category": "identity_anchor", "evidence": ["brand energy"]},
        ],
        "energy_observation": "EXPRESSIVE",
        "contradiction_flags": [],
        "missing_fields": [],
    }

    result = run_talent_workflow(profile_packet, llm_mode="rule")
    mentor_ids = [mentor["mentor_id"] for mentor in result["mentor_matching_packet"]["mentors"]]

    assert mentor_ids == ["m_001", "m_025", "m_030"]


def test_rule_mentor_matching_ignores_negated_creator_phrases() -> None:
    profile_packet = {
        "collection_status": "complete",
        "completeness_score": 1.0,
        "basic_info": {
            "name": "Avery",
            "current_role_or_stage": "Operations Lead",
            "location": "Singapore",
            "career_history_summary": ["Built operating cadences and execution systems."],
            "goals": ["Stay in operational leadership with a clearer execution path."],
            "interests": ["systems", "coaching"],
        },
        "current_focus": {
            "core_question": "How do I deepen operator leadership without moving into creator work?",
            "current_stage": "stability",
            "constraints": [],
        },
        "highlight_moments": [
            {"id": "h1", "title": "Operational leadership", "summary": "Built the weekly operating review.", "category": "achievement", "evidence": ["operating review"]},
            {"id": "h2", "title": "Systems execution", "summary": "Turned chaos into repeatable systems.", "category": "achievement", "evidence": ["repeatable systems"]},
            {"id": "h3", "title": "Hiring and onboarding", "summary": "Standardized hiring and onboarding.", "category": "leadership_expression", "evidence": ["hiring system"]},
            {"id": "h4", "title": "Execution risk coaching", "summary": "Caught execution risk early.", "category": "leadership_expression", "evidence": ["execution risk"]},
            {"id": "h5", "title": "Not creator work", "summary": "I do not feel much pull toward public creator work.", "category": "identity_anchor", "evidence": ["not creator work"]},
        ],
        "energy_observation": "STEADY",
        "contradiction_flags": [],
        "missing_fields": [],
    }

    result = run_talent_workflow(profile_packet, llm_mode="rule")
    mentor_ids = [mentor["mentor_id"] for mentor in result["mentor_matching_packet"]["mentors"]]

    assert mentor_ids == ["m_007", "m_026", "m_003"]


def test_rule_mentor_matching_prefers_content_pack_for_writing_signal_mix() -> None:
    profile_packet = {
        "collection_status": "complete",
        "completeness_score": 1.0,
        "basic_info": {
            "name": "Nora",
            "current_role_or_stage": "Product Writer",
            "location": "Shanghai",
            "career_history_summary": ["Built operator-facing writing systems and translated messy product shifts into clear notes."],
            "goals": ["Build a visible writing practice around product judgment and operator stories."],
            "interests": ["writing", "product", "teaching"],
        },
        "current_focus": {
            "core_question": "How do I turn product judgment into writing people actually remember?",
            "current_stage": "growth",
            "constraints": [],
        },
        "highlight_moments": [
            {"id": "h1", "title": "Internal guides", "summary": "Turned messy launches into clear internal guides.", "category": "achievement", "evidence": ["internal guides"]},
            {"id": "h2", "title": "Teaching threads", "summary": "People kept sharing my teaching threads.", "category": "achievement", "evidence": ["teaching threads"]},
            {"id": "h3", "title": "Customer feedback synthesis", "summary": "I rewrote notes based on repeated customer confusion.", "category": "leadership_expression", "evidence": ["customer feedback"]},
            {"id": "h4", "title": "Writing energy", "summary": "Writing is where my point of view feels most alive.", "category": "identity_anchor", "evidence": ["writing energy"]},
        ],
        "energy_observation": "EXPRESSIVE",
        "contradiction_flags": [],
        "missing_fields": [],
    }

    result = run_talent_workflow(profile_packet, llm_mode="rule")
    mentor_ids = [mentor["mentor_id"] for mentor in result["mentor_matching_packet"]["mentors"]]

    assert mentor_ids == ["m_010", "m_008", "m_029"]


class _EchoDeepSeekClient:
    provider_name = "deepseek"
    model_name = "deepseek-chat-test"

    def chat_json(self, _system_prompt: str, payload: dict, max_tokens: int = 2000) -> dict:
        return payload["fallback_packet_shape"]


class _FailingDeepSeekClient:
    provider_name = "deepseek"
    model_name = "deepseek-chat-test"

    def chat_json(self, _system_prompt: str, _payload: dict, max_tokens: int = 2000) -> dict:
        raise RuntimeError("provider unavailable")


def test_deepseek_workflow_records_provider_metadata(sample_profile_packet: dict, monkeypatch) -> None:
    monkeypatch.setattr(talent_workflow.DeepSeekStructuredClient, "from_env", classmethod(lambda cls: _EchoDeepSeekClient()))

    result = run_talent_workflow(sample_profile_packet, llm_mode="deepseek")

    metadata = result["provider_metadata"]
    assert result["workflow_status"] == "complete"
    assert metadata["llm_mode"] == "deepseek"
    assert metadata["provider"] == "deepseek"
    assert metadata["model"] == "deepseek-chat-test"
    assert not metadata["fallback_used"]
    assert {event["stage_id"] for event in metadata["stage_events"]} == {"intake", "narrative", "workplace", "creator", "mentor"}


def test_deepseek_workflow_fails_visible_without_fallback(sample_profile_packet: dict, monkeypatch) -> None:
    monkeypatch.setattr(talent_workflow.DeepSeekStructuredClient, "from_env", classmethod(lambda cls: _FailingDeepSeekClient()))

    with pytest.raises(RuntimeError, match="deepseek_stage_failed:intake"):
        run_talent_workflow(sample_profile_packet, llm_mode="deepseek")


def test_deepseek_workflow_can_explicitly_fallback(sample_profile_packet: dict, monkeypatch) -> None:
    monkeypatch.setattr(talent_workflow.DeepSeekStructuredClient, "from_env", classmethod(lambda cls: _FailingDeepSeekClient()))

    result = run_talent_workflow(sample_profile_packet, llm_mode="deepseek", allow_provider_fallback=True)

    metadata = result["provider_metadata"]
    assert result["workflow_status"] == "complete"
    assert metadata["fallback_used"]
    assert "intake:provider_fallback" in metadata["stage_warnings"]
