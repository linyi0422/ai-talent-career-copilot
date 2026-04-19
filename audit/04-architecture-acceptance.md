# 报告 04: Architecture And Acceptance

Lens: `/plan-eng-review`

## 总结判断

架构主线已经成立，Acceptance baseline 也基本被满足。

换句话说：

- 这不是“架构还没定”的项目。
- 这是“架构已经落地到可运行程度，但工程收口和 operator-hardening 还不够”的项目。

## 已验证的架构主线

从文件结构与运行结果看，新的工程切分已经清晰存在：

- `ai_talent/graphs/`
  - `profile_interview.py`
  - `talent_workflow.py`
- `ai_talent/schemas/`
  - `profile.py`
  - `workflow.py`
  - `report.py`
  - `eval.py`
- `ai_talent/services/`
  - `llm.py`
  - `mentors.py`
  - `trace_recorder.py`
  - `trace_store.py`
- `ai_talent/reporting/`
  - `assembler.py`
  - `pdf.py`
  - `poster.py`
- `ai_talent/eval/`
  - `checks.py`
  - `runner.py`
  - `health.py`

这与 `docs/architecture.md` 描述的 graph-first 结构是对得上的。

## Acceptance Matrix

| 合同项 | 预期 | 实际证据 | 判断 |
| --- | --- | --- | --- |
| S1 Interview | answers -> `ProfilePacket` | tests + eval 通过 | PASS |
| S2 Workflow | `ProfilePacket` -> workflow packets + `AITalentReport` | `workflow.json` 已生成 | PASS |
| S3 Display | `AITalentReport` -> poster artifact | `poster.svg` 已生成 | PASS |
| T1-T9 | 结构验收 gates | `workflow_cases`、`full_pipeline_cases` 全部通过 | PASS |

参考证据：

- `evidence/artifacts/eval.json`
- `evidence/artifacts/full_eval.json`
- `evidence/artifacts/workflow.json`
- `evidence/artifacts/poster.svg`
- `evidence/commands/workflow-health.txt`

## 为什么说“Acceptance 已成立”

因为 acceptance 文档关心的是：

- 主线输入输出合同是否保持
- `T1-T9` 是否通过
- poster 是否能通过项目入口真实生成

这三件事，目前都有证据支持。

## 仍然存在的工程缺口

### 1. Acceptance 没覆盖 Windows operator reality

当前 acceptance 证明了“系统逻辑正确”，但没证明“操作者在 Windows PowerShell 上自然地喂 JSON 也能成功”。

这正是 `bom-repro.txt` 暴露出来的盲点。

### 2. Acceptance 没覆盖仓库可读性

Acceptance 可以通过，但仓库仍然处于：

- 大量 tracked 删除
- 大量 untracked 新主线文件

这意味着“产品验收通过”并不等于“工程交付完成”。

### 3. Health check 的信息密度偏低

当前 `health workflow` 的输出只有：

```text
overall=10.0
present_packets: intake_packet, mentor_matching_packet
```

它能提供一个 smoke-style 信号，但还不足以承担更深入的 release confidence。

这不是 blocker，但说明 health 还偏轻量。

## 工程经理视角结论

如果问题是：

> 架构是不是还没锁定？

答案是否。

如果问题是：

> 这个原型是否已经达到 acceptance baseline？

答案是是。

如果问题是：

> 是否已经具备稳定交付和稳定操作者体验？

答案是还没有。

## 本报告结论

架构与 acceptance 不是当前主 blocker。

当前 blocker 更靠后：

- landing
- operator compatibility
- docs trust
