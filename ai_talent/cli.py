from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any, Sequence

from .eval import EngineeringEvaluator, run_eval_cases
from .graphs import create_profile_interview_graph, reply_profile_interview, run_talent_workflow, start_profile_interview
from .reporting import (
    assemble_talent_report,
    export_report_pdf_from_payload,
    export_report_poster_from_payload,
    load_report_payload,
)
from .schemas import EvalResult, ProfilePacket
from .visual_regression import DEFAULT_VISUAL_CASE_IDS, accept_visual_baseline, render_visual_cases
from .workspace_hygiene import clean_workspace, inspect_workspace


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai-talent", description="AI-Talent LangGraph workflows.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    interview = subparsers.add_parser("interview", help="Profile interview workflows.")
    interview_sub = interview.add_subparsers(dest="interview_command", required=True)
    interview_demo = interview_sub.add_parser("demo", help="Run the interactive profile interview.")
    interview_demo.add_argument("--llm-mode", default="deepseek", choices=["rule", "deepseek"])
    interview_demo.add_argument("--allow-provider-fallback", action="store_true")
    interview_demo.add_argument("--output", type=Path)

    workflow = subparsers.add_parser("workflow", help="Talent workflow graph.")
    workflow_sub = workflow.add_subparsers(dest="workflow_command", required=True)
    workflow_run = workflow_sub.add_parser("run", help="Run workflow from a profile packet JSON file.")
    workflow_run.add_argument("--input", type=Path, required=True)
    workflow_run.add_argument("--output", type=Path)
    workflow_run.add_argument("--llm-mode", default="deepseek", choices=["rule", "deepseek"])
    workflow_run.add_argument("--allow-provider-fallback", action="store_true")
    workflow_run.add_argument("--memory-summary", default="")
    workflow_run.add_argument("--memory-fact", action="append", default=[])
    workflow_run.add_argument("--poster-output", type=Path)
    workflow_run.add_argument("--pdf-output", type=Path)

    eval_parser = subparsers.add_parser("eval", help="Evaluation runners.")
    eval_sub = eval_parser.add_subparsers(dest="eval_command", required=True)
    eval_run = eval_sub.add_parser("run", help="Run eval cases.")
    eval_run.add_argument("--cases", type=Path, required=True)
    eval_run.add_argument("--output", type=Path)

    report = subparsers.add_parser("report", help="Reporting utilities.")
    report_sub = report.add_subparsers(dest="report_command", required=True)
    report_pdf = report_sub.add_parser("pdf", help="Render a report JSON payload to PDF.")
    report_pdf.add_argument("--input", type=Path, required=True)
    report_pdf.add_argument("--output", type=Path, default=Path("output/report.pdf"))
    report_poster = report_sub.add_parser("poster", help="Render a report JSON payload to an SVG poster.")
    report_poster.add_argument("--input", type=Path, required=True)
    report_poster.add_argument("--output", type=Path, default=Path("output/poster.svg"))

    health = subparsers.add_parser("health", help="Deterministic health checks.")
    health_sub = health.add_subparsers(dest="health_command", required=True)
    health_profile = health_sub.add_parser("profile", help="Score a profile packet JSON file.")
    health_profile.add_argument("--input", type=Path, required=True)
    health_workflow = health_sub.add_parser("workflow", help="Score a workflow result JSON file.")
    health_workflow.add_argument("--input", type=Path, required=True)

    visual = subparsers.add_parser("visual", help="Visual regression helpers.")
    visual_sub = visual.add_subparsers(dest="visual_command", required=True)
    visual_render = visual_sub.add_parser("render", help="Render fixed visual regression cases to snapshots.")
    visual_render.add_argument("--cases", type=Path, default=Path("eval_cases/pipeline/full_pipeline_cases.json"))
    visual_render.add_argument("--case-id", action="append", dest="case_ids")
    visual_render.add_argument("--output-dir", type=Path, default=Path(".tmp/visual-regression/current"))
    visual_accept = visual_sub.add_parser("accept", help="Copy the latest snapshot set into the tracked baseline directory.")
    visual_accept.add_argument("--source-dir", type=Path, default=Path(".tmp/visual-regression/current/snapshots"))
    visual_accept.add_argument("--baseline-dir", type=Path, default=Path("tests/visual/baseline"))

    workspace = subparsers.add_parser("workspace", help="Workspace hygiene helpers.")
    workspace_sub = workspace.add_subparsers(dest="workspace_command", required=True)
    workspace_doctor = workspace_sub.add_parser("doctor", help="Inspect generated files, local secrets, and protected assets.")
    workspace_doctor.add_argument("--json", action="store_true", dest="as_json")
    workspace_doctor.add_argument("--strict", action="store_true", help="Return non-zero if generated or sensitive files are present.")
    workspace_clean = workspace_sub.add_parser("clean", help="Remove allowlisted generated workspace files.")
    workspace_clean.add_argument("--apply", action="store_true", help="Actually remove files. Without this flag, only prints a dry run.")
    workspace_clean.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args(argv)

    if args.command == "interview":
        return handle_interview_demo(args.llm_mode, args.output, args.allow_provider_fallback)
    if args.command == "workflow":
        return handle_workflow_run(
            args.input,
            args.output,
            args.llm_mode,
            args.allow_provider_fallback,
            args.memory_summary,
            args.memory_fact,
            args.poster_output,
            args.pdf_output,
        )
    if args.command == "eval":
        return handle_eval_run(args.cases, args.output)
    if args.command == "report":
        payload = load_report_payload(args.input)
        if args.report_command == "pdf":
            export_report_pdf_from_payload(payload, args.output)
            print(f"PDF written to {args.output}")
            return 0
        export_report_poster_from_payload(payload, args.output)
        print(f"Poster written to {args.output}")
        return 0
    if args.command == "health" and args.health_command == "profile":
        return handle_profile_health(args.input)
    if args.command == "health" and args.health_command == "workflow":
        return handle_workflow_health(args.input)
    if args.command == "visual" and args.visual_command == "render":
        return handle_visual_render(args.cases, args.output_dir, args.case_ids)
    if args.command == "visual" and args.visual_command == "accept":
        return handle_visual_accept(args.source_dir, args.baseline_dir)
    if args.command == "workspace" and args.workspace_command == "doctor":
        return handle_workspace_doctor(args.as_json, args.strict)
    if args.command == "workspace" and args.workspace_command == "clean":
        return handle_workspace_clean(args.apply, args.as_json)
    return 1


def handle_interview_demo(llm_mode: str, output_path: Path | None, allow_provider_fallback: bool) -> int:
    try:
        graph = create_profile_interview_graph(llm_mode, allow_provider_fallback=allow_provider_fallback)
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    thread_id = str(uuid.uuid4())
    turn = start_profile_interview(graph, thread_id)

    while turn.status == "awaiting_user":
        if turn.message:
            print(f"\nAgent: {turn.message}")
        user_input = input("You: ").strip()
        if not user_input:
            continue
        try:
            turn = reply_profile_interview(graph, thread_id, user_input)
        except (RuntimeError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if turn.profile_packet:
            break

    if not turn.profile_packet:
        print("Interview ended without a profile packet.")
        return 1

    profile_packet = ProfilePacket.model_validate(turn.profile_packet)
    payload = profile_packet.model_dump()
    if output_path:
        _write_json(output_path, payload)
        print(f"Profile packet written to {output_path}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def handle_workflow_run(
    input_path: Path,
    output_path: Path | None,
    llm_mode: str,
    allow_provider_fallback: bool,
    memory_summary: str,
    memory_facts: list[str],
    poster_output: Path | None,
    pdf_output: Path | None,
) -> int:
    profile_payload = _load_json(input_path)
    try:
        workflow_result = run_talent_workflow(
            profile_payload,
            llm_mode=llm_mode,
            allow_provider_fallback=allow_provider_fallback,
            memory_summary=memory_summary,
            memory_facts=memory_facts,
        )
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    report = assemble_talent_report(workflow_result)
    payload = {
        "profile_packet": ProfilePacket.model_validate(profile_payload).model_dump(),
        "workflow_result": workflow_result,
        "report": report.model_dump(),
    }
    if poster_output:
        export_report_poster_from_payload(payload, poster_output)
        print(f"Poster written to {poster_output}")
    if pdf_output:
        export_report_pdf_from_payload(payload, pdf_output)
        print(f"PDF written to {pdf_output}")
    if output_path:
        _write_json(output_path, payload)
        print(f"Workflow payload written to {output_path}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def handle_eval_run(cases_path: Path, output_path: Path | None) -> int:
    results = run_eval_cases(cases_path)
    exit_code = 0
    for result in results:
        status = "PASS" if result.passed else "FAIL"
        print(f"{result.case_id}: {status} ({result.score:.3f})")
        for task in result.task_results:
            task_status = "PASS" if task.passed else "FAIL"
            print(f"  {task.task_id}: {task_status}")
        if result.failures:
            print(f"  failures: {', '.join(result.failures)}")
        if not result.passed:
            exit_code = 1

    if output_path:
        serializable = [serialize_eval_result(result) for result in results]
        _write_json(output_path, serializable)
        print(f"Eval report written to {output_path}")
    return exit_code


def handle_profile_health(input_path: Path) -> int:
    payload = _load_json(input_path)
    packet = payload.get("profile_packet", payload)
    score = EngineeringEvaluator().evaluate_profile(packet)
    print(f"overall={score.overall_score:.1f}")
    print(f"schema_fidelity={score.schema_fidelity:.2f}")
    print(f"field_coverage={score.field_coverage:.2f}")
    print(f"grounding_score={score.grounding_score:.2f}")
    return 0


def handle_workflow_health(input_path: Path) -> int:
    payload = _load_json(input_path)
    workflow_result = payload.get("workflow_result", payload)
    score = EngineeringEvaluator().evaluate_workflow(workflow_result)
    print(f"overall={score.overall_score:.1f}")
    print(json.dumps(score.details, ensure_ascii=False, indent=2))
    return 0


def handle_visual_render(cases_path: Path, output_dir: Path, case_ids: list[str] | None) -> int:
    selected = case_ids or list(DEFAULT_VISUAL_CASE_IDS)
    try:
        manifest = render_visual_cases(cases_path, output_dir, case_ids=selected)
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Visual snapshots written to {manifest['snapshot_dir']}")
    print(f"Manifest written to {output_dir / 'manifest.json'}")
    return 0


def handle_visual_accept(source_dir: Path, baseline_dir: Path) -> int:
    copied = accept_visual_baseline(source_dir, baseline_dir)
    print(f"Copied {len(copied)} baseline snapshots to {baseline_dir}")
    return 0


def handle_workspace_doctor(as_json: bool, strict: bool) -> int:
    report = inspect_workspace(Path("."))
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        _print_workspace_report(report)
    if strict and (report["generated"] or report["sensitive"]):
        return 1
    return 0


def handle_workspace_clean(apply: bool, as_json: bool) -> int:
    result = clean_workspace(Path("."), apply=apply)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        mode = "apply" if apply else "dry-run"
        print(f"workspace clean ({mode})")
        for action in result["actions"]:
            note = f" - {action['note']}" if action["note"] else ""
            print(f"  {action['status']}: {action['path']}{note}")
    return 1 if any(action["status"] == "failed" for action in result["actions"]) else 0


def serialize_eval_result(result: EvalResult) -> dict[str, Any]:
    return result.model_dump(exclude={"workflow_result"})


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _print_workspace_report(report: dict[str, Any]) -> None:
    print(f"workspace root: {report['root']}")
    print(f"recommendation: {report['recommendation']}")
    for section in ("generated", "sensitive", "protected"):
        items = report[section]
        print(f"{section}: {len(items)}")
        for item in items:
            note = f" - {item['note']}" if item["note"] else ""
            state = "present" if item["exists"] else "missing"
            print(f"  {state}: {item['path']}{note}")


if __name__ == "__main__":
    sys.exit(main())
