from __future__ import annotations

import json
from pathlib import Path

from ai_talent.cli import main
from ai_talent.visual_regression import (
    _png_has_visible_content,
    _prepare_svg_for_snapshot,
    accept_visual_baseline,
    render_visual_cases,
)


def test_render_visual_cases_writes_manifest(tmp_path, sample_profile_packet: dict, monkeypatch) -> None:
    cases_path = tmp_path / "visual_cases.json"
    output_dir = tmp_path / "visual"
    cases_path.write_text(
        json.dumps(
            [
                {
                    "case_id": "visual-smoke",
                    "description": "visual regression smoke",
                    "profile_packet": sample_profile_packet,
                    "required_packets": ["intake_packet"],
                    "min_overall_ratio": 0.0,
                }
            ],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    def fake_render_svg_snapshot(_svg_path, png_path):
        png_path.write_bytes(b"poster")
        return png_path

    def fake_render_pdf_snapshots(_pdf_path, snapshot_dir, case_id):
        outputs = []
        for page in (1, 2):
            output = snapshot_dir / f"{case_id}__report_page_{page}.png"
            output.write_bytes(f"page-{page}".encode())
            outputs.append(output)
        return outputs

    monkeypatch.setattr("ai_talent.visual_regression._render_svg_snapshot", fake_render_svg_snapshot)
    monkeypatch.setattr("ai_talent.visual_regression._render_pdf_snapshots", fake_render_pdf_snapshots)

    manifest = render_visual_cases(cases_path, output_dir, case_ids=["visual-smoke"])

    assert (output_dir / "manifest.json").exists()
    assert len(manifest["cases"]) == 1
    assert len(manifest["cases"][0]["snapshots"]) == 3
    assert (output_dir / "snapshots" / "visual-smoke__poster.png").exists()


def test_accept_visual_baseline_copies_pngs(tmp_path) -> None:
    source_dir = tmp_path / "current"
    baseline_dir = tmp_path / "baseline"
    source_dir.mkdir(parents=True)
    (source_dir / "case_a__poster.png").write_bytes(b"a")
    (source_dir / "case_a__report_page_1.png").write_bytes(b"b")

    copied = accept_visual_baseline(source_dir, baseline_dir)

    assert len(copied) == 2
    assert (baseline_dir / "case_a__poster.png").read_bytes() == b"a"


def test_visual_accept_cli_copies_current_snapshots(tmp_path) -> None:
    source_dir = tmp_path / "snapshots"
    baseline_dir = tmp_path / "baseline"
    source_dir.mkdir(parents=True)
    (source_dir / "case_b__poster.png").write_bytes(b"poster")

    code = main(["visual", "accept", "--source-dir", str(source_dir), "--baseline-dir", str(baseline_dir)])

    assert code == 0
    assert (baseline_dir / "case_b__poster.png").exists()


def test_prepare_svg_for_snapshot_inlines_snapshot_styles() -> None:
    svg = """
<svg xmlns="http://www.w3.org/2000/svg">
  <style>.signal-card { fill: #FFF8F6; }</style>
  <rect class="signal-card" fill="url(#hero)" />
  <text class="headline">Title</text>
</svg>
"""

    prepared = _prepare_svg_for_snapshot(svg)

    assert "<style>" not in prepared
    assert 'class="signal-card"' not in prepared
    assert 'class="headline"' not in prepared
    assert 'fill="#D56F22"' in prepared
    assert 'font-family="SimSun"' in prepared


def test_png_has_visible_content_detects_blank_outputs(monkeypatch) -> None:
    class FakePixmap:
        def __init__(self, _path: str, samples: bytes) -> None:
            self.samples = samples

    class FakeFitz:
        blank = True

        @staticmethod
        def Pixmap(_path: str):
            return FakePixmap(_path, b"\x00\x00\x00" if FakeFitz.blank else b"\x00\x10\x00")

    monkeypatch.setattr(
        "ai_talent.visual_regression._import_optional_module",
        lambda module_name, install_hint: FakeFitz,
    )

    assert not _png_has_visible_content(Path("blank.png"))
    FakeFitz.blank = False
    assert _png_has_visible_content(Path("visible.png"))
