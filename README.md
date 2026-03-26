# AI-Talent

一个基于 LangGraph 的职业画像与职业规划后端原型。

当前版本先完成后端工作流，重点是把 5 个核心 Agent 跑通，并为后续前端接入、导出报告和 gstack 测评打好基础。

## 当前工作流

```text
Agent 1 Profile Interview
  -> profile_packet
  -> Agent 2 Psychological Analysis
  -> psych_packet
  -> parallel(
       Agent 3 Career Planning,
       Agent 4 Personal Narrative,
       Agent 5 Creator Potential
     )
  -> Agent 6 Summary Agent
```

说明：
- Agent 3 / 4 / 5 是并行推荐分支
- Summary Agent 仅用于导出总结，不作为前端主展示面板
- Agent 1 已冻结，当前重点在后端主链和评测

## 已实现内容

### Agent 1: Profile Interview

文件：
- `ai_talent/profile_agent.py`
- `examples/profile_agent_demo.py`
- `tests/test_profile_agent.py`

能力：
- 基础信息规则式提问
- 高光时刻启发式提问
- 5-10 轮 LangGraph 循环子图
- DeepSeek 问题生成与结构化抽取

### Backend Workflow: Agent 2-6

文件：
- `ai_talent/backend_workflow.py`
- `tests/test_backend_workflow.py`

能力：
- Agent 2 心理画像分析
- Agent 3 职业规划
- Agent 4 个人叙事
- Agent 5 自媒体潜力
- Agent 6 导出总结
- Agent 3 / 4 / 5 并行执行
- `rule` / `deepseek` / `auto` 三种模式

### Evaluation

文件：
- `ai_talent/evaluation.py`
- `ai_talent/eval_runner.py`
- `eval_cases/workflow_cases.json`
- `tests/test_evaluation.py`
- `tests/test_eval_runner.py`

能力：
- 单 packet 合同检查
- 整体 workflow 完成度检查
- 并行分支输出检查
- 跨 Agent 一致性启发式检查
- 基于 Anthropic 公开评测思路的基线评测框架

## LLM 模式

后端和 Agent 1 都支持：
- `rule`: 纯规则
- `deepseek`: 强制走 DeepSeek
- `auto`: 有 `DEEPSEEK_API_KEY` 时走 DeepSeek，否则回退到规则模式

## 环境变量

在项目根目录创建 `.env`：

```env
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_TEMPERATURE=0.3
```

项目会自动读取根目录 `.env`。

## 运行方式

### 1. 运行 Agent 1 对话 Demo

```powershell
python examples/profile_agent_demo.py
```

### 2. 运行后端评测 Demo

```powershell
python examples/backend_eval_demo.py
```

### 3. 批量运行评测样例

```powershell
python examples/run_eval_cases.py
```

### 4. 跑测试

```powershell
python -m unittest discover -s tests -v
```

## 当前评测范围

当前测试通过的重点是工程正确性，不是最终产品质量。

已覆盖：
- graph 可以完整结束
- 所有 packet 都会产出
- Agent 3 / 4 / 5 并行分支都能返回结果
- Agent 2 天赋标签严格来自固定 30 词词库，且只输出 top 5
- Summary Agent 产出导出用 summary packet

尚未覆盖：
- 大规模真实用户 case
- 更强的对抗性输入
- 更细的人工质量 rubric
- Agent 1 高质量抽取的充分评测

## 文档

- `docs/agents.md`: 各 Agent 职责、边界、输入输出
- `docs/prompts.md`: Agent 2-6 的 prompt contract
- `docs/evaluation.md`: 评测标准与评测方法
- `docs/agent-evaluation-plan-template.md`: 基于 Agent-Eval 的产品级评测模板
- `docs/agent-1-implementation.md`: Agent 1 的实现说明
- `docs/discussion-to-engineering.md`: 从讨论到工程设计的转换说明

## Skills

- `skills/agent-evaluation-plan/`: 交互式评测方案 skill 源文件，用于一步步提问并生成产品级 AI Agent evaluation plan

## 当前状态

当前仓库重点是：
- 先把后端工作流跑通
- 先把提示词和评测基线建立起来
- 后续再接前端和 fullstack scaffold
