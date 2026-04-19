# AI-Talent Agent Workspace Guide

This repo is a graph-first AI talent workflow prototype. Treat the workspace as an agent runtime: keep generated files isolated, preserve visual baselines, and verify before handoff.

## Project Map

- `ai_talent/graphs/`: interview and talent workflow graph execution.
- `ai_talent/reporting/`: report assembly, PDF export, and poster SVG export.
- `ai_talent/eval/`: T1-T13 deterministic evaluation checks.
- `ai_talent/services/talent_taxonomy.py`: canonical psychometric talent tag runtime.
- `ai_talent/visual_regression.py`: poster/PDF snapshot rendering and baseline acceptance.
- `docs/engineering/`: architecture, acceptance, and product evaluation contract.
- `docs/handoff/`: compact source-of-truth notes for fresh agent sessions.
- `docs/product/`: PRD, design direction, and prototype plan.
- `eval_cases/`: grouped eval fixtures for pipeline, mentor, interview, and DeepSeek smoke gates.
- `tests/visual/baseline/`: protected visual regression baseline assets.

## Canonical Commands

- Unit tests: `python -m pytest tests -q`
- Full pipeline eval: `python -m ai_talent eval run --cases eval_cases/pipeline/full_pipeline_cases.json --output output_tmp/full_pipeline_eval.json`
- DeepSeek smoke eval: `python -m ai_talent eval run --cases eval_cases/deepseek/deepseek_smoke_cases.json --output output_tmp/deepseek_smoke_eval.json`
- DeepSeek handoff: `docs/handoff/deepseek-session-handoff.md`
- Visual snapshots: `python -m ai_talent visual render`
- Accept visual baseline only after human review: `python -m ai_talent visual accept`
- Workspace check: `python -m ai_talent workspace doctor`
- Workspace cleanup dry run: `python -m ai_talent workspace clean`
- Workspace cleanup apply: `python -m ai_talent workspace clean --apply`

## Workspace Hygiene

- Put disposable artifacts under `.tmp/`, `output_tmp/`, or `output/`.
- Do not write ad-hoc reports, screenshots, or eval JSON files into the repo root.
- Keep root-level files limited to project entrypoints and repository metadata; put working docs under `docs/`.
- Never delete `tests/visual/baseline/` during cleanup.
- Never commit local secret files such as `.env` or `api-key`.
- Prefer `workspace clean` over manual deletion because it is allowlisted and protects visual baselines.

## Change Discipline

- Do not revert unrelated user changes.
- Keep `rule` mode deterministic as the offline baseline; `deepseek` is the user-facing mainline.
- DeepSeek provider fallback must be explicit via `--allow-provider-fallback` or `allow_provider_fallback`.
- If reporting or poster rendering changes, rerun `visual render` and inspect PNG output before accepting a baseline.
- If mentor matching changes, rerun mentor, workflow, product workflow, and full pipeline eval suites under `eval_cases/`.
