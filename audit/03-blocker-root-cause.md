# 报告 03: Blocker Root Cause

Lens: `/investigate`

## Root Cause Hypothesis

项目当前的“卡住感”来自 3 条不同层级的问题叠加：

1. 核心实现已完成，但没有以干净的 Git 状态收口。
2. Windows 下的真实操作链路存在 BOM 兼容性缺口。
3. 产品与文档叙事保留了较强愿景表达，超过了当前已稳定交付的实现边界。

这三件事叠加后，会让一个实际上已经跑通的原型，表现得像“还没做完”。

## 症状 -> 根因

### 症状 A

仓库看起来像半成品：删除很多、未跟踪也很多。

根因：

- tracked world 和 actual world 发生分裂
- Git 里记录的是旧系统删除
- 文件系统里存在新系统实现，但它还没完整进 index

这解释了为什么：

- `pytest` 和 eval 能绿
- 但 `git diff` 仍然让人感觉项目没收束

### 症状 B

CLI 主链路明明能跑，但 Windows 操作者仍可能在最基础的 JSON 输入上翻车。

根因：

- `ai_talent/cli.py:206-207` 的 `_load_json` 强制使用 `encoding="utf-8"`
- Windows PowerShell 的 `Set-Content -Encoding UTF8` 会产生 BOM
- 结果是 JSON 解析直接报：
  `Unexpected UTF-8 BOM (decode using utf-8-sig)`

这不是理论风险，已经被复现。

参考：

- `evidence/commands/bom-input.json`
- `evidence/commands/bom-repro.txt`

### 症状 C

PRD / DESIGN / acceptance / README 混在一起时，很难一眼看清“当前到底交付到了哪”。

根因：

- `docs/acceptance.md` 和 `README.md` 把 poster 视为当前主线合同
- PRD 里同时保留了更强的产品愿景：
  - Xiaohongshu viral loop
  - unique ID / QR code
  - WeChat mini-program 导流
  - Headless Chrome / ReportLab fidelity 叙事
- 当前代码真实实现则是：
  - poster: SVG exporter
  - PDF: reportlab
  - 未看到分享分发机制

这会造成“合同型文档”和“愿景型文档”混用。

### 症状 D

工作树里有一个很具体但很低级的安全隐患：`api-key`。

根因：

- `.gitignore` 没覆盖它
- 项目没有把“本地秘密”和“代码树”彻底隔离

## 真正的 blocker 是什么

不是下面这些：

- 不是 graph 设计本身
- 不是 eval 框架本身
- 不是 poster 生成功能不存在
- 不是测试基础完全缺失

真正的 blocker 是：

### 1. 收口 blocker

新主线没有被清晰 landed，导致“项目状态不可读”。

### 2. 操作 blocker

Windows PowerShell BOM 使得最普通的 JSON 输入链路不稳定。

### 3. 信任 blocker

文档有愿景、有合同、有实现，但边界没有被明确区分。

## 根因链条

```text
重构完成
  -> 新主线主要存在于未跟踪文件
  -> Git 视角无法完整表达当前系统
  -> 项目看起来像没做完

CLI 已可用
  -> Windows PowerShell 默认写 BOM
  -> _load_json 只按 utf-8 读
  -> 最常见输入方式报错
  -> 操作者感觉系统不稳定

产品愿景仍保留在 PRD / DESIGN
  -> 文档叙事超过当前稳定交付
  -> 使用者不清楚什么是“现在”
  -> 项目看起来像 scope 漂移
```

## Investigate 结论

这是一个“收口与可信度问题”，不是一个“基础能力缺失问题”。

如果只看产品链路，项目已经能跑。

如果看仓库、操作者体验和文档可信度，项目还没到可放心交接的状态。
