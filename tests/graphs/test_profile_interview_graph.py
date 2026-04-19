from __future__ import annotations

import uuid

from ai_talent.graphs import (
    create_profile_interview_graph,
    reply_profile_interview,
    run_profile_interview,
    start_profile_interview,
)
from ai_talent.schemas import ProfilePacket


def test_start_profile_interview_returns_first_question() -> None:
    graph = create_profile_interview_graph("rule")
    turn = start_profile_interview(graph, str(uuid.uuid4()))

    assert turn.status == "awaiting_user"
    assert turn.message


def test_run_profile_interview_returns_partial_profile_when_answers_end() -> None:
    packet = run_profile_interview(
        [
            "I want clarity on my next career move.",
            "I led a product launch that aligned several teams.",
            "I wrote internal guides that other people reused.",
        ],
        llm_mode="rule",
    )

    assert packet is not None
    assert packet.collection_status == "partial"
    assert len(packet.highlight_moments) == 3
    assert packet.current_focus.core_question


def test_profile_interview_completes_after_five_signals() -> None:
    graph = create_profile_interview_graph("rule")
    thread_id = str(uuid.uuid4())
    turn = start_profile_interview(graph, thread_id)

    for answer in [
        "I want clarity on how to combine product work with writing.",
        "I led a cross-functional product launch.",
        "I rebuilt onboarding after customer interviews.",
        "I wrote internal guides that several teams reused.",
        "I coached teammates through ambiguous projects.",
    ]:
        turn = reply_profile_interview(graph, thread_id, answer)

    assert turn.status == "completed"
    packet = ProfilePacket.model_validate(turn.profile_packet)
    assert packet.collection_status == "complete"
    assert len(packet.highlight_moments) >= 5
