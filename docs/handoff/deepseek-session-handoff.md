# DeepSeek Session Handoff

Last updated: 2026-04-19

This document is the source of truth for starting a fresh DeepSeek integration session. Use it instead of replaying the previous chat history.

## Goal

Make DeepSeek Chat the user-facing mainline for interview and talent workflow generation while keeping `rule` mode as the deterministic offline baseline.

Provider behavior must be fail-visible:

- Default path: `deepseek`.
- Offline baseline: `rule`.
- Fallback from DeepSeek to rule logic is allowed only when explicitly requested with `--allow-provider-fallback` or `allow_provider_fallback=True`.
- Provider, model, stage warnings/errors, and fallback usage must be visible in serialized workflow metadata.

## Current Workspace State

- Checkpoint before DeepSeek mainline work: commit `48be953 checkpoint: pre deepseek mainline`.
- Current branch before final handoff commit: `checkpoint-pre-deepseek-mainline-20260419`.
- Local DeepSeek WIP currently changes runtime config, graph construction, CLI flags, eval runner, provider metadata, tests, docs, and DeepSeek smoke cases.
- Active docs are grouped under `docs/engineering/`, `docs/handoff/`, `docs/product/`, and `docs/visual/`.
- Runnable eval cases are grouped under `eval_cases/pipeline/`, `eval_cases/mentor/`, `eval_cases/interview/`, and `eval_cases/deepseek/`.
- Local secrets exist as `.env` and `api-key`; they are intentionally ignored and must not be committed.
- Generated artifacts should stay under `.tmp/`, `output_tmp/`, or `output/`.
- Visual baseline at `tests/visual/baseline/` is protected and must not be cleaned automatically.

## Verified

Run on 2026-04-19:

```powershell
python -m pytest tests\graphs\test_talent_workflow_graph.py tests\eval\test_runner.py tests\test_cli.py -q
```

Result: `18 passed`.

```powershell
python -m pytest tests -q
```

Result: `44 passed`. There is a known pytest cache warning on Windows because `.pytest_cache` may be locked or permission denied; this does not indicate a test failure.

## Known Blocker

DeepSeek online smoke timed out after 180 seconds:

```powershell
python -m ai_talent eval run --cases eval_cases\deepseek\deepseek_smoke_cases.json --output output_tmp\deepseek_smoke_eval.json
```

The previous observed provider failure before normalization was schema shape drift in profile extraction, where DeepSeek returned `highlight_candidates` as strings instead of dictionaries. A payload normalizer has been added in `ai_talent/services/llm.py`, but the online smoke has not completed successfully yet.

Treat this as the first blocker for the next session.

## Next Session Protocol

1. Read `AGENTS.md` and this file only.
2. Run `python -m ai_talent workspace doctor`.
3. Run `git status --short --branch --ignored=no`.
4. Run `python -m pytest tests -q`.
5. Run the DeepSeek smoke again with enough timeout to distinguish provider latency from schema failure.
6. If the smoke hangs, add stage-level/provider-level timeout visibility before making any prompt changes.
7. If the smoke returns schema errors, patch the trust boundary normalizer narrowly for the failing field and add a regression test.
8. If the smoke passes, run the offline eval suites before claiming acceptance.

## Commands

Offline regression:

```powershell
python -m pytest tests -q
python -m ai_talent eval run --cases eval_cases\pipeline\workflow_cases.json --output output_tmp\workflow_eval.json
python -m ai_talent eval run --cases eval_cases\pipeline\full_pipeline_cases.json --output output_tmp\full_pipeline_eval.json
python -m ai_talent eval run --cases eval_cases\mentor\mentor_matching_cases.json --output output_tmp\mentor_matching_eval.json
python -m ai_talent eval run --cases eval_cases\pipeline\product_workflow_cases.json --output output_tmp\product_workflow_eval.json
```

DeepSeek smoke:

```powershell
python -m ai_talent eval run --cases eval_cases\deepseek\deepseek_smoke_cases.json --output output_tmp\deepseek_smoke_eval.json
```

Visual check if report/poster output changes:

```powershell
python -m ai_talent visual render
```

Workspace hygiene:

```powershell
python -m ai_talent workspace doctor
python -m ai_talent workspace clean
python -m ai_talent workspace clean --apply
```

## Files To Inspect First

- `ai_talent/services/llm.py`: DeepSeek client, structured stage execution, payload normalization.
- `ai_talent/graphs/talent_workflow.py`: provider metadata, stage graph behavior, serialization.
- `ai_talent/graphs/profile_interview.py`: interview graph DeepSeek/default/fallback wiring.
- `ai_talent/runtime/config.py`: runtime defaults.
- `ai_talent/runtime/state.py`: workflow state metadata.
- `ai_talent/cli.py`: CLI default mode and fallback flag.
- `ai_talent/eval/runner.py`: eval failure handling.
- `eval_cases/deepseek/deepseek_smoke_cases.json`: online smoke cases.

## Acceptance Criteria

- `deepseek` is the default user-facing mode.
- `rule` remains deterministic and passes existing offline eval suites.
- No silent provider fallback occurs by default.
- DeepSeek smoke cases complete without timeout and produce required packets.
- Workflow result includes provider metadata and stage provider events.
- Tests pass locally.
- Generated artifacts are cleaned before handoff.

## Context Boundary

Do not load legacy docs, old screenshots, or full chat history unless a specific failure requires them. The next decision is narrow: make the current DeepSeek mainline implementation pass smoke reliably without degrading the rule baseline.
