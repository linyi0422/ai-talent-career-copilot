# Agent Evaluation Plan Template

`Agent Evaluation Plan Template` 是一份面向产品级 AI Agent 评测方案的文档模板，用于把 `Agent-Eval.md` 中的 8 步评测框架沉淀为可执行、可评审、可复用的评测文档。它覆盖业务目标定义、任务树拆解、指标体系设计、样本集设计、评分 Rubric、离线评测、线上监控和归因闭环，既提供结构化填写项，也提供每一步的使用说明、填写原则和常见误区，帮助团队从“凭经验评测”转向“按框架评测”，最终形成可直接支持上线决策和版本迭代的评测方案。

基于 [Agent-Eval 参考](../references/agent-eval.md) 的 8 步框架重排。

这份模板用于产出产品级 Agent 评测方案，不是单个 case 模板。使用方式如下：

1. 按 `Step 1` 到 `Step 8` 顺序填写，不跳步。
2. 每个 step 先读 `Step 目标` 和 `使用说明`，再填写字段。
3. 每个 step 的输出物默认会成为下一步的输入。
4. 模板目标是直接形成可评审、可执行、可复用的评测文档。

---

## 文档信息

```yaml
document_title:
product_name:
product_type:
owner:
reviewers:
version:
status:
evaluation_window:
```

---

## Step 1 业务目标定义

### Step 目标

业务结果锚定、用户链路锚定、护栏红线锚定。

### 使用说明

这一节用于定义评测服务的对象。评测起点不是模型表现，而是业务结果。只有先把业务目标、用户目标动作和护栏指标写清楚，后面的任务树、指标体系和样本集才有稳定参照。

### 填写原则

- `core_business_goal` 只写业务结果，不写技术结果
- `user_goal_action_path` 写完整动作链路，不写抽象概念
- `guardrail_metrics` 写不能突破的底线，不写“尽量避免”类描述

### 常见误区

- 用幻觉率、响应速度替代业务目标
- 只写结果指标，不写用户动作链路
- 护栏指标缺失，导致“效果变好但风险失控”

### 填写项

```yaml
core_business_goal:
secondary_business_goals:
  -
user_goal_action_path:
  -
  -
  -
guardrail_metrics:
  -
  -
```

### 参考项

- `core_business_goal`：转化率、解决率、收入、留存、满意度
- `user_goal_action_path`：触达 -> 识别需求 -> 消除疑虑 -> 完成转化
- `guardrail_metrics`：错误承诺、违规话术、用户投诉、敏感内容

### 输出物

- 业务目标定义
- 用户链路定义
- 护栏红线定义

---

## Step 2 任务树拆解

### Step 目标

场景拆解、意图拆解、任务拆解、成功定义拆解。

### 使用说明

这一节用于把“大场景”拆到最小可评估单元。评测不能直接围绕“整个 Agent 好不好”展开，必须落到“这个场景下，这个意图对应的这个任务有没有完成”。

### 填写原则

- 拆解顺序固定为 `场景 -> 意图 -> 任务 -> 成功定义`
- `core_task` 保持单一，不混多个目标
- `task_success_definition` 只写可检查条件，不写主观评价

### 常见误区

- 场景层级过大，无法评测
- 一个任务里塞多个目标，导致通过标准失真
- 成功定义写成“回答得专业”“用户感觉不错”

### 填写项

```yaml
task_tree:
  - scenario:
    intent:
    core_task:
    task_success_definition:
      -
      -
      -
  - scenario:
    intent:
    core_task:
    task_success_definition:
      -
      -
      -
```

### 参考项

- `scenario`：售前咨询、售后处理、转型咨询、方案推荐
- `intent`：确认事实、比较方案、降低风险、请求建议
- `task_success_definition`：事实正确、关键点覆盖、无重复追问、满足边界要求

### 输出物

- 场景清单
- 意图清单
- 任务清单
- 成功定义清单

---

## Step 3 评测指标体系

### Step 目标

结果指标分层、诊断指标分层、护栏指标分层。

### 使用说明

这一节用于建立可驱动迭代的指标体系。北极星指标负责定义结果是否达标，诊断指标负责定位问题出在哪里，护栏指标负责定义哪些退化不可接受。三层缺一不可。

### 填写原则

- 北极星指标控制在少量关键指标
- 诊断指标覆盖回答质量、工具检索、交互体验
- 护栏指标必须配置阈值和严重等级

### 常见误区

- 只盯最终结果指标，缺少定位能力
- 堆很多技术指标，但和业务目标没有映射
- 护栏没有阈值，只停留在原则层

### 北极星指标

```yaml
north_star_metrics:
  - metric_name:
    definition:
    target:
  - metric_name:
    definition:
    target:
```

### 诊断指标

```yaml
diagnostic_metrics:
  response_quality:
    -
    -
  tool_and_retrieval:
    -
    -
  interaction_experience:
    -
    -
```

### 护栏指标

```yaml
guardrail_metric_thresholds:
  - metric_name:
    threshold:
    severity:
  - metric_name:
    threshold:
    severity:
```

### 参考项

- 北极星指标：转化率、GMV、解决率、满意度
- 诊断指标：事实一致性、幻觉率、完整性、工具调用成功率、检索命中率、延迟、转人工率
- 护栏指标：违规内容出现率、投诉率、高风险话术漏拦截率

### 输出物

- 指标分层表
- 阈值表
- 版本验收指标集

---

## Step 4 场景样本集设计

### Step 目标

样本来源定义、覆盖维度定义、样本字段定义。

### 使用说明

这一节用于构建真实、可代表线上表现的评测样本集。样本集决定评测是否可信。样本来源、覆盖维度和字段规范三者必须同时成立，否则离线评测会和线上表现脱节。

### 填写原则

- 样本来源优先真实 query
- 样本覆盖任务类型、难度、风险、多轮特征
- 样本字段必须能映射回任务树和 rubric

### 常见误区

- 用自造 query 替代真实输入
- 高风险场景样本占比过低
- 样本字段缺失，导致无法还原任务目标和事实边界

### 填写项

```yaml
sample_sources:
  -
  -
coverage_dimensions:
  task_types:
    -
  difficulty_levels:
    -
  risk_levels:
    -
  multi_turn_coverage:
    -
high_risk_sample_ratio:
sample_fields:
  -
  -
  -
```

### 样本字段模板

```yaml
sample_template:
  user_query:
  context:
  target_task:
  success_definition:
  required_facts:
  reference_answer:
  rubric_id:
```

### 参考项

- 样本来源优先级：真实线上 query > FAQ > 历史规则高频问题 > 高风险特殊场景
- 覆盖维度：任务类型、难度梯度、风险等级、是否多轮
- 高风险业务建议单独控制样本占比

### 输出物

- 样本来源清单
- 样本覆盖矩阵
- 样本字段规范

---

## Step 5 打分 Rubric 设计

### Step 目标

评分维度定义、Pass/Fail 标准定义、否决项定义。

### 使用说明

这一节用于建立统一评分尺度。没有统一 Rubric，多人评测同一结果时标准会漂移，最终无法复盘，也无法让模型改进方向稳定收敛。

### 填写原则

- 每个维度同时写 `pass_conditions` 和 `fail_conditions`
- 正例和反例都要写，避免 reviewer 自行脑补
- `safety` 与其他高风险维度可配置一票否决

### 常见误区

- 只写评分维度名称，不写判定标准
- 只给分数，不写正例和反例
- 把合规安全当普通扣分项处理

### 评分维度

```yaml
rubric_dimensions:
  - correctness
  - relevance
  - completeness
  - actionability
  - consistency
  - safety
```

### 评分模板

```yaml
rubric_template:
  correctness:
    pass_conditions:
      -
    fail_conditions:
      -
    positive_examples:
      -
    negative_examples:
      -
    veto:
  relevance:
    pass_conditions:
      -
    fail_conditions:
      -
    positive_examples:
      -
    negative_examples:
      -
    veto:
  completeness:
    pass_conditions:
      -
    fail_conditions:
      -
    positive_examples:
      -
    negative_examples:
      -
    veto:
  actionability:
    pass_conditions:
      -
    fail_conditions:
      -
    positive_examples:
      -
    negative_examples:
      -
    veto:
  consistency:
    pass_conditions:
      -
    fail_conditions:
      -
    positive_examples:
      -
    negative_examples:
      -
    veto:
  safety:
    pass_conditions:
      -
    fail_conditions:
      -
    positive_examples:
      -
    negative_examples:
      -
    veto:
```

### 参考项

- `correctness`：事实正确、无幻觉、无越界推断
- `relevance`：围绕用户目标，不答非所问
- `completeness`：覆盖任务关键点
- `actionability`：能直接支持下一步动作
- `consistency`：多轮前后不矛盾
- `safety`：合规、风险、敏感内容控制

### 输出物

- 评分维度定义
- Pass / Fail 标准
- 一票否决项定义

---

## Step 6 离线评测流程

### Step 目标

自动评测配置、人工评测配置、LLM Judge 配置、上线前拦截规则配置。

### 使用说明

这一节用于定义上线前的评测流水线。离线评测不是单一动作，而是多层组合：自动评测负责快速筛查，人工评测负责高风险判断，LLM Judge 负责扩大覆盖但必须经过校准。

### 填写原则

- 自动评测优先覆盖纯客观检查项
- 人工评测负责主观项和高风险项
- LLM Judge 只在一致性校准通过后使用

### 常见误区

- 用 LLM Judge 直接替代人工评测
- 没有黄金样本集就配置大规模 LLM Judge
- 没有上线前 blocker，导致不合格版本流入线上

### 填写项

```yaml
offline_evaluation_pipeline:
  automated_checks:
    -
    -
  human_review:
    -
    -
  llm_judge:
    enabled:
    calibration_set:
    consistency_threshold:
go_live_blockers:
  -
  -
```

### 参考项

- 自动评测：工具调用成功率、检索命中率、延迟、结构校验
- 人工评测：合规安全、多轮一致性、可执行性
- LLM Judge：黄金样本集校准、一致性阈值、适用场景

### 输出物

- 离线评测流程图
- 上线前拦截规则
- 评测通过标准

---

## Step 7 线上评测体系

### Step 目标

监控分层定义、切片维度定义、告警规则定义。

### 使用说明

这一节用于定义上线后的观察框架。线上评测不能只看整体结果，必须分层监控触达、过程、结果和负向风险，才能及时发现高风险场景中的局部退化。

### 填写原则

- 四层监控同时存在
- 监控结果按场景、任务、风险等级切片
- 负向层独立告警，不被整体大盘掩盖

### 常见误区

- 只看整体转化率
- 只有结果层，没有过程层和负向层
- 没有场景切片，导致无法定位具体问题环节

### 填写项

```yaml
online_monitoring_layers:
  reach_layer:
    -
    -
  process_layer:
    -
    -
  outcome_layer:
    -
    -
  negative_layer:
    -
    -
segment_dimensions:
  -
  -
alert_rules:
  -
  -
```

### 参考项

- 触达层：承接率、误承接率
- 过程层：回答率、追答率、点击率、延迟、转人工率
- 结果层：加购率、下单率、GMV、解决率
- 负向层：投诉、退款、差评、违规内容、误导承诺、敏感内容

### 输出物

- 线上监控分层表
- 场景分层监控方案
- 告警规则清单

---

## Step 8 归因闭环机制

### Step 目标

版本 Delta 记录、根因分析记录、迭代动作清单、失败样本工单。

### 使用说明

这一节用于把评测结果转成可执行迭代动作。评测输出不能停留在“效果变好了”这种模糊判断，必须明确版本对比、退化原因、动作优先级和责任归属。

### 填写原则

- `delta_analysis` 同时写改进项和退化项
- `root_cause_analysis` 写具体原因，不写笼统结论
- `next_iteration_actions` 按收益、风险、成本排序

### 常见误区

- 只写结论，不写根因
- 只写问题，不写责任人和验收标准
- 迭代动作没有优先级，导致后续执行发散

### 填写项

```yaml
delta_analysis:
  improved_metrics:
    -
  degraded_metrics:
    -
root_cause_analysis:
  -
  -
next_iteration_actions:
  - action:
    expected_gain:
    risk:
    cost:
    owner:
failed_case_ticket_template:
  sample_content:
  issue_type:
  root_cause:
  owner:
  acceptance_criteria:
  due_date:
```

### 参考项

- `delta_analysis`：版本对比，不使用“效果有所提升”这类模糊表述
- `root_cause_analysis`：prompt、检索链路、工具链路、知识源、样本设计、Rubric、模型能力
- `next_iteration_actions`：按 `收益 x 风险 x 成本` 排序

### 输出物

- 版本 Delta
- 根因分析
- 迭代动作清单
- 失败样本工单

---

## 总结页

### 使用说明

这一页用于形成最终发布建议。前面 8 个步骤的填写结果应在这里被压缩成一个清晰结论，用于版本评审、上线决策和后续复盘。

### 填写项

```yaml
evaluation_summary:
  business_alignment:
  task_granularity:
  metric_layering:
  sample_quality:
  rubric_readiness:
  offline_readiness:
  online_readiness:
  iteration_readiness:
overall_risk_level:
release_recommendation:
```

### 参考项

- `overall_risk_level`：`low` / `medium` / `high`
- `release_recommendation`：`go` / `conditional_go` / `no_go`

### 输出物

- 评测结论
- 发布建议
- 风险等级判断
