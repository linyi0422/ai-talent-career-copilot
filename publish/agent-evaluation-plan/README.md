# Agent Evaluation Plan Skill

`agent-evaluation-plan` 是一个面向产品级 AI Agent 评测方案的交互式 skill。它以 `Agent-Eval` 作为方法论内容来源，在内容层保持 Step 1–8 评测框架不变；在交互层借鉴 `workshop-facilitation` 的交互编排机制，包括会话入口、流程控制、进度可见性、决策点选项化与中断恢复；在主持层借鉴 `office-hours` 的主持策略，包括问题框架先行、阶段门槛、worked example 与产出物导向。它不直接一次性吐出一份泛化文档，而是像 workshop 一样按步骤引导用户完成业务目标定义、任务树拆解、指标体系设计、样本集设计、评分 Rubric、离线评测、线上监控和归因闭环，最终产出一份可执行、可评审、可复用的 evaluation plan。

这个 skill 适合三类场景：从零创建新的评测方案、基于已有上下文快速补全 evaluation 文档、在信息不完整时基于仓库内容做 best guess 草稿并标记待确认假设。默认工作方式支持 `Guided`、`Context dump`、`Best guess` 三种入口，并要求每个 step 明确 `Step goal`、`Step output`、`Step gate`、`Worked example` 和 `Done criteria`，避免退化为表单填写或被动记录。

## Interaction Model

这个 skill 采用两层模式设计：

- `会话入口层`
  - `Guided`
  - `Context dump`
  - `Best guess`
- `交互执行层`
  - `selection mode`
  - `confirmation mode`

### 会话入口层

这三种模式主要借鉴自 `superpower / workshop-facilitation` 的会话入口设计，用于决定一场 session 如何启动、信息从哪里进入、主持节奏如何建立。

- `Guided`
  - 适用于用户尚未整理好思路，需要逐步主持完成文档的场景
- `Context dump`
  - 适用于用户已经掌握较多上下文，希望先粘贴信息、再补缺口的场景
- `Best guess`
  - 适用于用户优先追求速度，希望先基于已有上下文生成草稿，再标记待确认假设的场景

### 交互执行层

这两种模式用于控制每一轮对话如何推进：

- `selection mode`
  - 默认执行模式
  - 用户主要通过选项选择、删改、合并和排序来推动每个 step
- `confirmation mode`
  - 仅用于 step 收口和阶段切换
  - 例如判断当前 step 是否满足 gate，是否进入下一步，是否接受最终整理结果

这种分层的原因是：

- `superpower / workshop-facilitation` 提供的是交互编排能力
- `office-hours` 提供的是主持策略能力
- `Agent-Eval` 提供的是评测方法论内容

因此，本 skill 不把 `Guided / Context dump / Best guess` 与 `selection mode / confirmation mode` 混为一层，而是将它们分别定义为 `会话入口策略` 和 `交互执行模式`。

## Repository Contents

- `SKILL.md`: skill 行为、提问流和输出规范
- `agents/openai.yaml`: skill 元数据
- `references/agent-eval.md`: 评测方法论参考
- `assets/agent-evaluation-plan-template.md`: skill 生成时使用的模板骨架
- `docs/agent-evaluation-plan-template.md`: 便于直接阅读和复用的公开模板文档

## Output

该 skill 的标准输出是一份完整的 Markdown `evaluation plan`，保留 `Step 1` 到 `Step 8` 的结构，并包含每一步的说明、填写项、参考项和输出物。
