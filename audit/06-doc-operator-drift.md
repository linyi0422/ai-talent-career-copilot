# 报告 06: Doc And Operator Drift

Lens: `/document-release`

## 核心结论

当前最大的文档问题不是“完全错误”，而是“文档类型混用”。

当前最大的操作者问题不是“命令都跑不起来”，而是“默认 Windows 路径上存在真实坑点”。

## 文档状态盘点

| 文件 | 状态 | 说明 |
| --- | --- | --- |
| `README.md` | Partial | 基本命令可用，但对 poster 主线的强调不如 acceptance 明确 |
| `docs/acceptance.md` | Current | 最贴近当前已交付合同 |
| `docs/architecture.md` | Current | 与当前 graph-first 结构基本一致 |
| `docs/ai-talent-evaluation-plan.md` | Current but dense | 仍是主合同之一，但更偏内部合同文档 |
| `PRD.md` | Aspirational | 明显混入未来产品叙事 |
| `DESIGN.md` | Aspirational | 保留方向性，但不等于当前视觉交付 |

## 具体漂移点

### 1. README 把 poster 定位得不够“主线”

证据：

- `README.md:7` 明确说 poster rendering 是当前 mainline contract 的一部分
- 但 CLI 示例段落主要展示的是：
  - interview
  - workflow
  - eval
  - `report pdf`

缺失点：

- 没有展示 `report poster`
- 没有展示 `workflow run --poster-output`

这会让新操作者默认认为 PDF 更重要，而不是 poster。

### 2. PRD 的 rendering 叙事与当前实现不一致

证据：

- `PRD.md:57` 写的是 `Headless Chrome/ReportLab`
- 当前实现是：
  - `ai_talent/reporting/poster.py` 导出 SVG
  - `ai_talent/reporting/pdf.py` 负责 PDF

这不是小措辞问题，而是“渲染策略描述”层面的不一致。

### 3. 操作者默认 JSON 路径在 Windows 上会踩 BOM

证据：

- `ai_talent/cli.py:206-207`
  - `_load_json`
  - `json.loads(path.read_text(encoding="utf-8"))`
- `bom-repro.txt` 证明：
  - 用 PowerShell `Set-Content -Encoding UTF8` 写出的输入文件
  - 会触发 `Unexpected UTF-8 BOM`

影响：

- Windows 用户非常容易踩中
- 且这个错误不是业务错误，而是输入层错误，挫败感很强

### 4. 敏感文件没有被文档和 ignore 规则一起兜住

证据：

- `api-key-check-ignore.txt` = `not-ignored`
- 未看到文档里对本地 secrets 的明确隔离方案

影响：

- 操作者风险高
- 仓库可信度下降

### 5. 测试通过但本地缓存权限警告暴露了环境粗糙度

证据：

- `pytest.txt` 中存在 `.pytest_cache` 权限警告

影响：

- 不影响当前测试结果
- 但会影响操作者对“环境是否稳定”的判断

## 为什么这是“operator drift”

因为代码作者知道怎么跑，不代表新操作者也会自然跑通。

当前 drift 体现在：

- 文档没有把“最稳妥的操作路径”写成默认路径
- CLI 对 Windows 默认写文件方式不够宽容
- 文档对当前主线产物的引导顺序不够清晰

## Document-release 视角结论

文档层面需要做的，不是大改产品方向，而是分层：

- README 说“现在怎么用”
- acceptance / evaluation plan 说“当前合同是什么”
- PRD / DESIGN 明确标注“哪些是 vision，哪些不是当前交付”

操作者层面需要做的，不是重构 CLI，而是补足最明显的兼容性和 hygiene 缺口。
