# AI-Talent Acceptance Baseline

This document defines how the current 0-1 prototype is accepted.

The acceptance baseline comes from:

- [docs/engineering/ai-talent-evaluation-plan.md](./ai-talent-evaluation-plan.md)
- the current mainline schemas in `ai_talent/schemas/`
- the runnable eval assets in `eval_cases/`

For the current prototype, the evaluation document is the source of truth for product contract and engineering acceptance. The current mainline contract now includes poster rendering as the final display-stage output. T1-T9 remain the structural evaluation gates, and T10-T13 now serve as the product-quality gates.

## Acceptance Source Of Truth

### S1 Interview Stage

Input:
- a multi-turn `answers` sequence

Required output:
- `ProfilePacket`

Minimum acceptance:
- `collection_status` is `complete` or `partial`
- `highlight_moments` is structured and non-broken
- `basic_info` and `current_focus` remain stable structured fields
- `missing_fields` explicitly reports gaps instead of silently dropping them

### S2 Workflow Stage

Input:
- `ProfilePacket`

Required outputs:
- `intake_packet`
- `narrative_packet_v2`
- `workplace_strength_packet`
- `creator_strength_packet_v2`
- `mentor_matching_packet`
- `AITalentReport`

Minimum acceptance:
- all packet names match the current mainline contract
- report assembly uses the workflow packets above, not legacy packet names

### S3 Display Stage

Input:
- `AITalentReport`

Required output:
- `poster artifact`

Minimum acceptance:
- poster rendering uses the current mainline `AITalentReport`
- poster output is a real saved artifact that can be opened and reviewed
- poster rendering does not bypass the mainline packet and report path with legacy-only data structures

## Acceptance Gates

The prototype is evaluated in two layers:

- structural gates: `T1-T9`
- product-quality gates: `T10-T13`

- `T1`: interview gathers enough high-quality highlights
- `T2`: highlights are complete and non-duplicated
- `T3`: multi-turn interview quality is acceptable for `answers`-driven cases
- `T4`: intake packet correctly carries profile information forward
- `T5`: narrative packet contains a clear narrative plus evidence
- `T6`: workplace strength packet is structurally complete
- `T7`: creator strength packet is structurally complete
- `T8`: report is stably assembled from workflow results
- `T9`: mentor matching returns the correct ordered top-3, explicit grounding signals, usable rationale, and usable actions

For `T9`, the current mainline rule-mode acceptance is strict:
- `expected_mentors`, when present, is interpreted as the ordered top-3 mentor list
- each matched mentor must expose non-empty `grounding_signals`
- each `grounding_signal` must come from `IntakePacket.strength_signals`
- each mentor rationale must explicitly mention at least one of its own grounding signals

- `T10`: report text feels specific enough to this user rather than generic
- `T11`: the mentor roster has enough archetype and energy contrast to feel talkable
- `T12`: `shareable_summary` works as a short, screenshotable quote
- `T13`: poster and PDF artifacts render with the expected shareable sections

## Provider Mainline

DeepSeek is the user-facing mainline provider. `rule` mode remains the deterministic offline baseline and test fixture path.

DeepSeek acceptance is fail-visible:
- provider, JSON, or schema failures must be reported as errors
- fallback to `rule` packets is allowed only when explicitly enabled
- workflow results must expose provider metadata, stage warnings, stage errors, and whether fallback was used
- online DeepSeek smoke cases live in `eval_cases/deepseek/deepseek_smoke_cases.json`

## What Counts As Accepted

The current prototype is accepted when all of the following are true:

1. The S1, S2, and S3 input/output contract above is preserved.
2. The mainline eval cases run against the current schema names and current graph behavior.
3. The T1-T9 structural tasks and T10-T13 product-quality tasks pass for the intended case family.
4. The code remains runnable through the project entrypoints:
   - interview
   - workflow
   - eval
   - report
   - health
5. The current mainline path can produce a poster artifact from the report layer through project entrypoints rather than ad hoc scripts or legacy-only shortcuts.

## Practical Rule

If there is a disagreement between:
- the prototype plan
- an implementation shortcut
- a rendering detail

the evaluation document wins for acceptance.
