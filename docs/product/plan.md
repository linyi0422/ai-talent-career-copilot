# AI-Talent 0-1 Official OSS Prototype Plan

## Summary

Our technical architecture goal is not to build a production platform or to imitate official examples for their own sake. The goal is to build the smallest complete prototype that follows the official LangGraph OSS design path closely enough that it proves the AI-Talent product loop now and remains upgradeable later.

The prototype must run the full chain:

`interview -> workflow packets -> report model -> poster image artifact`

The primary operator surface is **core engine + CLI**. The primary product artifact is a **shareable poster image**. We are intentionally optimizing for a founder-usable 0-1 prototype that is small, structurally correct, and not throwaway.

Acceptance for this prototype follows the product contract and engineering requirements in [docs/engineering/ai-talent-evaluation-plan.md](../engineering/ai-talent-evaluation-plan.md), summarized in [docs/engineering/acceptance.md](../engineering/acceptance.md). Poster rendering is part of the current mainline contract, while detailed visual quality remains outside the T1-T9 structural evaluation gates.

## Design Principles

- Product loop first:
  architecture must serve the smallest meaningful product closure before it serves platform concerns.
- Shape first:
  keep the official LangGraph OSS shape correct now so later expansion does not require a rewrite.
- Small but complete:
  prefer one complete path over broad but shallow coverage.
- Clean boundaries:
  separate graph runtime state, business schemas, provider access, and reporting responsibilities.
- Delay platform work:
  only introduce abstractions that directly help the 0-1 prototype work or keep the upgrade path clean.

## Non-Goals

- We are not building a production API-first service in this phase.
- We are not optimizing for immediate engineering-team handoff.
- We are not building multi-provider model routing in this phase.
- We are not building production-grade persistence or observability in this phase.
- We are not building frontend/share distribution systems in this phase.
- We are not allowing demo-only shortcuts that would force a full rewrite after the prototype works.

## Implementation Plan

### 1. Prototype Shape

- Primary entry surface is `core engine + CLI`.
- CLI is the main operator interface for this phase.
- HTTP API, multi-tenant service concerns, and production deployment contracts are deferred.
- Final prototype artifact is a **poster image** suitable for sharing.
- PDF may remain as a debug/export side output, but it is not the product-defining artifact.

### 2. Architecture Rules

- Keep LangGraph as the orchestration runtime.
- Keep business contracts in `schemas/`.
- Move runtime-only graph state out of business packet schemas.
- Use explicit `Command(...)`, `interrupt(...)`, and `Send(...)` patterns where control flow matters.
- Keep provider support DeepSeek-first for now, but isolate provider calls behind one adapter boundary.
- Use lightweight local checkpointing and local trace persistence in this phase.
- Avoid platform abstractions that only pay off at team scale.

### 3. Prototype Graph Design

`profile_interview` remains a human-in-the-loop graph:
- `bootstrap_interview`
- `plan_question`
- `await_user`
- `ingest_user_reply`
- `extract_signal`
- `merge_profile_memory`
- `route_interview`
- `finalize_profile`

Output:
- `ProfilePacket`

`talent_workflow` becomes a parent graph plus stage subgraphs:
- parent graph:
  `bootstrap_workflow -> build_intake -> dispatch_stage_subgraphs -> collect_stage_results -> finalize_workflow`
- stage subgraph template:
  `prepare_stage_input -> generate_stage_candidate -> validate_or_heal_stage -> finalize_stage_packet`

Stage outputs:
- `narrative_subgraph -> NarrativePacketV2`
- `workplace_subgraph -> WorkplaceStrengthPacket`
- `creator_subgraph -> CreatorStrengthPacketV2`
- `mentor_subgraph -> MentorMatchingPacket`

Downstream reporting is outside the orchestration graph:
- `assemble_report(workflow_result) -> AITalentReport`
- `render_poster(report_payload) -> poster image artifact`

### 4. Node I/O Rules

Global rule:
- Nodes consume typed runtime state plus runtime config.
- Nodes return partial state updates, `Command(...)`, or `Send(...)`.
- Only finalize nodes emit durable business contracts.

`profile_interview` node I/O:
- `bootstrap_interview`
  input: start request, thread metadata
  output: initialized interview runtime state
- `plan_question`
  input: current interview runtime state
  output: `pending_question`, `question_type`, `question_goal`
- `await_user`
  input: pending question payload
  output: `interrupt(...)`
- `ingest_user_reply`
  input: resumed user text
  output: normalized user turn fields
- `extract_signal`
  input: latest user turn plus bounded context
  output: `ExtractedInterviewSignal`
- `merge_profile_memory`
  input: extracted signal plus accumulated state
  output: merged highlights, profile fields, coverage, completeness
- `route_interview`
  input: merged interview state
  output: `Command(goto=plan_question|finalize_profile)`
- `finalize_profile`
  input: finalized interview state
  output: `ProfilePacket`

`talent_workflow` parent graph I/O:
- `bootstrap_workflow`
  input: `profile_packet`, optional memory fields
  output: initialized workflow runtime state
- `build_intake`
  input: `profile_packet`, optional memory fields
  output: `IntakePacket`
- `dispatch_stage_subgraphs`
  input: `IntakePacket`
  output: `Send(...)` to each stage subgraph
- `collect_stage_results`
  input: returned stage packets and warnings
  output: aggregated workflow runtime state
- `finalize_workflow`
  input: aggregated stage outputs
  output: stable workflow result payload

Stage subgraph I/O:
- `prepare_stage_input`
  input: `IntakePacket`, stage config/resources
  output: `StageRequest`
- `generate_stage_candidate`
  input: `StageRequest`
  output: stage candidate payload
- `validate_or_heal_stage`
  input: candidate payload, schema, fallback packet
  output: validated packet, fallback flag, warnings
- `finalize_stage_packet`
  input: validated packet
  output: one stable stage packet

### 5. Files And Boundaries To Create

- Keep:
  `schemas/`,
  `graphs/`,
  `reporting/`,
  `eval/`
- Split out:
  graph runtime state definitions,
  runtime config definitions,
  provider adapter,
  structured stage executor,
  trace/checkpoint interfaces
- Keep reporting separate from graph execution.
- Keep poster rendering behind a renderer boundary so the first image renderer can be replaced later without changing graph code.

### 6. What We Will Not Build In 0-1

- production API-first service surface
- multi-provider routing
- production-grade database persistence
- full platform observability stack
- share/distribution frontend
- generalized tool ecosystem beyond what the prototype needs

## Test Plan

- Acceptance baseline:
  use the evaluation document and T1-T9 tasks as the primary acceptance gate.
- Interview graph:
  pause/resume works,
  profile finalizes after sufficient signal,
  partial exit remains valid,
  low-signal routing behaves correctly.
- Workflow graph:
  intake packet builds correctly,
  each stage subgraph returns a valid packet,
  parent graph collects all stage outputs,
  fallback behavior is deterministic.
- Reporting:
  workflow result assembles into `AITalentReport`,
  poster renderer produces an image artifact from a valid report payload.
- Contract stability:
  `ProfilePacket` remains valid input to workflow,
  workflow packets remain valid input to reporting.
- Prototype acceptance:
  the code satisfies the S1/S2 contract and T1-T9 acceptance tasks from the evaluation document,
  and a founder can run the CLI end-to-end on a sample interview and get a shareable poster artifact without manual patching.

## Assumptions And Defaults

- We are optimizing for a founder-built 0-1 prototype, not a production service.
- Official LangGraph OSS architecture is the target path, but only the subset needed for the prototype is implemented now.
- DeepSeek remains the only provider in this phase.
- Local checkpointing and local trace persistence are sufficient for this phase.
- CLI is the primary operator surface in this phase.
- Poster image is the primary artifact in this phase; PDF is optional and secondary.
