from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from ai_talent.graphs import run_talent_workflow


@pytest.fixture
def tmp_path() -> Path:
    path = Path(".tmp/pytest") / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture
def sample_profile_packet() -> dict:
    return {
        "collection_status": "complete",
        "completeness_score": 1.0,
        "basic_info": {
            "name": "Taylor",
            "current_role_or_stage": "Product Manager",
            "location": "Singapore",
            "career_history_summary": ["Moved from operations into product."],
            "goals": ["Find a clearer product and content direction."],
            "interests": ["career design", "writing"],
        },
        "current_focus": {
            "core_question": "How should I combine product work with visible writing?",
            "current_stage": "transition",
            "constraints": ["limited time"],
        },
        "highlight_moments": [
            {
                "id": "h1",
                "title": "Led product launch",
                "summary": "I led a cross-functional launch and aligned engineering, design, and GTM.",
                "category": "achievement",
                "evidence": ["Cross-functional launch"],
            },
            {
                "id": "h2",
                "title": "Rebuilt onboarding",
                "summary": "I rebuilt onboarding after customer interviews and improved activation.",
                "category": "achievement",
                "evidence": ["Onboarding rebuild"],
            },
            {
                "id": "h3",
                "title": "Wrote internal guides",
                "summary": "I wrote internal guides that other teams reused.",
                "category": "leadership_expression",
                "evidence": ["Internal guides"],
            },
            {
                "id": "h4",
                "title": "Coached teammates",
                "summary": "I coached teammates through ambiguous projects and kept momentum high.",
                "category": "leadership_expression",
                "evidence": ["Coaching"],
            },
            {
                "id": "h5",
                "title": "Energized by writing",
                "summary": "I enjoy turning messy experience into writing people can act on.",
                "category": "identity_anchor",
                "evidence": ["Writing signal"],
            },
        ],
        "energy_observation": "EXPRESSIVE",
        "contradiction_flags": [],
        "missing_fields": [],
    }


@pytest.fixture
def sample_workflow_result(sample_profile_packet: dict) -> dict:
    return run_talent_workflow(sample_profile_packet, llm_mode="rule")
