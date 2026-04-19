from __future__ import annotations

from ai_talent.cli import main
from ai_talent.workspace_hygiene import clean_workspace, inspect_workspace


def test_workspace_clean_preserves_visual_baseline(tmp_path) -> None:
    (tmp_path / ".tmp").mkdir()
    (tmp_path / ".tmp" / "scratch.txt").write_text("scratch", encoding="utf-8")
    baseline = tmp_path / "tests" / "visual" / "baseline"
    baseline.mkdir(parents=True)
    (baseline / "case__poster.png").write_bytes(b"baseline")

    result = clean_workspace(tmp_path, apply=True)

    assert not (tmp_path / ".tmp").exists()
    assert (baseline / "case__poster.png").exists()
    assert all(action["path"] != "tests/visual/baseline" for action in result["actions"])


def test_workspace_clean_defaults_to_dry_run(tmp_path) -> None:
    (tmp_path / "output_tmp").mkdir()
    (tmp_path / "output_tmp" / "eval.json").write_text("{}", encoding="utf-8")

    result = clean_workspace(tmp_path)

    assert (tmp_path / "output_tmp" / "eval.json").exists()
    assert result["actions"][0]["status"] == "dry-run"


def test_workspace_doctor_reports_sensitive_and_generated_files(tmp_path) -> None:
    (tmp_path / "api-key").write_text("secret", encoding="utf-8")
    (tmp_path / "pytest-cache-files-abc").mkdir()

    report = inspect_workspace(tmp_path)

    assert [item["path"] for item in report["sensitive"]] == ["api-key"]
    assert any(item["path"] == "pytest-cache-files-abc" for item in report["generated"])


def test_workspace_cli_clean_dry_run(tmp_path, monkeypatch, capsys) -> None:
    root = tmp_path.resolve()
    (root / ".tmp").mkdir()
    monkeypatch.chdir(root)

    code = main(["workspace", "clean"])
    output = capsys.readouterr().out

    assert code == 0
    assert "dry-run" in output
    assert (root / ".tmp").exists()


def test_workspace_cli_doctor_strict_fails_when_generated_present(tmp_path, monkeypatch) -> None:
    root = tmp_path.resolve()
    (root / ".tmp").mkdir()
    monkeypatch.chdir(root)

    code = main(["workspace", "doctor", "--strict"])

    assert code == 1
