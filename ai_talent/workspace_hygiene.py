from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


GENERATED_ROOTS = (
    ".tmp",
    "output_tmp",
    ".pytest_cache",
)
GENERATED_GLOBS = (
    "pytest-cache-files-*",
)
CLEAN_GLOBS = (
    *GENERATED_GLOBS,
    "__pycache__",
    "*.pyc",
    "*.pyo",
)
SENSITIVE_FILES = (
    "api-key",
    ".env",
)
PROTECTED_PATHS = (
    "tests/visual/baseline",
)


@dataclass(frozen=True)
class WorkspaceFinding:
    path: str
    kind: str
    exists: bool
    note: str = ""


@dataclass(frozen=True)
class CleanAction:
    path: str
    status: str
    note: str = ""


def inspect_workspace(root: str | Path = ".") -> dict[str, Any]:
    base = Path(root).resolve()
    generated = [
        finding
        for finding in (_finding_for_path(base, relative, "generated-root") for relative in GENERATED_ROOTS)
        if finding.exists
    ]
    generated.extend(_find_generated_globs(base))

    sensitive = [
        finding
        for finding in (_finding_for_path(base, relative, "sensitive-file", "must stay ignored and local only") for relative in SENSITIVE_FILES)
        if finding.exists
    ]
    protected = [
        _finding_for_path(base, relative, "protected-path", "never clean automatically")
        for relative in PROTECTED_PATHS
    ]

    return {
        "root": str(base),
        "generated": [asdict(item) for item in generated],
        "sensitive": [asdict(item) for item in sensitive],
        "protected": [asdict(item) for item in protected],
        "recommendation": _recommendation(generated, sensitive),
    }


def clean_workspace(root: str | Path = ".", *, apply: bool = False) -> dict[str, Any]:
    base = Path(root).resolve()
    candidates = _clean_candidates(base)
    actions: list[CleanAction] = []

    for candidate in candidates:
        if _is_protected(base, candidate):
            actions.append(CleanAction(_display_path(base, candidate), "skipped", "protected path"))
            continue
        if not _is_inside(base, candidate):
            actions.append(CleanAction(str(candidate), "skipped", "outside workspace"))
            continue
        if not apply:
            actions.append(CleanAction(_display_path(base, candidate), "dry-run", "would remove"))
            continue
        try:
            _remove_path(candidate)
            actions.append(CleanAction(_display_path(base, candidate), "removed"))
        except OSError as exc:
            actions.append(CleanAction(_display_path(base, candidate), "failed", str(exc)))

    return {
        "root": str(base),
        "applied": apply,
        "actions": [asdict(action) for action in actions],
    }


def _finding_for_path(base: Path, relative: str, kind: str, note: str = "") -> WorkspaceFinding:
    path = base / relative
    return WorkspaceFinding(relative, kind, path.exists(), note)


def _find_generated_globs(base: Path) -> list[WorkspaceFinding]:
    paths: list[Path] = []
    for pattern in GENERATED_GLOBS:
        for path in sorted(base.rglob(pattern)):
            if not _is_inside(base, path) or _is_protected(base, path):
                continue
            paths.append(path)
    return [WorkspaceFinding(_display_path(base, path), "generated-glob", True) for path in _dedupe_paths(paths)]


def _clean_candidates(base: Path) -> list[Path]:
    candidates: list[Path] = []
    for relative in GENERATED_ROOTS:
        path = base / relative
        if path.exists():
            candidates.append(path)
    for pattern in CLEAN_GLOBS:
        for path in sorted(base.rglob(pattern)):
            if path.exists():
                candidates.append(path)
    return _dedupe_paths(candidates)


def _dedupe_paths(paths: list[Path]) -> list[Path]:
    resolved: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        key = path.resolve()
        if any(_path_is_child_of(key, existing) for existing in seen):
            continue
        if key in seen:
            continue
        seen.add(key)
        resolved.append(path)
    return resolved


def _remove_path(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
        return
    path.unlink()


def _is_protected(base: Path, path: Path) -> bool:
    resolved = path.resolve()
    for relative in PROTECTED_PATHS:
        protected = (base / relative).resolve()
        if resolved == protected or _path_is_child_of(resolved, protected):
            return True
    return False


def _is_inside(base: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(base)
        return True
    except ValueError:
        return False


def _path_is_child_of(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _display_path(base: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(base).as_posix()
    except ValueError:
        return str(path)


def _recommendation(generated: list[WorkspaceFinding], sensitive: list[WorkspaceFinding]) -> str:
    if sensitive and generated:
        return "clean generated files, keep local secrets ignored"
    if sensitive:
        return "keep local secrets ignored"
    if generated:
        return "clean generated files before handoff"
    return "workspace is clean"
