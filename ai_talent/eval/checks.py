from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any
from uuid import uuid4

from ..reporting import AITalentPdfExporter, AITalentPosterExporter
from ..schemas.eval import CheckResult
from ..schemas.profile import ProfilePacket
from ..schemas.report import AITalentReport
from ..schemas.workflow import (
    CreatorStrengthPacketV2,
    IntakePacket,
    MentorMatchingPacket,
    NarrativePacketV2,
    StrengthRecord,
    WorkplaceStrengthPacket,
)


def check_t1(profile_packet: ProfilePacket) -> list[CheckResult]:
    highlights = profile_packet.highlight_moments
    empty_evidence = [moment.id for moment in highlights if not moment.evidence]
    return [
        _result("T1.highlight_count", len(highlights) >= 5, ">=5", str(len(highlights))),
        _result(
            "T1.evidence_non_empty",
            len(empty_evidence) == 0,
            "all evidence non-empty",
            f"{len(empty_evidence)} empty: {empty_evidence}",
        ),
        _result(
            "T1.energy_observation",
            bool(profile_packet.energy_observation) and profile_packet.energy_observation != "LOW_SIGNAL",
            "non-empty and != LOW_SIGNAL",
            str(profile_packet.energy_observation),
        ),
    ]


def check_t2(profile_packet: ProfilePacket) -> list[CheckResult]:
    highlights = profile_packet.highlight_moments
    incomplete = [moment.id for moment in highlights if not moment.title or not moment.summary or not moment.category]
    titles = [moment.title for moment in highlights]
    duplicates = len(titles) - len(set(titles))
    return [
        _result(
            "T2.fields_complete",
            len(incomplete) == 0,
            "all title/summary/category non-empty",
            f"{len(incomplete)} incomplete: {incomplete}",
        ),
        _result("T2.no_duplicate_highlights", duplicates == 0, "0 duplicates", f"{duplicates} duplicates"),
    ]


def check_t3(profile_packet: ProfilePacket, turn_count: int) -> list[CheckResult]:
    results = [
        _result(
            "T3.collection_status",
            profile_packet.collection_status in ("complete", "partial"),
            "complete or partial",
            profile_packet.collection_status,
        ),
        _result(
            "T3.completeness_score",
            profile_packet.completeness_score >= 0.8 or profile_packet.collection_status == "partial",
            ">=0.8 or partial",
            str(profile_packet.completeness_score),
        ),
        _result("T3.turn_count", 5 <= turn_count <= 10, "5-10", str(turn_count)),
    ]
    if turn_count > 10:
        results.append(
            _result(
                "T3.anti_too_long",
                False,
                "<=10",
                str(turn_count),
                message="turn count exceeded closure target",
            )
        )
    return results


def check_t4(intake: IntakePacket) -> list[CheckResult]:
    return [
        _result("T4.strength_signals", len(intake.strength_signals) > 0, "non-empty", str(len(intake.strength_signals))),
        _result("T4.current_background", len(intake.current_background) > 0, "non-empty", str(len(intake.current_background))),
        _result("T4.evidence_index", len(intake.evidence_index) > 0, "non-empty", str(len(intake.evidence_index))),
        _result("T4.career_goal", len(intake.career_goal) > 0, "non-empty", str(len(intake.career_goal))),
    ]


def check_t5(narrative: NarrativePacketV2) -> list[CheckResult]:
    return [
        _result("T5.core_narrative", bool(narrative.core_narrative), "non-empty", str(len(narrative.core_narrative))),
        _result("T5.narrative_themes", len(narrative.narrative_themes) > 0, "non-empty", str(len(narrative.narrative_themes))),
        _result("T5.supporting_evidence", len(narrative.supporting_evidence) > 0, "non-empty", str(len(narrative.supporting_evidence))),
    ]


def check_t6(workplace: WorkplaceStrengthPacket) -> list[CheckResult]:
    strengths = workplace.core_strengths + workplace.secondary_strengths
    results = _check_strength_list(strengths, "T6")
    results.append(
        _result(
            "T6.core_secondary_split",
            len(workplace.core_strengths) > 0 and len(workplace.secondary_strengths) > 0,
            "both non-empty",
            f"core={len(workplace.core_strengths)}, secondary={len(workplace.secondary_strengths)}",
        )
    )
    return results


def check_t7(creator: CreatorStrengthPacketV2) -> list[CheckResult]:
    results = _check_strength_list(creator.creator_strengths, "T7")
    results.append(_result("T7.creator_risks", len(creator.creator_risks) > 0, "non-empty", str(len(creator.creator_risks))))
    return results


def check_t8(report: AITalentReport, mentor_packet: MentorMatchingPacket) -> list[CheckResult]:
    return [
        _result("T8.talent_tags_count", 1 <= len(report.talent_dimension_tags) <= 7, "1-7", str(len(report.talent_dimension_tags))),
        _result("T8.mentor_roster_count", len(report.mentor_roster) == 3, "3", str(len(report.mentor_roster))),
        _result("T8.shareable_summary", bool(report.shareable_summary), "non-empty", str(len(report.shareable_summary))),
        _result(
            "T8.summary_has_mentor",
            _summary_mentions_any_mentor(report.shareable_summary, report.mentor_roster),
            "contains mentor name or display name",
            report.shareable_summary[:80],
        ),
    ]


def check_t9(
    mentor_packet: MentorMatchingPacket,
    intake: IntakePacket,
    mentors_json: list[dict[str, Any]],
    case: dict[str, Any],
) -> list[CheckResult]:
    mentors = mentor_packet.mentors
    mentor_ids = [mentor.mentor_id for mentor in mentors]
    empty_rationale = [mentor.mentor_id for mentor in mentors if not mentor.matching_rationale]
    bad_scores = [mentor.mentor_id for mentor in mentors if not (0 <= mentor.energy_resonance_score <= 1)]
    empty_actions = [mentor.mentor_id for mentor in mentors if not mentor.atomic_actions]
    empty_grounding = [mentor.mentor_id for mentor in mentors if not mentor.grounding_signals]
    archetype_lookup = {mentor["id"]: mentor for mentor in mentors_json if "id" in mentor}
    archetypes = [archetype_lookup.get(mentor_id, {}).get("business_archetype", "unknown") for mentor_id in mentor_ids]
    allowed_grounding = {_normalize_token(signal) for signal in intake.strength_signals if _normalize_token(signal)}
    invalid_grounding = [
        f"{mentor.mentor_id}:{signal}"
        for mentor in mentors
        for signal in mentor.grounding_signals
        if _normalize_token(signal) not in allowed_grounding
    ]
    missing_grounding_mentions = [
        mentor.mentor_id
        for mentor in mentors
        if mentor.grounding_signals and not _rationale_mentions_any_signal(mentor.matching_rationale, mentor.grounding_signals)
    ]

    results = [
        _result("T9.mentor_count", len(mentors) == 3, "3", str(len(mentors))),
        _result("T9.no_duplicate", len(set(mentor_ids)) == len(mentor_ids), "all unique", str(mentor_ids)),
        _result("T9.rationale_non_empty", len(empty_rationale) == 0, "all non-empty", f"{len(empty_rationale)} empty"),
        _result("T9.score_range", len(bad_scores) == 0, "all in [0,1]", f"{len(bad_scores)} out of range"),
        _result("T9.actions_non_empty", len(empty_actions) == 0, "all non-empty", f"{len(empty_actions)} empty"),
        _result("T9.archetype_diversity", len(set(archetypes)) > 1, "not all same archetype", str(archetypes)),
        _result("T9.grounding_signals_non_empty", len(empty_grounding) == 0, "all non-empty", f"{len(empty_grounding)} empty"),
        _result(
            "T9.grounding_signals_grounded",
            len(invalid_grounding) == 0,
            "all in intake.strength_signals",
            str(invalid_grounding[:6]),
        ),
        _result(
            "T9.rationale_mentions_grounding",
            len(missing_grounding_mentions) == 0,
            "each rationale mentions at least 1 grounding signal",
            str(missing_grounding_mentions),
        ),
    ]

    if case.get("expected_mentors"):
        results.append(
            _result("T9.expected_match_ordered", mentor_ids == case["expected_mentors"], str(case["expected_mentors"]), str(mentor_ids))
        )
    if case.get("anti_match_mentors"):
        violated = [mentor_id for mentor_id in case["anti_match_mentors"] if mentor_id in mentor_ids]
        results.append(
            _result("T9.anti_match", len(violated) == 0, f"none of {case['anti_match_mentors']}", str(mentor_ids))
        )
    return results


def check_t10(report: AITalentReport) -> list[CheckResult]:
    combined = _normalize_token(f"{report.executive_summary} {report.personal_narrative}")
    anchors = [
        _anchor_fragment(anchor)
        for anchor in report.direction_signals + report.workplace_strengths + report.creator_strengths
        if _anchor_fragment(anchor)
    ]
    matched_anchors = sorted({anchor for anchor in anchors if anchor in combined})
    return [
        _result("T10.executive_summary_length", 40 <= len(report.executive_summary) <= 220, "40-220 chars", str(len(report.executive_summary))),
        _result("T10.personal_narrative_length", 80 <= len(report.personal_narrative) <= 320, "80-320 chars", str(len(report.personal_narrative))),
        _result(
            "T10.direction_grounded",
            any(_anchor_fragment(signal) and _anchor_fragment(signal) in combined for signal in report.direction_signals),
            "mentions at least 1 direction signal",
            report.executive_summary[:120],
        ),
        _result(
            "T10.personalization_density",
            len(matched_anchors) >= 2,
            ">=2 distinct report anchors",
            str(matched_anchors),
        ),
    ]


def check_t11(mentor_packet: MentorMatchingPacket, mentors_json: list[dict[str, Any]]) -> list[CheckResult]:
    mentor_ids = [mentor.mentor_id for mentor in mentor_packet.mentors]
    mentor_lookup = {mentor["id"]: mentor for mentor in mentors_json if "id" in mentor}
    archetypes = [mentor_lookup.get(mentor_id, {}).get("business_archetype", "unknown") for mentor_id in mentor_ids]
    energy_models = [mentor_lookup.get(mentor_id, {}).get("energy_model", "unknown") for mentor_id in mentor_ids]
    rationale_signatures = {_normalize_token(mentor.matching_rationale) for mentor in mentor_packet.mentors if mentor.matching_rationale}
    return [
        _result("T11.archetype_diversity", len(set(archetypes)) > 1, "not all same archetype", str(archetypes)),
        _result("T11.energy_model_diversity", len(set(energy_models)) > 1, "not all same energy_model", str(energy_models)),
        _result("T11.rationale_variety", len(rationale_signatures) > 1, ">1 distinct rationale signature", str(len(rationale_signatures))),
    ]


def check_t12(report: AITalentReport) -> list[CheckResult]:
    summary = report.shareable_summary
    anchor_candidates = [_anchor_fragment(signal) for signal in report.direction_signals]
    anchor_candidates.extend(_anchor_fragment(tag.name) for tag in report.talent_dimension_tags[:3])
    anchor_candidates = [anchor for anchor in anchor_candidates if anchor]
    return [
        _result("T12.summary_non_empty", bool(summary), "non-empty", str(len(summary))),
        _result("T12.summary_has_mentor", _summary_mentions_any_mentor(summary, report.mentor_roster), "mentions at least 1 mentor", summary[:100]),
        _result("T12.summary_length", len(summary) <= 100, "<=100 chars", str(len(summary))),
        _result(
            "T12.summary_has_anchor",
            any(anchor in _normalize_token(summary) for anchor in anchor_candidates),
            "mentions a direction or talent anchor",
            summary[:100],
        ),
    ]


def check_t13(report: AITalentReport) -> list[CheckResult]:
    temp_root = Path(".tmp/eval_checks")
    temp_root.mkdir(parents=True, exist_ok=True)
    temp_path = temp_root / f"check_t13_{uuid4().hex}"
    poster_path = temp_path / "poster.svg"
    pdf_path = temp_path / "report.pdf"
    poster_exists = False
    pdf_exists = False
    poster_text = ""
    pdf_size = 0
    render_error = ""

    try:
        temp_path.mkdir(parents=True, exist_ok=True)
        AITalentPosterExporter().export(report.model_dump(), poster_path)
        AITalentPdfExporter().export(report.model_dump(), str(pdf_path))

        poster_exists = poster_path.exists()
        pdf_exists = pdf_path.exists()
        poster_text = poster_path.read_text(encoding="utf-8") if poster_exists else ""
        pdf_size = pdf_path.stat().st_size if pdf_exists else 0
    except Exception as exc:
        render_error = str(exc)
    finally:
        if temp_path.exists():
            shutil.rmtree(temp_path, ignore_errors=True)

    key_sections = ["导师阵容", "天赋信号", "下一步动作"]
    poster_has_all_sections = all(section in poster_text for section in key_sections)
    poster_has_all_mentors = all(mentor.get("name", "") in poster_text for mentor in report.mentor_roster[:3])
    quote_fragment = report.executive_summary[:40]
    summary_fragment = report.shareable_summary[:74]

    return [
        _result(
            "T13.poster_generated",
            poster_exists and poster_text.startswith("<svg"),
            "valid svg poster artifact",
            render_error or str(poster_exists),
        ),
        _result("T13.pdf_generated", pdf_exists and pdf_size > 1024, "pdf artifact > 1KB", render_error or str(pdf_size)),
        _result("T13.poster_has_sections", poster_has_all_sections, str(key_sections), render_error or poster_text[:200]),
        _result(
            "T13.poster_has_mentor_roster",
            poster_has_all_mentors,
            "all 3 mentor names in poster",
            render_error or str([mentor.get("name", "") for mentor in report.mentor_roster[:3]]),
        ),
        _result(
            "T13.poster_has_quote_and_summary",
            bool(summary_fragment) and summary_fragment in poster_text and quote_fragment in poster_text,
            "rendered summary fragment and executive quote rendered",
            render_error or poster_text[:240],
        ),
    ]


def _check_strength_list(strengths: list[StrengthRecord], prefix: str) -> list[CheckResult]:
    empty_rationale = [strength.strength for strength in strengths if not strength.rationale]
    return [
        _result(f"{prefix}.strengths_non_empty", len(strengths) > 0, "non-empty", str(len(strengths))),
        _result(f"{prefix}.rationale_non_empty", len(empty_rationale) == 0, "all rationale non-empty", f"{len(empty_rationale)} empty"),
    ]


def _normalize_token(text: str | None) -> str:
    return text.strip().casefold() if text else ""


def _rationale_mentions_any_signal(rationale: str, signals: list[str]) -> bool:
    normalized_rationale = _normalize_token(rationale)
    return any(normalized_signal and normalized_signal in normalized_rationale for normalized_signal in map(_normalize_token, signals))


def _anchor_fragment(text: str | None) -> str:
    if not text:
        return ""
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
    return _normalize_token(clean[:28].rstrip(" ,;:-"))


def _summary_mentions_any_mentor(summary: str, mentor_roster: list[dict[str, Any]]) -> bool:
    normalized_summary = _normalize_token(summary)
    for mentor in mentor_roster:
        name = mentor.get("name", "")
        display_name = _mentor_display_name(name)
        if _normalize_token(name) in normalized_summary or _normalize_token(display_name) in normalized_summary:
            return True
    return False


def _mentor_display_name(name: str) -> str:
    if "(" in name and ")" in name:
        inner = name.split("(", 1)[1].split(")", 1)[0].strip()
        if inner:
            return inner
    return name.strip()


def _result(check_id: str, passed: bool, expected: str, actual: str, *, message: str = "") -> CheckResult:
    return CheckResult(
        check_id=check_id,
        passed=passed,
        expected=expected,
        actual=actual,
        message=message,
    )
