from __future__ import annotations

from ai_talent.eval import load_eval_cases
from ai_talent.graphs import run_profile_interview, run_talent_workflow
from ai_talent.reporting import AITalentPdfExporter, AITalentPosterExporter, assemble_talent_report
from ai_talent.services import load_talent_library


def test_report_copy_uses_synthesized_signals(sample_workflow_result: dict) -> None:
    report = assemble_talent_report(sample_workflow_result)
    talent_names = {item["name"] for item in load_talent_library()}

    assert report.title == "AI Talent 职业信号报告"
    assert report.shareable_summary.startswith("你正在走向")
    assert not report.executive_summary.startswith("I want ")
    assert all(tag.name in talent_names for tag in report.talent_dimension_tags[:3])
    assert all(not tag.name.startswith("I ") for tag in report.talent_dimension_tags[:3])


def test_pdf_export_creates_file(tmp_path, sample_workflow_result: dict) -> None:
    report = assemble_talent_report(sample_workflow_result)
    output = tmp_path / "report.pdf"

    exporter = AITalentPdfExporter()
    created = exporter.export(report.model_dump(), str(output))

    assert created.exists()


def test_poster_export_creates_svg(tmp_path, sample_workflow_result: dict) -> None:
    report = assemble_talent_report(sample_workflow_result)
    output = tmp_path / "poster.svg"

    exporter = AITalentPosterExporter()
    created = exporter.export(report.model_dump(), str(output))

    assert created.exists()
    assert output.read_text(encoding="utf-8").startswith("<svg")


def test_poster_export_keeps_all_brand_mentors_visible(tmp_path) -> None:
    case = next(case for case in load_eval_cases("eval_cases/pipeline/full_pipeline_cases.json") if case.case_id == "full-pipeline-brand-builder")
    profile_packet = run_profile_interview(case.answers, llm_mode=case.profile_llm_mode)
    workflow_result = run_talent_workflow(profile_packet, llm_mode=case.workflow_llm_mode)
    report = assemble_talent_report(workflow_result)
    output = tmp_path / "brand_builder_poster.svg"

    AITalentPosterExporter().export(report.model_dump(), str(output))
    poster_text = output.read_text(encoding="utf-8")

    assert all(mentor["name"] in poster_text for mentor in report.mentor_roster[:3])
