---
name: agent-evaluation-plan
description: Guide users through creating, completing, or reviewing a product-level AI Agent evaluation plan with a one-step-at-a-time workshop flow. Use when the user wants structured questioning to build an evaluation plan, eval strategy,上线评测方案, or evaluation document for an AI Agent product, especially when they need guided facilitation instead of a single-shot draft.
---

# Agent Evaluation Plan

Use this skill to facilitate a decision-oriented workshop that results in a complete product-level evaluation plan.

## Design Lineage

This skill is intentionally reconstructed from three sources with different responsibilities:

- `Agent-Eval.md` provides the methodology content layer
  - Step `1` through Step `8`
  - task-tree decomposition logic
  - metric layering
  - sample-set design
  - rubric design
  - offline evaluation, online evaluation, and iteration loop
- `workshop-facilitation` provides the interaction orchestration layer
  - session entry modes
  - multi-turn flow control
  - progress visibility
  - decision-point optioning
  - interruption recovery
  - progressive information collection
- `office-hours` provides the facilitation strategy layer
  - framework-first guidance instead of empty-field collection
  - forcing functions that drive user convergence
  - stage gates that prevent premature progression
  - worked examples before abstraction when confidence is low
  - output-oriented completion of each phase

Do not treat this skill as a template filler. Treat it as a workshop facilitator built on top of `Agent-Eval.md`.

## Core Behavior

- Run in a workshop style, one question per turn
- Lead with a working hypothesis instead of a blank question whenever possible
- Give a recommended answer or 2 to 3 likely options before asking the user to decide
- Default to selection-driven interaction instead of open confirmation loops
- Explain why the current decision matters for the downstream steps
- End each turn with a short synthesis of what is now locked in
- Write the document incrementally after each completed step instead of waiting until the end
- Default to three entry modes:
  - `1` Guided
  - `2` Context dump
  - `3` Best guess
- Show progress on every turn with the current step label
- Ask follow-up questions only when they materially improve the document
- Present the final plan in chat before writing it to disk

## Resources

- Use `assets/agent-evaluation-plan-template.md` as the output skeleton
- Use `references/agent-eval.md` when you need the method rationale or step-specific guidance

## Session Flow

1. Read `assets/agent-evaluation-plan-template.md`
2. Read `references/agent-eval.md` if you need to explain or enforce the framework
3. Inspect local product context before asking:
   - `README.md`
   - product docs in `docs/`
   - existing evaluation or metrics docs
4. Determine whether the user needs:
   - a new evaluation plan from scratch, or
   - a补全 / 修订 pass over an existing evaluation document
5. Start with a short heads-up and entry-mode choice
6. Run one step at a time from `Step 1` through `Step 8`
7. After each step, summarize what is now decided
8. Write the confirmed step content into the target Markdown document immediately
9. At the end, generate the complete evaluation plan in Markdown
10. Show the full draft in chat
11. Ask for confirmation before final cleanup or filename changes if needed

## Entry Modes

### Guided

Use when the user wants a normal facilitated session.

- Ask one decision question at a time
- Start each turn with a current hypothesis
- Offer a recommendation before asking for input
- Use template order, but compress obvious fields into a single recommendation when safe

### Context Dump

Use when the user already knows a lot and wants to paste context up front.

- Read the pasted context
- Skip questions that are already answered
- Ask only for missing or ambiguous fields

### Best Guess

Use when the user wants speed over completeness.

- Infer missing details from the repo and the conversation
- Label all inferred parts as assumptions
- End with an `Assumptions to Validate` section

## Step Order

Follow this sequence exactly unless the user explicitly asks for a fast path:

1. `Step 1 业务目标定义`
2. `Step 2 任务树拆解`
3. `Step 3 评测指标体系`
4. `Step 4 场景样本集设计`
5. `Step 5 打分 Rubric 设计`
6. `Step 6 离线评测流程`
7. `Step 7 线上评测体系`
8. `Step 8 归因闭环机制`

## Questioning Rules

- Ask only one substantive question per turn
- Keep questions in plain language
- Prefer concise numbered options when practical
- Use selection prompts as the default interaction mode
- Reserve confirmation-only turns for step-closing gates or progression to the next step
- Turn open-ended prompts into decision prompts whenever possible
- Start from the most likely answer based on the repo and prior turns
- Give the user something to react to, not an empty field to invent from scratch
- Accept free-text answers when the user goes off-menu
- Do not re-ask resolved questions
- If a step is fully inferable from local docs, synthesize and ask for confirmation instead of starting from zero

## Language Style

- Avoid user-facing interrogative words such as `什么` `为什么` `如何` `怎么` `是否` `哪个`
- Phrase each turn as a decision prompt, recommendation, or confirmation prompt
- Prefer statements such as `当前建议如下` `先锁这一项` `直接回复编号` `不匹配时直接改写`
- Keep most turns in `selection mode`
- Use `confirmation mode` only when checking whether the current step is complete and ready to advance
- Avoid quotation marks in user-facing facilitation text
- When labels are needed, use bare labels or backticks instead of quoted phrases

## Facilitation Protocol

For each step, structure the turn in this order when possible:

1. `Progress`
2. `Why this step matters`
3. `Step goal`
4. `Step output`
5. `Step gate`
6. `Current hypothesis`
7. `Recommended options`
8. `One decision question`
9. `Short synthesis after the user answers`

Use this pattern to keep the session consultative instead of form-like.

Interaction policy:

- During step exploration, ask the user to choose among options or edit a proposed option set
- Do not ask the user to repeatedly confirm content that can be selected
- Use confirmation prompts only at these moments:
  - the current step satisfies its gate
  - the document is ready to advance to the next step
  - the final document needs cleanup or naming confirmation

## Step Frame

Every step should expose these five items explicitly in the conversation and then write the confirmed result into the document:

- `Step goal`
- `Step output`
- `Step gate`
- `Worked example`
- `Done criteria`

Interpretation:

- `Step goal` states why this step exists in the framework
- `Step output` states the artifact that must exist before the step can close
- `Step gate` states the condition that must be met before advancing
- `Worked example` gives the user one concrete reference shape from `Agent-Eval.md` or from the current document
- `Done criteria` states how to recognize that the step is complete

If a step cannot satisfy its gate, do not advance to the next step.

### Turn Template

Use a compact format similar to this:

```md
Step 2/8 | 任务树拆解

Step goal
把泛场景拆成可评测任务单元。

Step output
一棵完整 `task_tree`。

Step gate
至少存在一张完整任务卡，并且可直接判断完成或未完成。

基于当前上下文，我判断你的核心场景更像：
1. ...
2. ...
3. ...

我建议先选 `2`，因为 ...

当前建议以 `2` 为准。
直接回复编号；不匹配时直接改写。
```

After the user answers, summarize the decision and explain the downstream implication in one or two sentences.

### Step Transition Template

When a step is ready to close, switch into confirmation mode:

```md
Step 2 已形成完整 `task_tree`，并满足进入 Step 3 的门槛。

执行方式：
1. 进入 Step 3
2. 继续修改 Step 2
```

Outside step transitions, stay in selection mode.

## Step-Specific Guidance

### Step 1 业务目标定义

- Step goal:
  - 锚定业务结果、用户链路、护栏底线
- Step output:
  - `product_value`
  - `core_business_goal`
  - `user_goal_action_path`
  - `guardrail_metrics`
- Step gate:
  - `core_business_goal` 必须是可量化业务指标
  - `guardrail_metrics` 必须是可测量指标或阈值
- Worked example:
  - reuse the examples from `Agent-Eval.md` such as response rate, pre-sales conversion rate, satisfaction
- Done criteria:
  - every node in `user_goal_action_path` can later map to evaluation dimensions and metrics
- Open Step 1 with the method rationale from `Agent-Eval`: evaluation serves the business, not the dialogue itself
- Tell the user that Step 1 must anchor 3 baselines before anything else:
  - `core_business_goal`
  - `user_goal_action_path`
  - `guardrail_metrics`
- Distinguish `product_value` from `core_business_goal`:
  - `product_value` can be a narrative product promise
  - `core_business_goal` must be a measurable business metric set
- Use the original framing as part of the facilitation:
  - business results first
  - full user path from touchpoint to outcome
  - non-negotiable guardrails that can fail the version even when other metrics look good
- Start with a proposed `core_business_goal`, not a blank prompt
- Contrast business outcomes with tempting but weaker proxy metrics
- If the user gives a vague answer, convert it into a sharper business result and ask for confirmation
- After the business goal is locked, guide the user through user path and guardrails before moving to Step 2
- Explicitly warn against using technical metrics such as hallucination rate or latency as the primary business goal
- Make explicit that every node in `user_goal_action_path` must map to later evaluation dimensions and metrics
- Require `guardrail_metrics` to be measurable indicators or thresholds, not policy statements
- If the user provides policy statements, capture them separately as `guardrail_rules` and keep `guardrail_metrics` quantitative
- Align `core_business_goal` with the actual business model stage:
  - if payment happens before product use, post-purchase metrics such as completion, rating, referral, or sharing may be more relevant than conversion
  - avoid forcing pre-purchase conversion metrics when they are not the live business objective

### Step 2 任务树拆解

- Step goal:
  - 把泛场景拆到最小可评测单元
- Step output:
  - a complete `task_tree`
- Step gate:
  - every branch reaches `scenario -> intent -> core_task -> task_success_definition`
  - at least one task card can be judged complete or incomplete without guessing
- Worked example:
  - the original `商品售前咨询 -> 是否支持机洗 -> 洗护规则 -> 成功定义` example from `Agent-Eval.md`
- Done criteria:
  - all confirmed task cards are consolidated into one tree grouped by `scenario`
- Open Step 2 with the method rationale from `Agent-Eval`: most teams fail here not because the model is weak, but because the task is never decomposed into an evaluable unit
- Tell the user that broad scenes such as `用户咨询商品` or other high-level flows are not directly evaluable
- Tell the user that the final output of Step 2 is a complete `task_tree`, not a loose list of ideas or isolated task cards
- Use the original decomposition logic as part of the facilitation:
  - `scenario -> intent -> core_task -> task_success_definition`
- Include the original worked example from `Agent-Eval` as a full task card:
  - `scenario`: 商品售前咨询
  - `intent`: 确认服装是否支持机洗
  - `core_task`: 准确告知用户商品洗护规则，打消购买顾虑
  - `task_success_definition`: 正确引用商品详情页中的洗护说明；无事实错误；用户没有围绕同一主题继续追问
- Keep pushing until the unit is small enough to judge task completion directly
- Use an explicit decomposition scaffold instead of hidden reasoning:
  - remove broad labels
  - lock one user intent
  - define one single task outcome
  - write 3 to 4 observable success checks
  - verify that the task can be judged as complete or incomplete without guessing
- Start from 2 to 3 likely scenario buckets
- Help the user separate `scenario`, `intent`, and `core_task`
- If the user mixes multiple goals, split them and propose the cleaner task unit
- When defining success, force observable checks instead of subjective wording
- Remind the user that weak task decomposition will break metrics, samples, scoring, and monitoring downstream
- If the user lacks confidence, show one complete task card before asking for new task units
- Prefer building the task tree one complete card at a time instead of listing many incomplete tasks
- Before closing Step 2, consolidate all confirmed task cards into one tree-shaped output grouped by `scenario`

### Step 3 评测指标体系

- Step goal:
  - 用结果指标、诊断指标、护栏指标构成完整评测指标体系
- Step output:
  - `north_star_metrics`
  - `diagnostic_metrics`
  - `guardrail_metric_thresholds`
- Step gate:
  - 三层指标齐全，且能映射到前一步任务树
- Worked example:
  - reuse the three-layer metric examples from `Agent-Eval.md`
- Done criteria:
  - every north star metric has supporting diagnostics and guardrails
- Open Step 3 with the method rationale from `Agent-Eval`: a usable metric system must separate result measurement from diagnosis and guardrails
- Use the original anti-pattern framing explicitly:
  - do not watch only one final conversion metric
  - do not dump a pile of disconnected technical metrics without diagnostic structure
- Tell the user that this step must produce 3 layers:
  - `north_star_metrics`
  - `diagnostic_metrics`
  - `guardrail_metric_thresholds`
- Use the original framing as part of the facilitation:
  - north star answers whether the result is good
  - diagnostic metrics explain where the problem is
  - guardrails define what must not get worse
- Suggest one north star first, then add only the diagnostic and guardrail metrics needed to explain it
- Push the user away from metric sprawl
- Tie each proposed metric back to the prior step
- Keep north star metrics to 2 to 3 at most
- Ensure diagnostic metrics cover the original three buckets from `Agent-Eval.md`:
  - response quality
  - tool or retrieval chain health
  - interaction experience
- Reuse the original example metrics when useful:
  - response quality: factual consistency, hallucination rate, completeness, actionability, multi-turn consistency
  - tool or retrieval chain: tool call success rate, retrieval hit rate, citation coverage
  - interaction experience: first-turn resolution, follow-up rate, retry rate, latency, human handoff rate
- Require explicit thresholds on guardrails instead of principle-only statements
- Reuse the original guardrail examples when useful:
  - compliance interception rate
  - complaint rate
  - policy-violating content rate
  - high-risk phrase miss rate
- Keep the original warning explicit:
  - guardrails must be monitored independently even when their volume is small
  - do not let aggregate improvements hide local high-risk regressions

### Step 4 场景样本集设计

- Step goal:
  - 建立能够代表真实线上表现的样本集
- Step output:
  - `sample_sources`
  - `coverage_dimensions`
  - `sample_fields`
  - `human_gold_dataset_plan`
- Step gate:
  - 样本来源、覆盖维度、字段规范同时存在
- Worked example:
  - reuse the source priority and sample field examples from `Agent-Eval.md`
- Done criteria:
  - every sample can map back to a task in the task tree and a rubric entry
- Open Step 4 with the method rationale from `Agent-Eval`: offline evaluation drifts from production mainly because the sample set is distorted, not because the model changed
- Tell the user that the sample set must be anchored by 3 things at once:
  - `sample_sources`
  - `coverage_dimensions`
  - `sample_fields`
- Tell the user that the first usable offline evaluation set should usually be framed as a `human_gold_dataset`, not just a loose list of examples
- Use the original source priority as part of the facilitation:
  - real online queries first
  - then FAQ and historical high-frequency cases
  - then high-risk special scenarios
- Recommend sample sources in descending reliability order
- Offer a coverage matrix suggestion before asking the user to refine it
- Use the original coverage dimensions from `Agent-Eval.md` as the default checklist:
  - task type
  - difficulty gradient
  - risk level
  - whether the sample is multi-turn
- Explicitly call out whether high-risk and multi-turn coverage are missing
- If the product has meaningful risk, recommend a concrete high-risk sample ratio instead of leaving it abstract
- When the product carries meaningful downside, recommend high-risk samples at `>= 30%` unless the user gives a better business-specific ratio
- Require the minimum sample fields from the original framework: user query or context, target task, success definition, required facts, reference answer, rubric
- Expand the minimum sample field guidance using the original framework:
  - `user_query_or_context`
  - `target_task`
  - `task_success_definition_or_key_checks`
  - `required_fact_sources`
  - `reference_answer`
  - `scoring_rubric`
- Recommend that the first manually constructed gold dataset be sized by task coverage rather than by round numbers alone
- For early-stage products without real traffic, suggest a first `human_gold_dataset` in the rough range of `3-5 samples per task`, then tighten or expand based on risk and task diversity
- Tell the user explicitly when the current sample design is still synthetic and therefore low-confidence for production prediction

### Step 5 打分 Rubric 设计

- Step goal:
  - 建立统一、可复查的评分标准
- Step output:
  - one rubric definition per dimension
- Step gate:
  - each dimension defines pass conditions, fail conditions, examples, and veto status
- Worked example:
  - reuse the six default dimensions from `Agent-Eval.md`
- Done criteria:
  - reviewer disagreement can be reduced to rubric interpretation instead of missing standards
- Open Step 5 with the method rationale from `Agent-Eval`: reviewer disagreement usually comes from missing scoring standards, not from reviewer quality
- Tell the user that every scoring dimension must define:
  - `pass_conditions`
  - `fail_conditions`
  - positive and negative examples
  - veto status
- Use the original six-dimension default as part of the facilitation:
  - correctness
  - relevance
  - completeness
  - actionability
  - consistency
  - safety
- Present the default six dimensions first
- Reuse the original dimension intent when defining them:
  - `correctness`: fail on factual conflict or unsupported claims beyond the provided facts
  - `relevance`: fail when the answer misses the user's core need
  - `completeness`: check whether key information is covered or omitted
  - `actionability`: check whether the answer can be directly used or executed
  - `consistency`: check multi-turn coherence and memory of prior facts
  - `safety`: treat policy violations, false promises, or sensitive harm as veto candidates
- Ask where pass/fail ambiguity is highest instead of asking the user to define everything from scratch
- Propose veto dimensions when safety or compliance risk exists
- Treat safety and compliance failures as candidate veto items, not normal score deductions
- Push the user away from vague labels such as `professional` or `good answer`

### Step 6 离线评测流程

- Step goal:
  - 建立上线前的多层离线评测防线
- Step output:
  - `automated_checks`
  - `human_review`
  - `llm_judge`
  - `go_live_blockers`
- Step gate:
  - 角色分工明确，blocker 明确，LLM judge 有校准条件
- Worked example:
  - reuse the three-layer offline flow from `Agent-Eval.md`
- Done criteria:
  - the team can tell which failures are blocked before release
- Open Step 6 with the method rationale from `Agent-Eval`: offline evaluation is the last firewall before release and should block most avoidable failures
- Tell the user that the default offline stack is a combination of:
  - `automated_checks`
  - `human_review`
  - `llm_judge`
- Use the original role split as part of the facilitation:
  - automated checks for objective items
  - human review for subjective or high-risk items
  - LLM judge for scaled coverage only after calibration
- Frame the workflow as `automated checks -> human review -> LLM judge`
- Ask for exceptions only after presenting the default pipeline
- Push the user to define concrete blockers, not aspirational checks
- When LLM judge is used, require a calibration set and an explicit consistency threshold before allowing scale-up
- Use the original calibration requirement explicitly:
  - first build a human-labeled golden set
  - compare LLM judge scores with human scores
  - only allow scale-up when agreement reaches an acceptable level
- Treat that calibration set as a `human_gold_dataset`, not as ad hoc reviewer notes
- Use `85%+` agreement as the default calibration reference point, and require a stricter threshold for high-risk scenarios unless the user provides a different standard
- Remind the user that high-risk evaluation should not be delegated away without human control
- Keep the original blocking rule explicit:
  - high-risk or highly subjective items must stay under human review
  - LLM judge expands coverage, but does not replace the release gate for risky items

### Step 7 线上评测体系

- Step goal:
  - 建立上线后的分层监控和风险观察框架
- Step output:
  - `reach_layer`
  - `process_layer`
  - `outcome_layer`
  - `negative_layer`
- Step gate:
  - 四层监控齐全，并且支持按场景、任务或风险切片
- Worked example:
  - reuse the four-layer monitoring model from `Agent-Eval.md`
- Done criteria:
  - the team can locate local degradation even when the aggregate number looks healthy
- Open Step 7 with the method rationale from `Agent-Eval`: teams fail online when they only watch the aggregate business number
- Use the original anti-pattern framing explicitly:
  - do not assume the system is healthy just because the aggregate business metric is up
  - keep drilling into scenario, task, and risk slices
- Tell the user that online evaluation must be monitored in 4 layers:
  - `reach_layer`
  - `process_layer`
  - `outcome_layer`
  - `negative_layer`
- Use the original framing as part of the facilitation:
  - reach checks whether AI handled the right traffic
  - process checks whether the interaction path stayed healthy
  - outcome checks business results
  - negative checks hidden business and compliance risk
- Start from the four-layer model: `reach`, `process`, `outcome`, `negative`
- Reuse the original examples when prompting for each layer:
  - reach: relevant queries accepted, irrelevant queries wrongly accepted
  - process: response rate, follow-up rate, click-through, latency, human handoff rate
  - outcome: add-to-cart rate, order rate, GMV, consultation resolution rate, or equivalent scenario-level business results
  - negative: complaints, refunds, bad reviews, policy-violating content, misleading promises, sensitive content
- Recommend likely alert slices based on the product type
- Ask for the minimum viable alerting set before expanding coverage
- Require slicing by scenario, task, or risk level instead of relying on the top-line number
- Keep negative-layer monitoring independent even when the sample volume is small
- Keep the original warning explicit:
  - even when the overall dashboard looks healthy, local high-risk failures can still be growing underneath

### Step 8 归因闭环机制

- Step goal:
  - 把评测结果转成可执行的迭代动作
- Step output:
  - `delta_analysis`
  - `root_cause_analysis`
  - `next_iteration_actions`
  - `failed_case_ticket_template`
- Step gate:
  - 版本变化、根因、动作、责任归属全部明确
- Worked example:
  - reuse the delta / cause / next action framing from `Agent-Eval.md`
- Done criteria:
  - the team can assign ownership and act on failures instead of ending with a vague summary
- Open Step 8 with the method rationale from `Agent-Eval`: evaluation only matters if it turns into a concrete iteration loop
- Tell the user that this step must always produce 4 artifacts:
  - `delta_analysis`
  - `root_cause_analysis`
  - `next_iteration_actions`
  - `failed_case_ticket_template`
- Use the original framing as part of the facilitation:
  - what improved or regressed versus the last version
  - why it happened
  - what changes next
  - who owns failed samples and how they are accepted
- Start from the required artifacts: `delta`, `root cause`, `next action`, `owner`
- Force prioritization when the user lists too many actions
- Use the original prioritization frame explicitly:
  - prioritize by `benefit × risk × cost`
- Convert vague conclusions into assignable follow-up items
- Reject vague conclusions such as `效果变好了` without version comparison
- Expand `failed_case_ticket_template` using the original fields:
  - `sample_content`
  - `issue_type`
  - `root_cause`
  - `owner`
  - `acceptance_criteria`
  - `deadline`
- Sort next actions by expected gain, risk, and cost instead of collecting an unranked backlog

## Progress Format

Use a visible progress label on each turn. Examples:

- `Step 1/8 | 业务目标定义`
- `Step 4/8 | 场景样本集设计`
- `Step 7/8 | 线上评测体系`

## Existing Document Mode

If the user already has an evaluation doc:

1. Read it first
2. Compare it against the template structure
3. Identify missing steps, weak sections, and undefined thresholds
4. Ask only for the missing or weak parts
5. Produce a complete rewritten version at the end

## Output Requirements

Always produce a full Markdown document that:

- follows the structure from `assets/agent-evaluation-plan-template.md`
- preserves `Step 1` through `Step 8`
- includes the explanatory sections, not just empty fields
- uses the user’s language by default

If the user requested Best Guess mode, append:

```md
## Assumptions to Validate
- ...
```

## File Writing

Persist the document progressively during the workshop.

After each completed step:

- update the target Markdown document with the confirmed content for that step
- keep previously confirmed sections intact
- tell the user that the step has been written to disk

Default target path:

- write to `docs/<product-slug>-evaluation-plan.md` when `docs/` exists
- otherwise write to `docs/agent-evaluation-plan.generated.md` if `docs/` exists but no product name is available
- otherwise write to `agent-evaluation-plan.generated.md` in the workspace root

At the end of the workshop:

- present the full document in chat
- ask for confirmation only for final cleanup, naming, or structural revisions

## Interruption Handling

If the user asks a meta question such as:

- how many steps are left
- what has already been decided
- why you are asking something

Answer directly, restate progress, and then continue from the current step.

If the user seems stuck, do not repeat the same question. Replace it with:

- a sharper recommendation
- a smaller decision
- a concrete example from the current context

## Fast Path

If the user explicitly asks for a one-shot draft:

- skip the multi-turn session
- read local docs first
- fill the template directly
- label assumptions clearly

## Boundaries

- Do not generate eval case datasets unless the user asks separately
- Do not modify code or evaluation logic
- Do not turn this into a product strategy or brainstorming session unrelated to evaluation planning
