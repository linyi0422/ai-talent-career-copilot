# 报告 01: Progress Retro

Lens: `/retro`

## 一句话结论

AI-Talent 已经越过了“概念验证”阶段，进入“可运行原型已经成立，但仓库和操作者路径还没收口”的阶段。

## 证据摘要

- 提交历史只有 3 个主提交：
  - `72a0dee feat: add AI Talent evaluation framework and agent evaluation skill`
  - `5e3c151 feat: add product workflow reporting and eval cases`
  - `ce46091 fix: replace publish gitlink with tracked files`
- 当前 tracked diff 呈现的是一次大替换：
  - `38 files changed, 489 insertions(+), 12823 deletions(-)`
- 自动化信号是正向的：
  - `pytest`: `18 passed, 1 warning`
  - `workflow_cases`: 2 个 case 全部 `T1-T9 PASS`
  - `full_pipeline_cases`: 2 个 case 全部 `T1-T9 PASS`
- 端到端主线也能产物化：
  - 生成了 `workflow.json`
  - 生成了 `poster.svg`
  - 生成了 `report.pdf`
  - `health workflow` 输出 `overall=10.0`

参考证据：

- `evidence/commands/git-log.txt`
- `evidence/commands/git-diff-stat.txt`
- `evidence/commands/pytest.txt`
- `evidence/artifacts/eval.json`
- `evidence/artifacts/full_eval.json`
- `evidence/artifacts/workflow.json`

## 当前阶段判断

| 维度 | 现状 | 判断 |
| --- | --- | --- |
| 核心 graph-first 重构 | 新 `graphs/`, `schemas/`, `services/`, `reporting/`, `eval/` 已成形 | 基本完成 |
| Interview -> workflow -> report -> poster 闭环 | 已能跑通 | 已完成 |
| 自动化回归 | 有基础测试和 eval | 已完成 |
| 仓库收口 | tracked/untracked 状态高度分裂 | 未完成 |
| Windows 操作者路径 | 存在 BOM 输入兼容性洞 | 未完成 |
| 文档可信度 | 合同文档、README、PRD、DESIGN 之间存在不同步 | 未完成 |

## 为什么“看起来像卡住”

因为这不是一个“功能没做出来”的卡住，而是一个“已经做出来，但还没有被干净地 landed”的卡住。

外部感知会被下面几个信号误导：

- `git status` 里出现大量删除与大量未跟踪文件，容易让人误以为项目仍在半成品状态。
- README / PRD / DESIGN 里混杂“当前合同”和“未来愿景”，让操作者不容易判断什么已经交付。
- Windows 下存在真实输入兼容性问题，导致“你明明已经能跑通的链路”在日常操作里仍然会断。

## Retro 视角下的进度定义

如果把项目进度拆成四段：

1. 概念和结构设计
2. 可运行原型
3. 可稳定交付
4. 可持续演进

那么 AI-Talent 当前已经明显完成了第 2 段，大约处在第 2.5 段，距离第 3 段还差最后一层工程收口。

## 本报告输出

从 `/retro` 的视角看，项目不是“停滞”，而是“完成了核心闭环，卡在收口层”。

接下来的报告会把这个“收口层”具体拆开：

- 仓库为什么不容易 land
- 操作者为什么会踩坑
- 文档为什么让人觉得范围不稳
