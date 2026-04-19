# Visual Regression

AI-Talent now has a repo-native visual regression harness for the two golden full-pipeline cases:

- `full-pipeline-brand-builder`
- `full-pipeline-writing-operator`

The harness is intentionally split into two layers:

1. Render stable visual artifacts from fixed eval cases.
2. Accept a snapshot set into a tracked baseline directory.

This keeps the project independent from any single screenshot-diff vendor while staying ready for tools like `reg-suit`, `Argos`, or `Applitools`.

## Commands

Render the current snapshot set:

```powershell
python -m ai_talent visual render
```

Render a specific subset:

```powershell
python -m ai_talent visual render --case-id full-pipeline-brand-builder
```

Accept the latest snapshots as the new baseline:

```powershell
python -m ai_talent visual accept
```

## Output Layout

Current renders land under:

```text
.tmp/visual-regression/current/
  artifacts/
    <case_id>/
      workflow.json
      poster.svg
      report.pdf
  snapshots/
    <case_id>__poster.png
    <case_id>__report_page_1.png
    <case_id>__report_page_2.png
  manifest.json
```

Tracked baselines live under:

```text
tests/visual/baseline/
```

## Dependencies

The visual harness uses:

- `pymupdf` to rasterize PDF pages
- `resvg` as the preferred SVG-to-PNG renderer
- `cairosvg` to rasterize poster SVG files when a Cairo runtime is available
- Chrome or Edge headless screenshot fallback when Cairo is unavailable

Install them with:

```powershell
python -m pip install pymupdf resvg affine cairosvg
```

If the machine does not have a working Cairo runtime, the harness will use `resvg` first and only fall back to a local Chrome/Edge executable as a last resort.

## Recommended Tooling Layer

The repo-native harness solves the hard part: deterministic case selection and stable artifact generation.

If the team wants PR-level visual approval, the recommended next layer is:

- `reg-suit` for screenshot diff reports over `snapshots/`

That keeps AI-Talent's visual regression flow simple:

1. `python -m ai_talent visual render`
2. compare `snapshots/` against `tests/visual/baseline/`
3. review visual diffs
4. `python -m ai_talent visual accept` when the new visuals are intentional
