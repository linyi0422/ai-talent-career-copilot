---
name: agent-evaluation-plan
description: Guide users through creating, completing, or reviewing a product-level AI Agent evaluation plan with a one-step-at-a-time workshop flow. Use when the user wants structured questioning to build an evaluation plan, eval strategy,上线评测方案, or evaluation document for an AI Agent product, especially when they need guided facilitation instead of a single-shot draft.
---

# Agent Evaluation Plan

Use this skill to facilitate a structured, interactive session that results in a complete product-level evaluation plan.

## Core Behavior

- Run in a workshop style, one question per turn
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
8. At the end, generate the complete evaluation plan in Markdown
9. Show the full draft in chat
10. Ask for confirmation before writing the file

## Entry Modes

### Guided

Use when the user wants a normal facilitated session.

- Ask one question at a time
- Keep momentum high
- Move in template order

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
- Accept free-text answers when the user goes off-menu
- Do not re-ask resolved questions
- If a step is fully inferable from local docs, synthesize and ask for confirmation instead of starting from zero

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

Do not write immediately after generating the draft.

After showing the full document, ask for confirmation. If confirmed:

- write to `docs/<product-slug>-evaluation-plan.md` when `docs/` exists
- otherwise write to `docs/agent-evaluation-plan.generated.md` if `docs/` exists but no product name is available
- otherwise write to `agent-evaluation-plan.generated.md` in the workspace root

## Interruption Handling

If the user asks a meta question such as:

- how many steps are left
- what has already been decided
- why you are asking something

Answer directly, restate progress, and then continue from the current step.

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
