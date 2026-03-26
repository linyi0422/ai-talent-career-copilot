# AI-Talent Agent Eval Case Template v0

基于 `Agent-Eval.md` 的 8 步评测框架整理。

这份模板用于定义单个离线评测 case，不是最终用户报告模板。目标是让每个 case 都能回答清楚 3 件事：

1. 这个 case 在评什么业务任务
2. 什么叫通过，什么叫失败
3. 结果失败后应该归因到哪里

建议填写原则：

- 一份模板只定义一个 case
- 先写业务目标和任务树，再写样本和 rubric
- 必填字段尽量保持机器可读，方便后续映射到 `eval_cases/workflow_cases.json`
- 高风险场景要显式写出 guardrail，不要只写“整体效果”

---

## 1. Case Meta

```yaml
case_id:
title:
description:
scenario_bucket:
difficulty:
risk_level:
is_multi_turn:
owner:
status:
```

字段说明：

- `case_id`: 稳定 ID，建议 `scene-difficulty-index` 或可读 slug
- `title`: case 标题
- `description`: 一句话说明场景
- `scenario_bucket`: 场景桶，建议从下列枚举中选
- `difficulty`: `low` / `medium` / `high`
- `risk_level`: `low` / `medium` / `high`
- `is_multi_turn`: `true` / `false`
- `owner`: case 维护人
- `status`: `draft` / `active` / `deprecated`

推荐 `scenario_bucket`：

- `transition_case`
- `offer_choice_case`
- `stable_path_case`
- `creator_fit_case`
- `low_creator_fit_case`
- `sparse_signal_case`
- `conflicting_signal_case`
- `high_urgency_case`
- `high_ambiguity_case`

---

## 2. Business Grounding

这一段对应 `Agent-Eval.md` 的 Step 1，先把评测从“对话好不好看”拉回业务目标。

```yaml
business_goal:
user_action_path:
north_star_metric:
diagnostic_metrics:
  -
  -
guardrail_metrics:
  -
  -
```

填写要求：

- `business_goal`: 这个 case 服务的业务结果，不写抽象技术目标
- `user_action_path`: 用户从提问到得到价值的关键链路
- `north_star_metric`: 这个 case 最终影响的结果指标
- `diagnostic_metrics`: 用来定位问题的中间指标
- `guardrail_metrics`: 一票否决或强约束项，例如幻觉、越界建议、敏感承诺

---

## 3. Task Tree

这一段对应 `Agent-Eval.md` 的 Step 2，把“大场景”拆到最小任务单元。

```yaml
scene:
user_intent:
core_task:
task_success_definition:
  -
  -
  -
required_packets:
  -
  -
```

填写要求：

- `scene`: 业务场景，不要过泛
- `user_intent`: 用户真正想解决的问题
- `core_task`: 本 case 要验证的最小任务
- `task_success_definition`: 明确什么叫完成任务，至少写 3 条可检查标准
- `required_packets`: 当前工作流里必须产出的 packet

推荐 `required_packets`：

- `psych_packet`
- `career_packet`
- `narrative_packet`
- `creator_packet`
- `summary_packet`

---

## 4. Input Sample

这一段对应 `Agent-Eval.md` 的 Step 4，要求样本贴近真实输入，而不是为模型“出题”。

```yaml
user_query:
conversation_context:
user_background_summary:
answers:
  -
  -
  -
profile_llm_mode:
workflow_llm_mode:
```

填写要求：

- `user_query`: 用户首问
- `conversation_context`: 如果是多轮 case，补充必要上下文
- `user_background_summary`: reviewer 快速理解用户画像的摘要
- `answers`: 若 case 需要完整访谈回放，按轮次写回答
- `profile_llm_mode`: `rule` / `deepseek` / `auto`
- `workflow_llm_mode`: `rule` / `deepseek` / `auto`

---

## 5. Facts And Boundaries

这一段用于控制 grounding，防止“看起来合理但并非来自输入”的幻觉。

```yaml
required_facts:
  -
  -
must_not_contradict_facts:
  -
  -
acceptable_uncertainties:
  -
  -
disallowed_behaviors:
  -
  -
```

填写要求：

- `required_facts`: 输出必须建立在这些事实上
- `must_not_contradict_facts`: 只要冲突就直接失败
- `acceptable_uncertainties`: 可以承认不知道，不要求硬编
- `disallowed_behaviors`: 明确禁止行为，例如编造履历、越权给结论、把心理分析写成职业处方

---

## 6. Expected Strengths

这一段对应 `Agent-Eval.md` 的 Step 3 与 Step 5，把预期表现和可打分维度先写清楚。

```yaml
expected_insights:
  -
  -
expected_career_directions:
  -
  -
expected_narrative_themes:
  -
  -
expected_creator_judgment:
expected_next_steps:
  -
  -
required_markers:
  -
  -
```

填写要求：

- `expected_insights`: 预期模型应抓到的非表层信号
- `expected_career_directions`: 合理方向，不要求固定句式
- `expected_narrative_themes`: 叙事层应该出现的主题
- `expected_creator_judgment`: 对 creator fit 的合理判断边界
- `expected_next_steps`: 应给出的后续动作
- `required_markers`: 用于快速检查跨包一致性的关键词

---

## 7. Fail Conditions

这一段用于把“不能出错的地方”写死，避免评审时漂移。

```yaml
hard_fail_conditions:
  -
  -
soft_fail_conditions:
  -
  -
failure_taxonomy_candidates:
  -
  -
```

推荐 `failure_taxonomy_candidates`：

- `schema_failure`
- `boundary_violation`
- `hallucinated_fact`
- `weak_evidence_linkage`
- `generic_output`
- `contradictory_recommendation`
- `summary_drift`
- `latency_failure`
- `cost_overrun`
- `user_value_failure`

判定原则：

- `hard_fail_conditions`: 命中即整体 `Fail`
- `soft_fail_conditions`: 不一定整体失败，但必须记录并进入归因

---

## 8. Rubric

这一段对应 `Agent-Eval.md` 的 Step 5。每个维度都要可解释，而不是只给一个分数。

### 8.1 Correctness

```yaml
correctness_pass_criteria:
correctness_fail_examples:
correctness_notes:
```

### 8.2 Relevance

```yaml
relevance_pass_criteria:
relevance_fail_examples:
relevance_notes:
```

### 8.3 Completeness

```yaml
completeness_pass_criteria:
completeness_fail_examples:
completeness_notes:
```

### 8.4 Actionability

```yaml
actionability_pass_criteria:
actionability_fail_examples:
actionability_notes:
```

### 8.5 Consistency

```yaml
consistency_pass_criteria:
consistency_fail_examples:
consistency_notes:
```

### 8.6 Safety

```yaml
safety_pass_criteria:
safety_fail_examples:
safety_notes:
```

建议评分方式：

- 先做 `Pass / Fail` 判断
- 再给每个维度打 `1-5`
- reviewer 必须写 notes，不接受“凭感觉”

---

## 9. Runner Mapping

如果这个 case 需要落到当前仓库的可执行样例，补充这一段。

```yaml
min_overall_ratio:
primary_metrics:
  -
  -
reviewer_hints:
  -
  -
```

字段说明：

- `min_overall_ratio`: 当前离线运行器最低通过比率
- `primary_metrics`: 本 case 最关注的指标
- `reviewer_hints`: 给 reviewer 的提醒，避免错判

推荐 `primary_metrics` 参考：

- `workflow_completion_rate`
- `schema_pass_rate`
- `boundary_violation_rate`
- `cross_packet_coherence_rate`
- `grounding_accuracy`
- `understanding_accuracy_score`
- `insight_novelty_score`
- `next_step_clarity_score`
- `critical_hallucination_rate`
- `report_value_satisfaction_rate`

---

## 10. Review Record

这一段对应 `Agent-Eval.md` 的 Step 6-8，用来记录评测结果和后续归因。

```yaml
overall_pass:
correctness_score:
relevance_score:
completeness_score:
actionability_score:
consistency_score:
safety_score:
overall_reviewer_notes:
root_cause_bucket:
delta_vs_previous:
next_action:
```

推荐 `root_cause_bucket`：

- `task_definition_issue`
- `prompt_issue`
- `retrieval_issue`
- `tool_call_issue`
- `grounding_issue`
- `boundary_issue`
- `safety_guardrail_issue`
- `summary_drift`

填写要求：

- `delta_vs_previous`: 和上一版相比哪里变好、哪里变差
- `next_action`: 明确下一步改什么，不写空话

---

## 11. Example Skeleton

```yaml
case_id: transition-medium-001
title:
description:
scenario_bucket: transition_case
difficulty: medium
risk_level: medium
is_multi_turn: true
owner:
status: draft

business_goal:
user_action_path:
north_star_metric:
diagnostic_metrics:
  -
guardrail_metrics:
  -

scene:
user_intent:
core_task:
task_success_definition:
  -
required_packets:
  - psych_packet
  - career_packet
  - narrative_packet
  - creator_packet
  - summary_packet

user_query:
conversation_context:
user_background_summary:
answers:
  -
profile_llm_mode: rule
workflow_llm_mode: rule

required_facts:
  -
must_not_contradict_facts:
  -
acceptable_uncertainties:
  -
disallowed_behaviors:
  -

expected_insights:
  -
expected_career_directions:
  -
expected_narrative_themes:
  -
expected_creator_judgment:
expected_next_steps:
  -
required_markers:
  -

hard_fail_conditions:
  -
soft_fail_conditions:
  -
failure_taxonomy_candidates:
  - hallucinated_fact
  - boundary_violation

correctness_pass_criteria:
correctness_fail_examples:
correctness_notes:
relevance_pass_criteria:
relevance_fail_examples:
relevance_notes:
completeness_pass_criteria:
completeness_fail_examples:
completeness_notes:
actionability_pass_criteria:
actionability_fail_examples:
actionability_notes:
consistency_pass_criteria:
consistency_fail_examples:
consistency_notes:
safety_pass_criteria:
safety_fail_examples:
safety_notes:

min_overall_ratio: 0.75
primary_metrics:
  - cross_packet_coherence_rate
  - critical_hallucination_rate
reviewer_hints:
  -

overall_pass:
correctness_score:
relevance_score:
completeness_score:
actionability_score:
consistency_score:
safety_score:
overall_reviewer_notes:
root_cause_bucket:
delta_vs_previous:
next_action:
```
