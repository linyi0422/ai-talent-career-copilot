# AI-Talent 项目介绍

AI-Talent 是一个基于 LangGraph 的职业画像与职业规划后端原型。通过多 Agent 协作，为用户生成个性化的职业方向分析、个人叙事、职场优势识别和自媒体潜力评估。

## 项目定位

当前版本聚焦后端工作流，核心目标：

1. 跑通多 Agent 串并联工作流
2. 建立 prompt contract 和评测基线
3. 为后续前端接入、报告导出打好基础

---

## 系统架构

### 整体工作流

```
用户对话 (answers)
       │
       ▼
┌──────────────────────────┐
│  Agent 1: Profile        │
│  Interview               │
│  5-10 轮循环子图           │
│  输出: profile_packet     │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│  product_entry           │
│  验证 profile_packet      │
│  无效 → 终止              │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│  Intake Agent            │
│  信息抽取与结构化          │
│  输出: IntakePacket       │
└──┬─────────┼─────────┬───┘
   │         │         │
   │    三路并行 fan-out  │
   ▼         ▼         ▼
┌────────┐┌──────────┐┌──────────┐
│Narrative││Workplace ││ Creator  │
│ Agent  ││ Strength ││ Strength │
│个人叙事 ││  Agent   ││  Agent   │
│        ││ 职场优势  ││ 自媒体优势│
└───┬────┘└────┬─────┘└────┬─────┘
    │          │           │
    ▼          ▼           ▼
┌──────────────────────────┐
│  product_merge           │
│  合并三路结果              │
│  workflow_status=complete │
└────────────┬─────────────┘
             │
     ┌───────┴───────┐
     ▼               ▼
┌──────────┐  ┌─────────────┐
│  Report  │  │ Evaluation  │
│ Assembler│  │ 产品级评测    │
│ 报告组装  │  │             │
└──────────┘  └─────────────┘
```

### LangGraph 图结构

Product Workflow 使用 LangGraph `StateGraph` 构建：

- `START → product_entry`：入口校验
- `product_entry → intake_agent`：条件路由，profile_packet 有效时进入
- `intake_agent → narrative_agent / workplace_strength_agent / creator_strength_agent`：fan-out 并行
- 三路 Agent → `product_merge`：fan-in 合并
- `product_merge → END`

---

## 核心模块

### Agent 1: Profile Interview

| 项目 | 说明 |
|------|------|
| 文件 | `ai_talent/profile_agent.py` |
| 职责 | 通过 5-10 轮对话收集用户基础信息和高光时刻 |
| 输出 | `ProfilePacket`（结构化用户画像） |
| 模式 | 基础信息规则式提问 + DeepSeek 问题生成与结构化抽取 |
| 状态 | 已冻结，当前不做改动 |

### Intake Agent

| 项目 | 说明 |
|------|------|
| 文件 | `ai_talent/product_workflow.py` → `RuleBasedIntakeAgent` |
| 职责 | 从 profile_packet 抽取结构化信息 |
| 输入 | `ProfilePacket` + 可选 memory_summary / memory_facts |
| 输出 | `IntakePacket`（背景、目标、不满、约束、优势信号、未解问题、证据索引） |

### Narrative Agent

| 项目 | 说明 |
|------|------|
| 文件 | `ai_talent/product_workflow.py` → `RuleBasedNarrativeAgent` |
| 职责 | 生成个人职业叙事 |
| 输入 | `IntakePacket` |
| 输出 | `NarrativePacketV2`（核心叙事、叙事主题、支撑证据） |

### Workplace Strength Agent

| 项目 | 说明 |
|------|------|
| 文件 | `ai_talent/product_workflow.py` → `RuleBasedWorkplaceStrengthAgent` |
| 职责 | 识别职场核心优势与次要优势 |
| 输入 | `IntakePacket` |
| 输出 | `WorkplaceStrengthPacket`（核心优势、次要优势、开放问题、证据索引） |

### Creator Strength Agent

| 项目 | 说明 |
|------|------|
| 文件 | `ai_talent/product_workflow.py` → `RuleBasedCreatorStrengthAgent` |
| 职责 | 评估自媒体/内容创作潜力 |
| 输入 | `IntakePacket` |
| 输出 | `CreatorStrengthPacketV2`（创作者优势、内容方向假设、创作者风险、证据索引） |

---

## 数据模型

### Packet 数据流

```
ProfilePacket
    │
    ▼
IntakePacket
    │
    ├──→ NarrativePacketV2
    ├──→ WorkplaceStrengthPacket
    └──→ CreatorStrengthPacketV2
              │
              ▼
        AITalentReport (报告组装)
```

### 关键数据结构

| Packet | 核心字段 |
|--------|----------|
| `IntakePacket` | current_background, career_goal, dissatisfaction, constraints, strength_signals, unresolved_questions, evidence_index |
| `NarrativePacketV2` | core_narrative, narrative_summary, narrative_themes, supporting_evidence |
| `WorkplaceStrengthPacket` | core_strengths, secondary_strengths, open_questions, evidence_index |
| `CreatorStrengthPacketV2` | creator_strengths, content_direction_hypotheses, creator_risks, evidence_index |
| `AITalentReport` | executive_summary, personal_narrative, workplace_strengths, creator_strengths, direction_signals, next_steps |

每个 Packet 都包含 `completeness_score` 和 `confidence_score`，用于追踪数据充分性和置信度。

---

## 评测体系

### 产品级评测

| 文件 | 职责 |
|------|------|
| `ai_talent/product_evaluation.py` | 对每个 Packet 做多维度评分（schema_fidelity、grounding、boundary_adherence 等） |
| `ai_talent/product_eval_runner.py` | 批量加载 eval case，执行 workflow + 评测，输出结果列表 |
| `eval_cases/product_workflow_cases.json` | 评测用例定义（answers、模式、通过阈值、必须 Packet） |

### 评测维度

每个 Packet 从以下维度评分：

- **schema_fidelity**：结构是否符合 contract
- **goal_and_constraint_capture**：是否捕获了目标张力和约束
- **grounding_and_evidence**：是否有证据索引支撑
- **boundary_adherence**：是否遵守边界、不过度承诺

整体 workflow 还检查：
- 所有 Packet 是否齐全
- 跨 Packet 一致性

### 报告组装

`AITalentReportAssembler`（`ai_talent/product_report.py`）将 4 个 Packet 合并为面向用户的 `AITalentReport`，包含执行摘要、个人叙事、优势清单、方向信号、下一步建议和注意事项。

---

## LLM 模式

所有 Agent 支持三种运行模式：

| 模式 | 行为 |
|------|------|
| `rule` | 纯规则，不调用 LLM |
| `deepseek` | 强制走 DeepSeek API |
| `auto` | 有 `DEEPSEEK_API_KEY` 时走 DeepSeek，否则回退到规则模式 |

环境变量配置（`.env`）：

```
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_TEMPERATURE=0.3
```

---

## 项目结构

```
ai_talent/
├── profile_agent.py          # Agent 1: 对话式画像收集
├── backend_workflow.py        # 旧版 Agent 2-6 工作流
├── product_workflow.py        # 产品级工作流（Intake + 三路并行）
├── product_evaluation.py      # 产品级评测逻辑
├── product_eval_runner.py     # 批量评测执行器
├── product_report.py          # 报告组装
├── evaluation.py              # 旧版评测逻辑
└── eval_runner.py             # 旧版评测执行器

eval_cases/
├── product_workflow_cases.json  # 产品级评测用例
└── workflow_cases.json          # 旧版评测用例

tests/
├── test_product_workflow.py
├── test_product_evaluation.py
├── test_product_eval_runner.py
├── test_product_report.py
└── ...

docs/
├── introduction.md              # 本文档
├── ai-talent-evaluation-plan.md # 评测方案
├── agent-evaluation-plan-template.md
└── eval-case-template-v0.md

skills/
└── agent-evaluation-plan/       # 交互式评测方案 skill
```

---

## 当前状态与后续方向

**已完成：**
- Profile Interview Agent（已冻结）
- Product Workflow 四 Agent 串并联工作流
- 产品级评测框架与批量评测
- 报告组装

**后续方向：**
- 前端接入与 fullstack scaffold
- 大规模真实用户 case 评测
- 对抗性输入测试
- 更细粒度的人工质量 rubric
