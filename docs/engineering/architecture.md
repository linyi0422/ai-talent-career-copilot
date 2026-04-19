# Architecture

## Goal

The repository is structured as a LangGraph application, not as a collection of agent wrapper classes.

The engineering principles are:

- graph-first orchestration
- one graph per file
- schemas isolated from execution logic
- shared services isolated from graph nodes
- reporting and evaluation kept out of graph modules

The product contract lives in `docs/engineering/ai-talent-evaluation-plan.md`. Historical assets that predate this structure are archived in `legacy_backup/`.

## Main Layers

### `ai_talent/graphs`

Owns LangGraph state machines and node orchestration.

- [profile_interview.py](../../ai_talent/graphs/profile_interview.py)
  - human-in-the-loop interview graph
  - uses `interrupt()` / `Command(resume=...)`
- [talent_workflow.py](../../ai_talent/graphs/talent_workflow.py)
  - workflow graph for intake, narrative, workplace, creator, and mentor matching

### `ai_talent/schemas`

Owns durable contracts between layers.

- `profile.py`
- `workflow.py`
- `report.py`
- `eval.py`

These models define what each graph reads and writes. Graph nodes should not invent ad hoc dict shapes outside these contracts.

### `ai_talent/services`

Owns external or shared execution helpers.

- `llm.py`
  - structured LLM client
  - rule-mode interview heuristics
  - shared workflow stage executor
- `mentors.py`
  - mentor library loading
- `trace_recorder.py`
  - sidecar trace recording
- `trace_store.py`
  - trace persistence

### `ai_talent/reporting`

Owns post-workflow assembly and rendering.

- `assembler.py`
  - builds `AITalentReport` from workflow packets
- `pdf.py`
  - renders a report payload to PDF

### `ai_talent/eval`

Owns offline evaluation and deterministic health checks.

- `checks.py`
- `runner.py`
- `health.py`

## Why This Structure

This layout keeps each concept expressed once:

- the workflow is expressed in LangGraph files
- the data model is expressed in schema files
- reusable mechanics are expressed in services

It avoids the previous duplication where both graph nodes and many `*Agent` classes represented the same stage.
