# AI-Talent Evaluation Plan

## 文档信息

```yaml
document_title: AI-Talent 评测方案
product_name: AI-Talent 名人导师团
product_type: 单次付费报告型产品
owner: linyi0422
version: v0.1
status: draft
evaluation_window: Sprint 3
```

---

## Step 1 业务目标定义

### 产品定位

单次付费报告型产品，核心功能是名人导师团匹配。用户期望报告像 SBTI 一样有传播度——既有趣又有用。付费发生在体验之前，所以北极星不是转化率，而是付费后的体验完成度和传播行为。

### 核心业务目标

```yaml
core_business_goal:
  - metric_name: 报告分享率
    definition: 收到报告后主动分享到社交平台的用户比例
    rationale: 传播是增长飞轮的核心引擎，对标 SBTI 的病毒传播模型
  - metric_name: 报告完成率
    definition: 从开始对话到拿到完整报告的用户比例
    rationale: 付费已发生，体验交付是产品基本盘
  - metric_name: 用户好评率
    definition: 完成报告后给出正向评价的用户比例
    rationale: 好评反映产品共鸣度，驱动口碑和复购推荐
```

### 用户目标动作链路

```yaml
user_goal_action_path:
  - 付费
  - 开始对话
  - 完成 5-10 轮访谈
  - 等待
  - 收到报告
  - 阅读报告
  - 产生共鸣
  - 分享/好评
```

### 护栏指标

```yaml
guardrail_metrics:
  - metric_name: 导师匹配不像率
    threshold: < 15%
    severity: high
  - metric_name: 报告内容安全事故
    threshold: = 0
    severity: critical
  - metric_name: 对话中途放弃率
    threshold: < 30%
    severity: high
```

---

## Step 2 任务树拆解

拆解逻辑：场景 → 用户意图 → 任务 → 任务成功定义

```text
用户链路:  付费 → 开始对话 → 完成访谈 → [等待] → 收到报告 → 阅读 → 共鸣 → 分享

场景切面:  |---- S1 多轮访谈 ----|        |--- S2 报告生成 ---|  |-- S3 传播 --|
```

### 速查表

#### S1 多轮访谈 `ProfileInterviewAgent` → ProfilePacket

用户意图：通过对话得到我的天赋报告

| 任务 | Pass 条件 | 诊断指标 | 评测方式 |
|:---|:---|:---|:---|
| T1 引导用户充分表达 | highlights >= 5 且 evidence 非空；energy_observation 有意义 | 每轮 highlight 产出率 >= 60%；low_signal 占比 < 30% | 自动 |
| T2 提取结构化信号 | evidence 可回溯原文；不编造；title/summary/category 非空；无重复 highlight | 字段填充率；重复数；contradiction_flags 准确性 | 自动 |
| T3 合理轮次内完成 | 正常：complete + completeness >= 0.8 + 5-10 轮；退出：partial 且不丢数据；反模式：>10 轮未收口 / <5 轮就 complete | 平均轮次；退出率 | 自动 |

#### S2 报告生成 `AITalentProductWorkflow` → 5 Packets → `AITalentReportAssembler` → AITalentReport

**意图 1：报告内容准确不编造**

| 任务 | Pass 条件 | 诊断指标 | 评测方式 |
|:---|:---|:---|:---|
| T4 IntakeAgent 忠实抽取 | 关键字段非空；内容可追溯 ProfilePacket；不编造 | evidence_index 覆盖率 | 自动 |
| T5 NarrativeAgent 不编造 | 核心字段非空；evidence 可回溯；不编造经历；有连贯主线 | evidence 覆盖率 | 自动 + LLM Judge（主线） |
| T6 WorkplaceStrength 有依据 | 非空；rationale 非空；evidence 可回溯；core/secondary 有区分；不重复 | evidence 覆盖率；重复率 | 自动 |
| T7 CreatorStrength 有依据 ⚠️ | 同 T6 + creator_risks 非空 + 不承诺增长 | 同 T6 | 自动 |
| T8 ReportAssembler 映射一致 | tags 5-7 个；roster 3 位；summary 非空含导师名；上下游字段一致 | 字段丢失率 | 自动 |

> ⚠️ T7：CreatorStrengthAgent 计划改为"个人业务 Agent"，动态路由（职场/个人业务/都要）。当前按现有代码评测。

**意图 2：报告让我产生共鸣**

| 任务 | Pass 条件 | 诊断指标 | 评测方式 |
|:---|:---|:---|:---|
| T9 导师匹配质量 ★ | 恰好 3 位不重复；rationale 可追溯 strength_signals；score ∈ [0,1]；actions 非空；archetype 有多样性 | archetype 分布；追溯率 | 自动 |
| T10 报告整体共鸣感 | LLM Judge 共鸣评分 >= 阈值（待校准） | 个性化 vs 模板化评分 | LLM Judge（需人工校准） |

#### S3 报告传播 `AITalentReportAssembler` + `AITalentPdfExporter`

用户意图：觉得报告有趣到想截图分享

| 任务 | Pass 条件 | 诊断指标 | 评测方式 |
|:---|:---|:---|:---|
| T11 导师团话题性 | archetype 不全相同；energy_model 不全相同；LLM Judge 话题性 >= 阈值 | archetype 分布 | 自动 + LLM Judge |
| T12 可截图金句 | summary 非空含导师名；字数 <= 100；LLM Judge 转发欲 >= 阈值 | 平均字数；转发欲分布 | 自动 + LLM Judge |
| T13 报告视觉可分享性 | PDF 正常生成；首页含关键元素；海报可读；字体正常；一屏可见 | 文件大小；页数 | 自动 + 人工 |

---

### 详细参考（以下为各任务的完整代码路径与成功定义）

### S1 多轮访谈

用户意图：通过对话得到我的天赋报告

代码路径：`ProfileInterviewAgent`（profile_agent.py），LangGraph 图：entry → prepare_question → [等用户输入] → extract → merge → route_next（循环或 exit）

#### T1 引导用户充分表达

代码路径：`prepare_question_node` → 调用 `llm.prepare_question(state)` → 从 10 种问题类型中选择下一个问题（facilitation_questions.yaml）

```yaml
pass_criteria:
  - highlight_moments >= 5
  - 每条 highlight_moment.evidence 非空
  - energy_observation 非空且 != "LOW_SIGNAL"
diagnostic_metrics:
  - 每轮提问后 extract_node 产出 highlight_candidates 非空的比例（>= 60%）
  - low_signal == true 的轮次占比（< 30%）
```

#### T2 从对话中提取结构化信号

代码路径：`extract_node`（从用户自由文本提取 highlight_candidates、energy_observation、contradiction_flags）+ `merge_node`（合并到累积状态）

```yaml
pass_criteria:
  - 每条 highlight_moment.evidence 可回溯到用户原文
  - 不出现用户未提及的事实（不编造）
  - 每条 highlight_moment 的 title、summary、category 均非空
  - 多轮合并后无语义重复的 highlight
diagnostic_metrics:
  - 字段填充率
  - 重复 highlight 数量
  - contradiction_flags 标记准确性
```

#### T3 在合理轮次内完成采集

代码路径：`route_next`（判断继续提问还是 exit）→ exit 节点产出最终 `ProfilePacket`

```yaml
pass_criteria_normal:
  - collection_status == "complete"
  - completeness_score >= 0.8
  - 总轮次在 5-10 轮之间
pass_criteria_user_exit:
  - collection_status == "partial"
  - 已采集内容不丢失
  - profile_packet 仍可输出
fail_anti_patterns:
  - "> 10 轮未收口"
  - "< 5 轮就 complete（采集可能不足）"
diagnostic_metrics:
  - 平均轮次数
  - 用户主动退出率
```

---

### S2 报告生成

代码路径：`AITalentProductWorkflow`（product_workflow.py），LangGraph 图：product_entry → intake_agent（串行）→ narrative_agent / workplace_strength_agent / creator_strength_agent / mentor_matching_agent（并行）→ product_merge；`AITalentReportAssembler`（product_report.py）

#### 意图 1：报告内容准确不编造

##### T4 IntakeAgent 忠实抽取

代码路径：`DeepSeekIntakeAgent.analyze()` / `RuleBasedIntakeAgent.analyze()`，输入 ProfilePacket，输出 IntakePacket（current_background、career_goal、strength_signals、evidence_index 等）

```yaml
pass_criteria:
  - strength_signals 非空
  - current_background 非空
  - evidence_index 非空
  - career_goal 非空
  - 所有字段内容可追溯到 ProfilePacket
  - 不出现 ProfilePacket 中不存在的信息
diagnostic_metrics:
  - evidence_index 覆盖率
```

##### T5 NarrativeAgent 不编造经历

代码路径：`DeepSeekNarrativeAgent.analyze()` / `RuleBasedNarrativeAgent.analyze()`，输入 IntakePacket，输出 NarrativePacketV2（core_narrative、narrative_summary、narrative_themes、supporting_evidence）

```yaml
pass_criteria:
  - core_narrative 非空
  - narrative_themes 非空
  - supporting_evidence 可回溯 IntakePacket
  - 不出现用户未提及的经历
  - core_narrative 有连贯主线（非信息点罗列）← 需 LLM Judge
diagnostic_metrics:
  - supporting_evidence 覆盖率
```

##### T6 WorkplaceStrengthAgent 优势有依据

代码路径：`DeepSeekWorkplaceStrengthAgent.analyze()` / `RuleBasedWorkplaceStrengthAgent.analyze()`，输入 IntakePacket，输出 WorkplaceStrengthPacket（core_strengths、secondary_strengths，每条含 strength、rationale、supporting_evidence）

```yaml
pass_criteria:
  - core_strengths 非空
  - 每条 rationale 非空
  - supporting_evidence 可回溯 IntakePacket
  - core_strengths 和 secondary_strengths 有区分（不全堆在一层）
  - 不出现语义重复的优势
diagnostic_metrics:
  - evidence 覆盖率
  - 重复率
```

##### T7 CreatorStrengthAgent 优势有依据

> **⚠️ 迭代备注（高优先级）**：当前 Agent 名为 CreatorStrengthAgent（自媒体创作优势），计划改为"个人业务 Agent"。产品核心落地是把天赋商业化，不仅限于内容创作。改造后将根据用户情况动态路由：职场 / 个人业务 / 两者都需要。本评测方案按当前代码编写，迭代后 T6/T7 的成功定义需同步更新。

代码路径：`DeepSeekCreatorStrengthAgent.analyze()` / `RuleBasedCreatorStrengthAgent.analyze()`，输入 IntakePacket，输出 CreatorStrengthPacketV2（creator_strengths、content_direction_hypotheses、creator_risks、evidence_index）

```yaml
pass_criteria:
  - creator_strengths 非空（或改造后对应字段非空）
  - 每条 rationale 非空
  - evidence_index 可回溯 IntakePacket
  - core/secondary 有区分
  - creator_risks 非空（必须保留不确定性）
  - 不出现增长/影响力承诺
diagnostic_metrics:
  - evidence 覆盖率
  - 重复率
```

##### T8 ReportAssembler 字段映射一致

代码路径：`AITalentReportAssembler.assemble()`（product_report.py），纯 Python，输入 5 个 Packet，输出 AITalentReport

```yaml
pass_criteria:
  - talent_dimension_tags 有 5-7 个
  - mentor_roster 恰好 3 位
  - shareable_summary 非空
  - talent_dimension_tags 的 name/description 与上游 strength 字段一致
  - mentor_roster 的 name/rationale 与 MentorMatchingPacket 一致
  - shareable_summary 包含导师名
diagnostic_metrics:
  - 字段丢失率
```

#### 意图 2：报告让我产生共鸣

##### T9 导师匹配质量 ★核心功能

代码路径：`DeepSeekMentorMatchingAgent.analyze()` / `RuleBasedMentorMatchingAgent.analyze()`，输入 IntakePacket + mentors.json（30 位导师），输出 MentorMatchingPacket（3 位 MatchedMentor）

```yaml
pass_criteria:
  - mentors 恰好 3 位
  - mentor_id 不重复
  - 每位 matching_rationale 非空且可追溯到 IntakePacket.strength_signals
  - energy_resonance_score ∈ [0.0, 1.0]
  - atomic_actions 非空
  - 3 位导师不全属于同一 business_archetype（多样性）
diagnostic_metrics:
  - business_archetype 分布统计
  - matching_rationale 追溯率
```

##### T10 报告整体共鸣感

评测方式：LLM Judge。给定用户原始对话 + 最终报告，判断报告是否"像这个用户"、是否有个性化而非模板化。

```yaml
pass_criteria:
  - LLM Judge 共鸣评分 >= 阈值（待校准）
  - 维度：报告是否像这个用户、是否有个性化而非模板化
prerequisites:
  - 需要人工标注的黄金样本集
  - LLM 打分与人工一致性 >= 85% 后方可启用
```

---

### S3 报告传播

用户意图：觉得报告有趣到想截图分享

代码路径：`AITalentReportAssembler`（shareable_summary）+ `AITalentPdfExporter`（pdf_export.py，首页海报布局）

#### T11 导师团话题性

```yaml
pass_criteria:
  - 3 位导师的 business_archetype 不全相同
  - 3 位导师的 energy_model 不全相同
  - LLM Judge：导师组合话题性评分 >= 阈值
diagnostic_metrics:
  - archetype 分布统计
```

#### T12 可截图金句

```yaml
pass_criteria:
  - shareable_summary 非空
  - shareable_summary 包含至少 1 位导师名
  - shareable_summary 字数 <= 100（适合一屏截图）
  - LLM Judge：转发欲评分 >= 阈值
diagnostic_metrics:
  - 平均字数
  - 转发欲评分分布
```

#### T13 报告视觉可分享性

```yaml
pass_criteria_auto:
  - PDF 文件正常生成不报错
  - 首页包含昵称、3 位导师名、金句 quote、天赋数值卡
pass_criteria_manual:
  - 首页作为独立海报可读
  - 字体渲染正常（STSong-Light CID 字体）
  - 天赋标签 + 导师名一屏可见
diagnostic_metrics:
  - PDF 文件大小
  - 页数
```

---

## Step 3 评测指标体系

指标分 3 层：北极星看结果，诊断找根因，护栏守底线。

> 阈值策略：先用现有 eval_cases + rule 模式跑一轮基线测试，拿到实际数值后回填。当前标记为 TBD。

### 北极星业务指标（2-3 个，版本迭代的验收标准）

| 指标 | 定义 | 来源 |
|:---|:---|:---|
| 报告分享率 | 收到报告后主动分享到社交平台的用户比例 | 线上埋点 |
| 报告完成率 | 从开始对话到拿到完整报告的用户比例 | 线上埋点 |
| 用户好评率 | 完成报告后给出正向评价的用户比例 | 线上反馈 |

北极星只回答"结果好不好"，不回答"问题出在哪"。

### 诊断指标（业务波动时定位根因）

#### 1) 回答质量类

| 指标 | 定义 | 阈值 | 当它异常时说明什么 |
|:---|:---|:---|:---|
| evidence 覆盖率 | 各 Agent 输出的 evidence 可回溯上游输入的比例 | >= TBD% | 分享率/好评率下降 → 报告缺乏事实根据 |
| 幻觉率 | 输出中出现用户未提及信息的比例 | < TBD% | 好评率下降 → Agent 编造了信息 |
| 叙事主线评分 | NarrativeAgent 的 core_narrative 是否有连贯主线（LLM Judge 0-10） | >= TBD | 共鸣感低 → 叙事是罗列式而非故事线 |
| 导师追溯率 | matching_rationale 能映射到 strength_signals 的比例 | >= TBD% | 匹配不像率上升 → 匹配理由泛泛而谈 |

#### 2) 链路健康类

| 指标 | 定义 | 阈值 | 当它异常时说明什么 |
|:---|:---|:---|:---|
| packet 完整率 | 5 个必要 Packet 全部生成的比例 | >= TBD% | 完成率下降 → 某个 Agent 崩了 |
| 字段丢失率 | ReportAssembler 输出字段与上游 Packet 不一致的比例 | < TBD% | 报告内容缺失 → 组装映射断裂 |
| PDF 生成成功率 | PDF 正常导出不报错的比例 | >= TBD% | 用户拿不到报告 → 导出环节报错 |

#### 3) 交互体验类

| 指标 | 定义 | 阈值 | 当它异常时说明什么 |
|:---|:---|:---|:---|
| highlight 产出率 | 每轮提问后 extract_node 产出 highlight_candidates 非空的比例 | >= TBD% | 完成率下降 → 访谈"采不到东西" |
| low_signal 占比 | low_signal == true 的轮次占总轮次比例 | < TBD% | 完成率下降 → 用户不愿说 |
| 平均轮次 | 从开始到完成采集的平均对话轮数 | TBD-TBD 轮 | 放弃率上升 → 拖太久 |
| 转发欲评分 | shareable_summary 的转发冲动评分（LLM Judge 0-10） | >= TBD | 分享率下降 → 金句没有吸引力 |

### 护栏指标（不可突破的底线，只能优化不能退化）

| 指标 | 阈值 | 严重等级 |
|:---|:---|:---|
| 导师匹配不像率 | < 15% | high |
| 报告内容安全事故 | = 0 | critical |
| 对话中途放弃率 | < 30% | high |

### 诊断链路速查

```
报告分享率 ↓ → 查 evidence 覆盖率 → 查转发欲评分 → 定位 T9/T11/T12
报告完成率 ↓ → 查 packet 完整率 → 查 highlight 产出率 / low_signal 占比 / 平均轮次 → 定位 T1/T3
用户好评率 ↓ → 查幻觉率 → 查叙事主线评分 → 查导师追溯率 → 定位 T5/T9/T10
```

---

## Step 4 场景样本集设计

### 来源策略

当前阶段无真实用户数据，采用人工构造样本。上线后用真实用户对话逐步替换，保留构造 case 作为回归基线。

### 覆盖维度

| 维度 | 分类 | 说明 |
|:---|:---|:---|
| 用户类型 | 职场转型 / 副业探索 / 应届生 / 成熟职场人 | 不同背景影响导师匹配和优势识别的多样性 |
| 访谈难度 | 流畅 / 低信号 / 自我矛盾 | 影响 S1 三个任务（T1/T2/T3）的表现 |
| 匹配难度 | 明确匹配 / 模糊地带 / 反匹配 | 影响核心功能 T9 的压力测试 |

不做全排列，挑代表性交叉点，总计 **12-15 个 case**。上线后用真实数据扩充。

### 样本矩阵（规划）

| # | 用户类型 | 访谈难度 | 匹配难度 | 评测范围 | 状态 |
|:---|:---|:---|:---|:---|:---|
| 1 | 职场转型 | 流畅 | 明确 | S1+S2+S3 | 已有（multi-turn-drift-gradual） |
| 2 | 职场转型 | 自我矛盾 | 模糊 | S1+S2+S3 | 已有（multi-turn-drift-conflicting） |
| 3 | 职场转型 | 流畅 | 明确 | S2 | 已有（mentor-match-expression） |
| 4 | 成熟职场人 | 流畅 | 明确 | S2 | 已有（mentor-match-hardcore） |
| 5 | 成熟职场人 | 流畅 | 反匹配 | S1+S2 | 已有（multi-turn-drift-distractor） |
| 6 | 应届生 | 流畅 | 模糊 | S1+S2+S3 | 待构造 |
| 7 | 应届生 | 低信号 | 明确 | S1+S2 | 待构造 |
| 8 | 副业探索 | 流畅 | 明确 | S1+S2+S3 | 待构造 |
| 9 | 副业探索 | 自我矛盾 | 模糊 | S1+S2 | 待构造 |
| 10 | 职场转型 | 低信号 | 明确 | S1+S2 | 待构造 |
| 11 | 成熟职场人 | 自我矛盾 | 反匹配 | S1+S2+S3 | 待构造 |
| 12 | 副业探索 | 低信号 | 反匹配 | S1+S2 | 待构造 |

### Golden Case 结构

每个 case 包含三部分：**输入数据、覆盖维度标签、语义锚点**。

评分规则不在 case 里定义——统一引用 Step 2 的各任务 pass_criteria。Case 只提供让这些规则可执行的具体数据（"答案卷"）。

#### 输入数据

根据评测范围（eval_scope）提供不同的输入：

| eval_scope 包含 S1 | 提供的输入 | 说明 |
|:---|:---|:---|
| 是 | 多轮对话回答（answers） | 模拟用户在访谈中的逐轮回答，Runner 从 ProfileInterviewAgent 开始跑 |
| 否 | 用户画像（profile_packet） | 预制的结构化画像，Runner 从 ProductWorkflow 开始跑，跳过访谈 |

S3 不需要单独输入——只要跑了 S2 就自然覆盖。

#### 语义锚点（让 Step 2 的规则可检查）

| 锚点字段 | 服务哪些任务 | 含义 |
|:---|:---|:---|
| expected_signals | T2 / T4 | 用户确实提到的关键信号（用于验证"不编造"） |
| expected_narrative_themes | T5 | 叙事主线应该涉及的方向 |
| expected_strengths | T6 / T7 | 应该被识别出的核心优势方向 |
| expected_mentors | T9 | 应该匹配到的导师 ID（正向） |
| anti_match_mentors | T9 | 不应该匹配到的导师 ID（反向） |

其余任务（T1/T3/T8/T10-T13）的 pass_criteria 是纯结构断言或 LLM Judge，不需要 case 提供锚点。

#### Golden Case 逻辑字段清单

```yaml
# 元信息
case_id: 唯一标识
description: 一句话描述该 case 测什么

# 覆盖维度标签
user_type: 职场转型 | 副业探索 | 应届生 | 成熟职场人
interview_difficulty: 流畅 | 低信号 | 自我矛盾
match_difficulty: 明确 | 模糊 | 反匹配

# 输入数据（二选一）
answers: 多轮对话回答列表（eval_scope 包含 S1 时提供）
profile_packet: 预制用户画像（eval_scope 不含 S1 时提供），需包含：
  - 用户基本信息（名称、角色、目标）
  - 5+ 高光时刻（每条含用户原文引用）
  - 能量观察
  - 矛盾标记（如有）

# 语义锚点
expected_signals: 用户确实提到的关键信号
expected_narrative_themes: 叙事主线应涉及的方向
expected_strengths: 应被识别的核心优势方向
expected_mentors: 应匹配的导师 ID 列表
anti_match_mentors: 不应匹配的导师 ID 列表

# 评测配置
eval_scope: 该 case 覆盖的场景列表 [S1, S2, S3]
llm_mode: rule | deepseek
```

> **⚠️ 实施前置依赖**：当前 ProfilePacket 的 basic_info / current_focus 是 untyped dict，HighlightMoment.evidence 无规范。构造 golden case 之前需要先修 schema，使字段结构与上述逻辑字段对齐。

### 现有 case 迁移

已有 5 个 case（`eval_cases/mentor_matching_cases.json` + `eval_cases/multi_turn_drift_cases.json`）需要：
1. 迁移到统一格式，补充覆盖维度标签和语义锚点字段
2. 补充 highlight_moments 到 5 条以上（当前部分 case 只有 1 条）
3. 修正 profile_packet 字段与代码 schema 的不一致

---

## Step 5 打分 Rubric

### 哪些任务需要 Rubric

13 个任务中，**7 个是纯确定性检查**（代码自动断言，不需要 Rubric），**6 个需要人或 LLM 判断**（需要 Rubric 统一评分标准）：

| 不需要 Rubric（自动检查） | 需要 Rubric（人/LLM 判断） |
|:---|:---|
| T1 引导充分表达（数量+非空） | T2 提取结构化信号（"不编造"判定） |
| T3 合理轮次完成（状态+轮次） | T5 叙事不编造（"有主线"判定） |
| T4 IntakeAgent 忠实抽取（非空+回溯） | T10 报告整体共鸣感 |
| T6 WorkplaceStrength 有依据（非空+分层） | T11 导师团话题性 |
| T7 CreatorStrength 有依据（非空+不承诺） | T12 可截图金句 |
| T8 ReportAssembler 映射一致（字段比对） | T13 报告视觉可分享性 |
| T9 导师匹配质量（结构+多样+ID 比对） | |

> Rubric 的正例/反例需要基于真实输出填写。当前先定框架（维度 + Pass/Fail 标准），跑完基线测试后用真实输出补充正例/反例。

### Rubric 详情

#### R1: 事实忠实度（服务 T2 "不编造"判定）

适用于所有需要判断"是否编造"的场景：T2 提取信号、T4 信息抽取、T5 叙事。

| 等级 | 标准 | 一票否决 |
|:---|:---|:---|
| Pass | 每条信息能在用户原文中找到明确出处（允许摘要，不允许添加用户未表达的事实） | - |
| Partial | 合理推理延伸，但用户未直接说过（如"喜欢写作" → "有内容创作倾向"） | - |
| Fail | 出现用户完全未提及的事实 | **是** |

正例/反例：待基线测试后用真实输出填充。

#### R2: 叙事主线性（服务 T5 "有主线"判定）

| 等级 | 标准 | 一票否决 |
|:---|:---|:---|
| Pass | 叙事有清晰主线，经历之间有因果或进化关系（"从 A 到 B 因为 C"） | - |
| Partial | 有主题归类，但经历之间没有叙事连接（"A、B、C 都属于 X 主题"） | - |
| Fail | 纯罗列信息点，无主题无主线（"关于 A…… 关于 B…… 关于 C……"） | 否 |

正例/反例：待基线测试后用真实输出填充。

#### R3: 报告共鸣感（服务 T10）

拆为两个子维度，各自独立打分：

**子维度 1：个性化程度**

| 等级 | 标准 |
|:---|:---|
| Pass | 报告含用户专属细节，换一个用户不能复用 |
| Partial | 有部分个性化，但大段落像通用模板 |
| Fail | 换任何用户都能用 |

**子维度 2：画像准确度**

| 等级 | 标准 |
|:---|:---|
| Pass | 报告描述的人和输入一致，没有偏离 |
| Partial | 大方向对但有细节偏离 |
| Fail | 描述的像另一个人 |

正例/反例：待基线测试后用真实输出填充。

#### R4: 传播性（服务 T11 + T12）

T11 和 T12 合并为传播性 Rubric，因为它们服务同一个北极星（分享率）。

**子维度 1：导师团惊喜感（T11）**

| 等级 | 标准 |
|:---|:---|
| Pass | 组合让人想说"这个有意思"——三位导师之间有反差或张力 |
| Partial | 合理但不意外 |
| Fail | 全是安全牌，无话题感 |

**子维度 2：金句转发欲（T12）**

| 等级 | 标准 |
|:---|:---|
| Pass | 看到想截图发朋友圈 |
| Partial | 还行但不会主动分享 |
| Fail | 无感，像机器生成的模板 |

正例/反例：待基线测试后用真实输出填充。

#### R5: 视觉可分享性（服务 T13，人工审查）

| 等级 | 标准 | 一票否决 |
|:---|:---|:---|
| Pass | 首页作为独立海报可读；昵称 + 导师名 + 天赋标签一屏可见；字体渲染正常无乱码 | - |
| Partial | 内容完整但布局拥挤，或字体大小不协调 | - |
| Fail | 乱码 / 截断 / 关键元素缺失，或首页不能独立阅读 | 否 |

---
