# 报告 02: Diff Ship Readiness

Lens: `/review`

## Ship Readiness Verdict

结论：`DONE_WITH_CONCERNS`

更准确地说：

- 产品闭环已经具备“可演示”和“可验证”条件。
- 但当前工作树不具备“可安全提交、可清晰 review、可直接 ship”的条件。

## Scope Check

- Intent:
  把旧的 agent-style / workflow-style 实现，重构成 graph-first、schema-first、service-thin 的 0-1 原型主线。
- Delivered:
  新主线已经写出来并能跑，但它大量存在于未跟踪文件中；tracked diff 主要展示的是旧文件删除，而不是“最终新系统长什么样”。
- Scope Check:
  `DRIFT DETECTED`

这里的 drift 不是“做多了别的功能”，而是“Git 里展示出来的 scope 和实际落地的 scope 不一致”。

## 主要发现

### 1. [High] 当前 diff 无法完整表达真实交付内容

证据：

- `git diff --stat` 显示的是大规模删除旧文件
- `git status` 同时显示新 `ai_talent/graphs`, `schemas`, `services`, `reporting`, `eval`, `runtime` 等为未跟踪

影响：

- Reviewer 很难从 diff 直接判断“新主线是否完整”
- 很难做干净的 PR 评审
- 一旦切换机器或误操作，真实实现与 Git 历史的对应关系会变弱

这不是代码质量问题，是 landing 质量问题。

### 2. [High] 敏感文件 `api-key` 未被忽略

证据：

- `git ls-files --others --exclude-standard` 包含 `api-key`
- `api-key-check-ignore.txt` 结果为 `not-ignored`

影响：

- 误提交风险真实存在
- 就算当前还没提交，这也会持续污染工作树和 review 视野

### 3. [Medium] 工作树噪音会掩盖真正的产品变更

证据：

- 未跟踪文件里既有主线实现，也有 `legacy/`, `legacy_backup/`, `output_tmp/`, `workshop-facilitation.skill`
- 这次审计额外新增了 `audit/`，但即使排除 `audit/`，仓库本身仍然有大量噪音

影响：

- 操作者很难区分“要保留的主线新结构”和“只是临时参考/产物/备份”
- 后续提交时容易把不该进主线的内容一起打包

### 4. [Medium] 现有分支位于 `main`

证据：

- `git status` 显示 `## main...origin/main`

影响：

- 这意味着大重构直接压在主分支工作树上
- 对大规模删除/新增并存的变更来说，这会放大误提交和误覆盖风险

## Ready / Not Ready 分界

### 已经 ready 的部分

- Interview / workflow / report / poster 闭环本身
- 基础 tests
- 基础 eval gates

### 还不 ready 的部分

- Git 层面的可读性
- 提交层面的安全性
- 评审层面的范围清晰度

## `/review` 视角下的结论

如果这是一个待合并分支，我不会说“实现没完成”。

我会说：

> 实现主体已经在，但当前 diff 不足以安全表达它。项目卡的不是产品功能，而是“把真实实现 cleanly landed”的最后一步。
