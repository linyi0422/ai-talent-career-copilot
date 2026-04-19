from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

from .eval import load_eval_cases
from .graphs import run_profile_interview, run_talent_workflow
from .reporting import assemble_talent_report, export_report_pdf_from_payload, export_report_poster_from_payload
from .schemas import EvalCase, ProfilePacket

DEFAULT_VISUAL_CASE_IDS = (
    "full-pipeline-brand-builder",
    "full-pipeline-writing-operator",
)

_SNAPSHOT_CLASS_ATTRS = {
    "kicker": 'font-family="Microsoft YaHei" font-size="20px" font-weight="600" letter-spacing="4.4" fill="#FFF5F3" fill-opacity="0.86"',
    "headline": 'font-family="SimSun" font-size="90px" font-weight="700" fill="#FFF5F3"',
    "hero-secondary": 'font-family="SimSun" font-size="35px" font-weight="400" fill="#FFF5F3" fill-opacity="0.94"',
    "quote-label": 'font-family="Microsoft YaHei" font-size="16px" font-weight="700" letter-spacing="1.2" fill="#F28A2E"',
    "quote": 'font-family="SimSun" font-size="28px" font-weight="400" fill="#3B2A22"',
    "section": 'font-family="Microsoft YaHei" font-size="18px" font-weight="700" letter-spacing="1.2" fill="#F28A2E"',
    "card-kicker": 'font-family="Microsoft YaHei" font-size="14px" font-weight="700" letter-spacing="1.0" fill="#8D817A"',
    "signal-card": 'fill="#FFF8F6" stroke="#E7D8CF" stroke-width="1.6"',
    "signal-title": 'font-family="SimSun" font-size="29px" font-weight="700" fill="#151210"',
    "signal-score": 'font-family="Microsoft YaHei" font-size="22px" font-weight="700" fill="#F28A2E" text-anchor="end"',
    "signal-copy": 'font-family="Microsoft YaHei" font-size="19px" font-weight="400" fill="#564741"',
    "mentor-card": 'fill="#F6E4DF" stroke="#E7D8CF" stroke-width="1.4"',
    "mentor-name": 'font-family="SimSun" font-size="30px" font-weight="700" fill="#151210"',
    "mentor-copy": 'font-family="Microsoft YaHei" font-size="20px" font-weight="400" fill="#3B2A22"',
    "move-card": 'fill="#FFF9F7" stroke="#E7D8CF" stroke-width="1.4"',
    "move-index": 'font-family="Microsoft YaHei" font-size="18px" font-weight="700" letter-spacing="1.0" fill="#F28A2E"',
    "move-name": 'font-family="SimSun" font-size="22px" font-weight="700" fill="#151210"',
    "move-copy": 'font-family="Microsoft YaHei" font-size="19px" font-weight="400" fill="#3B2A22"',
}


def render_visual_cases(
    cases_path: Path,
    output_dir: Path,
    *,
    case_ids: list[str] | None = None,
) -> dict[str, Any]:
    selected_ids = tuple(case_ids or DEFAULT_VISUAL_CASE_IDS)
    cases = _select_cases(load_eval_cases(cases_path), selected_ids)

    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir = output_dir / "artifacts"
    snapshot_dir = output_dir / "snapshots"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    snapshot_dir.mkdir(parents=True, exist_ok=True)

    rendered_cases: list[dict[str, Any]] = []
    for case in cases:
        profile_packet = _load_profile_packet(case)
        workflow_result = run_talent_workflow(profile_packet, llm_mode=case.workflow_llm_mode)
        report = assemble_talent_report(workflow_result)
        payload = {
            "profile_packet": profile_packet.model_dump(),
            "workflow_result": workflow_result,
            "report": report.model_dump(),
        }

        case_artifact_dir = artifact_dir / case.case_id
        case_artifact_dir.mkdir(parents=True, exist_ok=True)
        workflow_path = case_artifact_dir / "workflow.json"
        poster_svg_path = case_artifact_dir / "poster.svg"
        report_pdf_path = case_artifact_dir / "report.pdf"

        workflow_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        export_report_poster_from_payload(payload, poster_svg_path)
        export_report_pdf_from_payload(payload, report_pdf_path)

        snapshot_paths = [
            _render_svg_snapshot(poster_svg_path, snapshot_dir / f"{case.case_id}__poster.png"),
            *_render_pdf_snapshots(report_pdf_path, snapshot_dir, case.case_id),
        ]
        rendered_cases.append(
            {
                "case_id": case.case_id,
                "workflow": str(workflow_path),
                "poster_svg": str(poster_svg_path),
                "report_pdf": str(report_pdf_path),
                "snapshots": [str(path) for path in snapshot_paths],
            }
        )

    manifest = {
        "cases_path": str(cases_path),
        "snapshot_dir": str(snapshot_dir),
        "artifact_dir": str(artifact_dir),
        "cases": rendered_cases,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def accept_visual_baseline(source_dir: Path, baseline_dir: Path) -> list[Path]:
    source_dir = source_dir.resolve()
    baseline_dir.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for image_path in sorted(source_dir.glob("*.png")):
        target = baseline_dir / image_path.name
        shutil.copyfile(image_path, target)
        copied.append(target)
    return copied


def _select_cases(cases: list[EvalCase], selected_ids: tuple[str, ...]) -> list[EvalCase]:
    selected_lookup = set(selected_ids)
    chosen = [case for case in cases if case.case_id in selected_lookup]
    missing = sorted(selected_lookup - {case.case_id for case in chosen})
    if missing:
        raise ValueError(f"Unknown visual case ids: {', '.join(missing)}")
    return chosen


def _load_profile_packet(case: EvalCase) -> ProfilePacket:
    if case.profile_packet is not None:
        return ProfilePacket.model_validate(case.profile_packet)
    profile_packet = run_profile_interview(case.answers, llm_mode=case.profile_llm_mode)
    return ProfilePacket.model_validate(profile_packet)


def _render_svg_snapshot(svg_path: Path, png_path: Path) -> Path:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        resvg = _import_optional_module("resvg", install_hint="python -m pip install resvg affine")
        options = resvg.usvg.Options.default()
        options.resources_dir = str(svg_path.parent.resolve())
        options.load_system_fonts()
        tree = resvg.usvg.Tree.from_str(svg_path.read_text(encoding="utf-8"), options)
        png_path.write_bytes(resvg.render(tree, transform=(1, 0, 0, 1, 0, 0)))
        if _png_has_visible_content(png_path):
            return png_path
    except Exception:
        pass

    try:
        fitz = _import_optional_module("fitz", install_hint="python -m pip install pymupdf")
        snapshot_svg = _prepare_svg_for_snapshot(svg_path.read_text(encoding="utf-8"))
        document = fitz.open(stream=snapshot_svg.encode("utf-8"), filetype="svg")
        page = document[0]
        pixmap = page.get_pixmap(alpha=False)
        pixmap.save(png_path)
        if _png_has_visible_content(png_path):
            return png_path
    except Exception:
        pass

    try:
        cairosvg = _import_optional_module("cairosvg", install_hint="python -m pip install cairosvg")
        cairosvg.svg2png(bytestring=svg_path.read_bytes(), write_to=str(png_path), output_width=1200, output_height=1600)
        if _png_has_visible_content(png_path):
            return png_path
    except Exception:
        pass

    browser = _find_headless_browser()
    if not browser:
        raise RuntimeError(
            "Unable to rasterize poster SVG. Install a working CairoSVG stack or make Chrome/Edge available for headless screenshots."
        )

    file_url = svg_path.resolve().as_uri()
    profile_dir = Path(".tmp/visual-regression/browser-profile") / uuid.uuid4().hex
    profile_dir.mkdir(parents=True, exist_ok=True)
    runtime_dir = Path(".tmp/visual-regression/browser-runtime") / uuid.uuid4().hex
    runtime_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["LOCALAPPDATA"] = str(runtime_dir.resolve())
    env["APPDATA"] = str(runtime_dir.resolve())
    env["TEMP"] = str(runtime_dir.resolve())
    env["TMP"] = str(runtime_dir.resolve())
    result_stdout = b""
    result_stderr = b""
    exit_code: int | None = None
    try:
        process = subprocess.Popen(
            [
                str(browser),
                "--headless",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-sandbox",
                "--disable-crash-reporter",
                "--disable-breakpad",
                "--disable-crashpad-for-testing",
                "--disable-features=Crashpad",
                "--no-first-run",
                "--no-default-browser-check",
                f"--user-data-dir={profile_dir}",
                "--window-size=1200,1600",
                f"--screenshot={png_path}",
                file_url,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        deadline = time.time() + 20
        while time.time() < deadline:
            if png_path.exists() and png_path.stat().st_size > 0:
                process.terminate()
                break
            if process.poll() is not None:
                break
            time.sleep(0.2)
        if process.poll() is None:
            process.kill()
        result_stdout, result_stderr = process.communicate(timeout=10)
        exit_code = process.returncode
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)
        shutil.rmtree(runtime_dir, ignore_errors=True)
    if exit_code not in (0, 1, -15, 1) and not png_path.exists():
        stderr = (result_stderr or b"").decode("utf-8", errors="ignore").strip()
        stdout = (result_stdout or b"").decode("utf-8", errors="ignore").strip()
        details = stderr or stdout or f"browser exited with code {exit_code}"
        raise RuntimeError(f"Browser SVG rasterization failed: {details}")
    if not png_path.exists() or png_path.stat().st_size == 0:
        stderr = (result_stderr or b"").decode("utf-8", errors="ignore").strip()
        stdout = (result_stdout or b"").decode("utf-8", errors="ignore").strip()
        details = stderr or stdout or "unknown browser screenshot failure"
        raise RuntimeError(f"Browser SVG rasterization failed: {details}")
    return png_path


def _render_pdf_snapshots(pdf_path: Path, snapshot_dir: Path, case_id: str) -> list[Path]:
    fitz = _import_optional_module("fitz", install_hint="python -m pip install pymupdf")
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    document = fitz.open(str(pdf_path))
    outputs: list[Path] = []
    for page_number, page in enumerate(document, start=1):
        output_path = snapshot_dir / f"{case_id}__report_page_{page_number}.png"
        pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        pixmap.save(output_path)
        outputs.append(output_path)
    return outputs


def _import_optional_module(module_name: str, *, install_hint: str) -> Any:
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"Missing optional dependency '{module_name}'. Install it with `{install_hint}` to use visual regression rendering."
        ) from exc


def _find_headless_browser() -> Path | None:
    env_override = os.environ.get("AI_TALENT_HEADLESS_BROWSER")
    candidates = [
        env_override,
        shutil.which("msedge"),
        shutil.which("chrome"),
        shutil.which("chromium"),
        shutil.which("google-chrome"),
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if path.exists():
            return path
    return None


def _prepare_svg_for_snapshot(svg_text: str) -> str:
    snapshot_svg = re.sub(r"<style>.*?</style>", "", svg_text, flags=re.S)
    snapshot_svg = snapshot_svg.replace('fill="url(#paper)"', 'fill="#FFF5F3"')
    snapshot_svg = snapshot_svg.replace('fill="url(#hero)"', 'fill="#D56F22"')

    for class_name, attrs in _SNAPSHOT_CLASS_ATTRS.items():
        snapshot_svg = re.sub(
            fr'\sclass="{re.escape(class_name)}"',
            f" {attrs}",
            snapshot_svg,
        )
    return snapshot_svg


def _png_has_visible_content(png_path: Path) -> bool:
    fitz = _import_optional_module("fitz", install_hint="python -m pip install pymupdf")
    pixmap = fitz.Pixmap(str(png_path))
    return any(pixmap.samples)
