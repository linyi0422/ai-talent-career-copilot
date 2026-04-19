# AI-Talent

AI-Talent is a graph-first LangGraph backend for turning a multi-turn profile interview into a structured talent workflow and a final talent report.

The product contract lives in [docs/ai-talent-evaluation-plan.md](docs/ai-talent-evaluation-plan.md). The codebase is organized around LangGraph execution, stable schemas, and thin services. Engineering structure is documented separately in [docs/architecture.md](docs/architecture.md).

Current prototype acceptance is summarized in [docs/acceptance.md](docs/acceptance.md). The evaluation plan is the source of truth for acceptance; poster rendering is part of the current mainline contract and is evaluated as the final display-stage output derived from `AITalentReport`.

## Main Graphs

- `profile_interview`
  - `entry -> prepare -> await_user(interrupt) -> extract -> merge -> loop/exit`
  - Produces a `ProfilePacket`
- `talent_workflow`
  - `entry -> intake -> parallel(narrative, workplace, creator, mentor_matching) -> merge`
  - Produces five workflow packets plus a final report payload

## Package Layout

```text
ai_talent/
  graphs/
    profile_interview.py
    talent_workflow.py
  schemas/
    profile.py
    workflow.py
    report.py
    eval.py
  services/
    llm.py
    mentors.py
    trace_recorder.py
    trace_store.py
  reporting/
    assembler.py
    pdf.py
  eval/
    checks.py
    health.py
    runner.py
  cli.py
```

## Install

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

## CLI

Run the interactive interview:

```powershell
python -m ai_talent interview demo --output output/profile_packet.json
```

Run the talent workflow from a saved profile packet:

```powershell
python -m ai_talent workflow run --input output/profile_packet.json --output output/workflow.json
```

Run eval cases:

```powershell
python -m ai_talent eval run --cases eval_cases/workflow_cases.json --output output/eval.json
```

Run the online DeepSeek smoke gate:

```powershell
python -m ai_talent eval run --cases eval_cases/deepseek_smoke_cases.json --output output/deepseek-smoke.json
```

Render a PDF:

```powershell
python -m ai_talent report pdf --input output/workflow.json --output output/report.pdf
```

Run deterministic health checks:

```powershell
python -m ai_talent health profile --input output/profile_packet.json
python -m ai_talent health workflow --input output/workflow.json
```

Render visual regression snapshots:

```powershell
python -m ai_talent visual render
python -m ai_talent visual accept
```

Inspect or clean generated workspace artifacts:

```powershell
python -m ai_talent workspace doctor
python -m ai_talent workspace clean
python -m ai_talent workspace clean --apply
```

## Development

Run tests:

```powershell
python -m pytest tests -q
```

## Notes

- `rule` mode is the offline baseline and test default.
- `deepseek` mode is the user-facing CLI default and reads credentials from `.env`.
- Use `.env.example` as the local DeepSeek credential template.
- Provider fallback is explicit only: pass `--allow-provider-fallback` when you want DeepSeek failures to fall back to deterministic rule packets.
- `legacy_backup/README.md` archives the pre-graph-first eval assets and docs for reference only.
- `docs/architecture.md` explains the engineering structure.
- `docs/visual-regression.md` explains the visual regression harness and baseline flow.
