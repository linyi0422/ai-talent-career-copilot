from __future__ import annotations

from ai_talent.reporting import assemble_talent_report


def test_assemble_talent_report_merges_packets(sample_workflow_result: dict) -> None:
    report = assemble_talent_report(sample_workflow_result)

    assert report.executive_summary
    assert report.personal_narrative
    assert report.talent_dimension_tags
    assert len(report.mentor_roster) == 3
    assert all(mentor["grounding_signals"] for mentor in report.mentor_roster)
    assert len(report.shareable_summary) <= 100
    assert "This report reframed my career direction" not in report.shareable_summary
    assert report.shareable_summary
