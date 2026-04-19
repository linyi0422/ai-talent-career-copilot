# AI-Talent 审计诊断包

本目录是一次只读审计的落地结果。

目标不是重做项目设计，而是回答三个问题：

1. 这个项目目前做到哪一步了。
2. 真正卡在哪里。
3. 接下来如果要推进，优先级应该怎么排。

## 使用的 skill 视角

- `/retro`: 看进度与节奏
- `/review`: 看当前工作树是否可收口
- `/investigate`: 找真实根因
- `/plan-eng-review`: 看架构和验收闭环是否成立
- `/plan-ceo-review` `HOLD_SCOPE`: 看产品范围与实现是否对齐
- `/document-release`: 看文档和操作者路径是否漂移

## 先看结论

- 项目并没有卡在“核心能力做不出来”。
- 项目当前更像是“0-1 原型已经跑通，但仓库收口、操作者兼容性、文档可信度还没收束”。
- 最硬的阻塞不是模型效果，而是：
  - 重构结果还大量停留在未跟踪文件里
  - Windows PowerShell 写出的 BOM JSON 会直接打断 CLI 输入链路
  - `api-key` 没被忽略
  - PRD / DESIGN / README 对“当前已交付范围”的表述不一致

## 报告顺序

1. [01-progress-retro.md](./01-progress-retro.md)
2. [02-diff-ship-readiness.md](./02-diff-ship-readiness.md)
3. [03-blocker-root-cause.md](./03-blocker-root-cause.md)
4. [04-architecture-acceptance.md](./04-architecture-acceptance.md)
5. [05-scope-alignment.md](./05-scope-alignment.md)
6. [06-doc-operator-drift.md](./06-doc-operator-drift.md)
7. [99-synthesis-priority.md](./99-synthesis-priority.md)

## 证据目录

- [commands](./evidence/commands)
  - `git-status.txt`
  - `git-diff-stat.txt`
  - `git-diff-name-status.txt`
  - `git-log.txt`
  - `pytest.txt`
  - `cli-help.txt`
  - `workflow-help.txt`
  - `report-help.txt`
  - `workflow-health.txt`
  - `bom-repro.txt`
  - `api-key-check-ignore.txt`
- [artifacts](./evidence/artifacts)
  - `eval.json`
  - `full_eval.json`
  - `workflow.json`
  - `poster.svg`
  - `report.pdf`
  - `profile_ascii.json`

## 解释范围

- 这次审计新增了 `audit/`，因此后续的 `git status` 会把它算作未跟踪目录。
- 在讨论“项目自身是否收口”时，应把 `audit/` 和本次产生的临时产物视作审计噪音，不当作产品代码的一部分。
- 但即使排除这些审计产物，仓库本身仍然存在大量未跟踪的主线重构文件，这正是报告里的核心问题之一。
