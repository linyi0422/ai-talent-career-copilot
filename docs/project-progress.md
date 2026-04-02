# AI-Talent 项目进度盘点

> 审阅日期：2026-04-02
>
> 审阅范围：`README.md`、`docs/`、`ai_talent/`、`eval_cases/`、`examples/`、`tests/`

## 一句话结论

AI-Talent 已经完成一版可运行的后端原型，当前最成熟的是“多 Agent 后端工作流 + packet 输出 + 报告组装 + 基线评测”这条链路；前端产品化、真实用户验证和线上评测体系还没有进入完成态。

## 当前完成度判断

- 后端原型完成度：约 75% 到 85%
- 面向用户的产品化完成度：约 35% 到 45%

说明：

- 上述判断是基于当前仓库代码、文档、样例和测试结果的工程判断，不是商业发布结论。
- 当前仓库更接近“可持续迭代的后端原型”，还不是“可直接对外售卖的完整产品”。

## 已完成部分

### 1. Profile Interview Agent 已成型

- 已有对话式采集流程，支持 5 到 10 轮问答。
- 支持规则模式和 DeepSeek 模式。
- 能输出结构化 `profile_packet`，作为后续工作流入口。
- 当前状态是“已冻结”，说明这一层暂时不是本轮迭代重点。

对应文件：

- `ai_talent/profile_agent.py`
- `examples/profile_agent_demo.py`
- `tests/test_profile_agent.py`

### 2. 旧版 Backend Workflow 已跑通

- 已实现 Agent 2 到 Agent 6 的串并联后端工作流。
- 能产出 `psych_packet`、`career_packet`、`narrative_packet`、`creator_packet`、`summary_packet`。
- 已具备并行分支、基础边界控制和导出用汇总包。

对应文件：

- `ai_talent/backend_workflow.py`
- `ai_talent/evaluation.py`
- `ai_talent/eval_runner.py`
- `tests/test_backend_workflow.py`
- `tests/test_evaluation.py`
- `tests/test_eval_runner.py`

### 3. 新版 Product Workflow 已落地

- 已从旧版多 Agent 输出，收束为更产品化的四类 packet：
  - `intake_packet`
  - `narrative_packet_v2`
  - `workplace_strength_packet`
  - `creator_strength_packet_v2`
- 已实现 Intake 后三路并行 fan-out，再统一 merge 的 LangGraph 主链。
- 已支持 `rule` / `deepseek` / `auto` 三种模式。
- 已补上报告组装与批量评测入口。

对应文件：

- `ai_talent/product_workflow.py`
- `ai_talent/product_report.py`
- `ai_talent/product_evaluation.py`
- `ai_talent/product_eval_runner.py`
- `eval_cases/product_workflow_cases.json`
- `examples/full_pipeline_demo.py`
- `tests/test_product_workflow.py`
- `tests/test_product_report.py`
- `tests/test_product_evaluation.py`
- `tests/test_product_eval_runner.py`

### 4. 产品级评测方案已经开始成形

- 已有基线评测代码，可以对 packet 结构、证据挂载、边界遵守和跨 packet 一致性做基础检查。
- 已有 `docs/ai-talent-evaluation-plan.md`，把业务目标、任务树、rubric、离线评测和线上监控框架先搭起来了。
- 已有评测样例与 full pipeline demo，可用于继续扩样和回归验证。

## 已验证结果

2026-04-02 在仓库根目录执行：

```powershell
python -m unittest discover -s tests -v
```

结果：

- 共运行 24 个测试用例
- 全部通过
- 当前规则模式下，Profile Agent、旧版 backend workflow、新版 product workflow、report assembler、eval runner 均可跑通

这说明项目当前的主要价值不是“概念设计”，而是已经具备了可运行、可测试、可继续迭代的工程基线。

## 当前迭代重点

从工作区状态看，本轮开发重心明显集中在 `product_*` 相关模块：

- `ai_talent/product_workflow.py`
- `ai_talent/product_evaluation.py`
- `ai_talent/product_eval_runner.py`
- `ai_talent/product_report.py`
- `docs/introduction.md`
- `docs/ai-talent-evaluation-plan.md`
- `eval_cases/product_workflow_cases.json`
- `examples/full_pipeline_demo.py`
- 对应测试文件

这说明项目已经从“旧版 Agent 2-6 工作流验证”进一步转向“更适合产品交付的统一 packet 结构和评测框架”。

## 尚未完成的部分

### 1. 还没有前端或 fullstack scaffold

- 当前仓库核心仍是后端原型。
- 没有用户可直接使用的前端界面。
- 报告消费、分享、复用和交互体验尚未真正落地。

### 2. 评测更多是基线，不是产品级充分验证

- 当前测试重点是工程正确性。
- 还缺真实用户 case 的规模化验证。
- 还缺更强的对抗输入测试。
- 还缺更细的人工质量 rubric 和人工评审闭环。

### 3. 线上监控与发布标准仍在文档阶段

- `docs/ai-talent-evaluation-plan.md` 目前仍是 `drafting` 状态。
- 报告理解率、分享率、负反馈率、风险投诉率等指标还没有真实线上埋点或监控实现。

### 4. 当前仍不适合直接当作对外成品发布

- 可以作为内部原型和迭代底座继续推进。
- 但还不适合作为完整消费级产品直接交付。

## 当前风险

- 文档体系刚开始收口，后续仍需要持续同步代码与文档索引。
- 评测样本数量仍然有限，容易出现“本地样例表现稳定，但泛化能力未知”的情况。
- DeepSeek 模式虽然接好了接口路径，但真正稳定性仍取决于真实调用和更多失败样例。

## 建议的下一阶段

### 优先级 1：把 Product Workflow 做成默认主链

- 继续围绕 `product_workflow` 扩样本、修规则、补 prompt contract。
- 明确旧版 backend workflow 和新版 product workflow 的定位边界，避免双轨长期并存。

### 优先级 2：补强评测数据集

- 增加真实转型类、运营类、设计类、应届生类样本。
- 增加模糊表达、矛盾表达、信息缺失、过度乐观等对抗样本。
- 建立更稳定的人工 review 基线。

### 优先级 3：接前端或最小可用展示层

- 至少需要一个最小 UI，把输入、结果展示、报告导出和分享摘要串起来。
- 否则当前成果仍主要停留在工程验证层。

### 优先级 4：定义发布门槛

- 把离线评测通过门槛、风险 veto 条件、上线后监控指标正式落到流程里。
- 从“能跑”升级到“可控地发布”。

## 现阶段定位建议

当前最合理的项目定位是：

“一个已经完成后端主链和基线评测的 AI 职业画像原型，适合继续做产品化收敛，不适合现在就宣称已经完成全栈产品交付。”
