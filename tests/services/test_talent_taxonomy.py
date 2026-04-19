from __future__ import annotations

from ai_talent.services import infer_signal_talents, infer_talent_scores, infer_track_scores, load_talent_library


def test_load_talent_library_has_expected_depth() -> None:
    library = load_talent_library()

    assert len(library) >= 33
    assert library[0]["name"] == "成就"


def test_infer_signal_talents_maps_core_workflow_signals() -> None:
    assert "沟通" in infer_signal_talents("translating complexity into clear writing")
    assert "统筹" in infer_signal_talents("brand launch orchestration")


def test_infer_track_scores_prefers_brand_when_brand_signals_dominate() -> None:
    strength_signals = [
        "brand world building",
        "brand launch orchestration",
        "aesthetic intuition translated into strategy",
    ]
    texts = [
        "I want to grow into long-horizon brand building in beauty.",
        "Brand systems and aesthetic briefs are where I do my best work.",
    ]

    talent_scores = infer_talent_scores(strength_signals, texts)
    track_scores = infer_track_scores(talent_scores)

    assert track_scores["brand"] > track_scores.get("content", 0)
    assert track_scores["brand"] >= track_scores.get("product", 0)
