# Agent Eval Reference

This file condenses the framework from `Agent-Eval.md` into reusable guidance for the skill.

## Step 1 业务目标定义

Purpose:

- Anchor evaluation to business outcomes
- Define the user action path
- Define hard guardrails

Key rule:

- Do not substitute technical metrics for business goals

Common examples:

- conversion rate
- problem resolution rate
- customer satisfaction
- complaint rate
- unsafe content rate

## Step 2 任务树拆解

Purpose:

- Break broad scenarios into evaluable units

Canonical chain:

`场景 -> 意图 -> 任务 -> 任务成功定义`

Key rule:

- The unit of evaluation is a single task with explicit success criteria

## Step 3 评测指标体系

Purpose:

- Separate outcome judgment from diagnosis and risk control

Three layers:

- north star metrics
- diagnostic metrics
- guardrail metrics

Key rule:

- North star tells you whether results are good
- Diagnostic metrics tell you where the problem is
- Guardrails tell you what cannot regress

## Step 4 场景样本集设计

Purpose:

- Build a sample set that reflects real production conditions

Priority of sources:

- real user query
- FAQ and historical rules
- high-frequency edge cases
- high-risk scenarios

Coverage dimensions:

- task type
- difficulty
- risk level
- multi-turn vs single-turn

Key rule:

- Fake queries create fake confidence

## Step 5 打分 Rubric 设计

Purpose:

- Create a shared judging standard

Recommended dimensions:

- correctness
- relevance
- completeness
- actionability
- consistency
- safety

Key rule:

- Every dimension needs pass conditions, fail conditions, and example signals

## Step 6 离线评测流程

Purpose:

- Catch most problems before release

Three layers:

- automated checks
- human review
- LLM judge after calibration

Key rule:

- High-risk and subjective judgments cannot be delegated blindly to AI

## Step 7 线上评测体系

Purpose:

- Monitor the live system beyond one aggregate number

Four layers:

- reach layer
- process layer
- outcome layer
- negative layer

Key rule:

- Do not rely on the overall dashboard alone

## Step 8 归因闭环机制

Purpose:

- Convert evaluation results into iteration actions

Required outputs:

- version delta
- root cause
- next action
- owner and acceptance when applicable

Key rule:

- Do not end with vague statements like “the effect improved”
