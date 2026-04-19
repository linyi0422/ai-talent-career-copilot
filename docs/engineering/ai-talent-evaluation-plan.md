# AI-Talent Product Contract And Evaluation Definition

## Product Goal

AI-Talent turns a multi-turn career interview into a structured, reusable, and shareable result:

1. collect the user's career story into a `ProfilePacket`
2. derive 5 workflow packets from the `ProfilePacket`
3. assemble those packets into an `AITalentReport`
4. render a shareable poster artifact from the `AITalentReport`

This document defines product I/O, evaluation rules, and eval-case structure for the current mainline. It does not define implementation details or internal code structure.

## Mainline Input And Output

### S1 Interview Stage

Input:
- a multi-turn `answers` sequence

Output:
- `ProfilePacket`

Minimum contract:
- `collection_status` is `complete` or `partial`
- `highlight_moments` is a stable structured list
- `basic_info` and `current_focus` remain stable structured fields
- `missing_fields` explicitly reports gaps

### S2 Workflow Stage

Input:
- `ProfilePacket`

Outputs:
- `intake_packet`
- `narrative_packet_v2`
- `workplace_strength_packet`
- `creator_strength_packet_v2`
- `mentor_matching_packet`
- `AITalentReport`

### S3 Display Stage

Input:
- `AITalentReport`

Output:
- poster artifact

Minimum contract:
- poster rendering must use the current mainline `AITalentReport`
- poster output must be a saved artifact that can be opened and reviewed
- poster rendering must not bypass the mainline packet path with legacy-only data structures

## Evaluation Tasks

Current mainline offline evaluation uses `T1-T13` across two layers.

Structural gates:

- `T1`: interview gathers enough high-quality highlights
- `T2`: highlights are structurally complete and non-duplicated
- `T3`: multi-turn interview closes at acceptable quality for `answers`-driven cases
- `T4`: intake packet correctly carries profile information forward
- `T5`: narrative packet contains a clear narrative plus evidence
- `T6`: workplace strength packet is structurally complete
- `T7`: creator strength packet is structurally complete
- `T8`: workflow results assemble stably into `AITalentReport`
- `T9`: mentor matching returns the correct ordered top-3, explicit grounding, and usable actions

Product-quality gates:

- `T10`: report text carries enough user-specific resonance to avoid feeling template-like
- `T11`: the mentor roster has enough contrast to feel talkable and interesting
- `T12`: `shareable_summary` works as a short, screenshotable quote
- `T13`: poster and PDF artifacts render as shareable outputs with the expected sections

Notes:
- `T3` only applies to `answers`-driven cases
- `profile_packet`-driven cases do not evaluate interview turn count

## Provider Contract

DeepSeek is the user-facing mainline provider. `rule` mode remains the deterministic offline baseline used by local tests and exact-match mentor regression.

Provider behavior:
- DeepSeek failures must be visible as provider, JSON, or schema errors
- fallback to `rule` packets is allowed only when explicitly enabled
- workflow results expose provider metadata, stage warnings, stage errors, and fallback status
- online DeepSeek smoke cases verify mainline availability without replacing offline rule regression

## T9 Strict Rule-Mode Contract

For the current strict `T9` gate in `rule` mode:

- `expected_mentors`, when present, means the ordered top-3 mentor list
- every matched mentor must expose non-empty `grounding_signals`
- every `grounding_signal` must come from `IntakePacket.strength_signals`
- every `matching_rationale` must explicitly mention at least one of that mentor's own grounding signals
- `anti_match_mentors`, when present, is a hard negative list and must not appear in output

## T10-T13 Product-Quality Contract

For the current mainline automatic product-quality layer:

- `T10` checks whether the final report text stays grounded to direction and strength anchors instead of reading like a generic template
- `T11` checks whether the final mentor roster shows enough archetype and energy-model contrast to create real discussion value
- `T12` checks whether `shareable_summary` is short, mentor-linked, and anchored enough to work as a screenshotable line
- `T13` checks whether poster and PDF artifacts render successfully and contain the expected shareable sections

## Engineering Acceptance Supplement

For the current 0-1 prototype, engineering acceptance is still anchored to this document.

In addition to `T1-T9`, the current mainline must preserve:

- a runnable `ProfilePacket -> workflow packets -> AITalentReport -> poster artifact` chain
- poster generation through project entrypoints rather than ad hoc scripts
- poster as a current mainline artifact rather than a demo-only side output

Current poster engineering acceptance checks:
- stable rendering from the current `AITalentReport`
- real file output on disk
- no breakage of the report assembly contract

Poster visual quality, shareability, and aesthetic strength remain higher-level product-quality concerns outside the structural `T1-T9` gate.

## Eval Case Contract

Every case must provide exactly one start mode:

- `answers`
- `profile_packet`

Current mainline case fields:
- `case_id`
- `description`
- `answers`
- `profile_packet`
- `profile_llm_mode`
- `workflow_llm_mode`
- `allow_provider_fallback`
- `min_overall_ratio`
- `required_packets`
- `required_markers`
- `expected_mentors`
- `anti_match_mentors`

Allowed `required_packets`:
- `intake_packet`
- `narrative_packet_v2`
- `workplace_strength_packet`
- `creator_strength_packet_v2`
- `mentor_matching_packet`

## Mainline Case Families

The current `eval_cases/` directory keeps these mainline assets:

- `pipeline/workflow_cases.json`
  - answers-driven happy-path workflow cases
- `pipeline/product_workflow_cases.json`
  - profile-packet-driven workflow-only cases
- `mentor/mentor_matching_cases.json`
  - mentor-matching-specific cases
- `interview/multi_turn_drift_cases.json`
  - multi-turn interview drift, conflict, and distractor cases
- `pipeline/full_pipeline_cases.json`
  - end-to-end smoke cases from answers to report-ready workflow output
- `deepseek/deepseek_smoke_cases.json`
  - online DeepSeek mainline smoke cases; require `DEEPSEEK_API_KEY`

## Trusted Sources

The current mainline sources of truth are:

- product contract: this document
- engineering structure: `docs/engineering/architecture.md`
- runnable eval assets: `eval_cases/`
- acceptance summary: `docs/engineering/acceptance.md`
- historical backup: `legacy_backup/`
