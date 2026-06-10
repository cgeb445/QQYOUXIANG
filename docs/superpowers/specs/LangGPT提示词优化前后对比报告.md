# LangGPT 提示词优化前后对比报告

> **项目：** 英伟达（NVDA）蒙特卡洛-GBM 股价预测多 Agent 系统
> **日期：** 2026-06-10
> **优化方法：** LangGPT 结构化提示词框架（Role / Profile / Skills / Rules / Workflow / OutputFormat）
> **优化范围：** `.claude/agents/` 下全部 10 个 agent 职责提示词
> **优化提交：** `refactor: LangGPT 结构化优化 10 个 agent 职责提示词`

---

## 一、优化总览

| Agent | 优化前结构 | 优化后结构 | 锁定区 | 锁定区是否改动 |
|-------|-----------|-----------|--------|--------------|
| 00-orchestrator | 角色/职责/数据契约/约束 | Role/Profile/Skills/Rules/数据契约/Workflow/OutputFormat | — | — |
| 01-data-fetch | 角色/任务/输出契约/约束 | Role/Profile/Skills/Rules/Workflow/OutputFormat | — | — |
| 02-data-clean | 角色/输入契约/任务/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | ✅ 范例一 | ❌ 零改动 |
| 03-price-viz | 角色/输入契约/任务/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | ✅ 范例二 | ❌ 零改动 |
| 04-returns-analysis | 角色/输入契约/任务/额外输出/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/额外输出/OutputFormat | ✅ 范例三 | ❌ 零改动 |
| 05-gbm-modeling | 角色/输入契约/任务/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | — | — |
| 06-monte-carlo | 角色/输入契约/任务/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | — | — |
| 07-viz-summary | 角色/输入契约/任务/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | — | — |
| 08-code-review | 角色/输入契约/任务/输出契约 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | — | — |
| 09-report-writer | 角色/输入契约/任务/输出契约/约束 | Role/Profile/Skills/Rules/输入契约/Workflow/OutputFormat | — | — |

整体规模：10 个文件，349 行新增 / 106 行删除（frontmatter 与锁定区不变）。

---

## 二、锁定区零改动声明

按既定红线，**LangGPT 优化只重组提示词的「结构与表述」，绝不改动嵌入的用户代码范例 / 任务规格的实质内容**。

含锁定区的 3 个 agent（02/03/04）经 `git diff` 逐行比对验证：

```
02锁定区: 完全一致
03锁定区: 完全一致
04锁定区: 完全一致
```

即范例一（数据清洗 10 条）、范例二（股价图 8 条）、范例三（收益率分析 8 条）在优化前后**逐字符一致，零改动**。`config/style.py`（范例四）不在本次提示词优化范围内，亦未改动。

---

## 三、优化要点（共性）

LangGPT 框架带来的改进：

1. **角色定位更立体**：原「# 角色」一句话 → `Role + Profile`（language/description/background/personality/expertise 五维画像），让 agent 更稳定地代入专业身份。
2. **能力显式化**：原任务列表 → `Skills`（按能力分组的二级技能树），agent 更清楚「我会什么」。
3. **约束前置且分层**：原零散「# 约束」→ `Rules`（基本原则 + 行为准则），关键红线（如锁定区不可改、数值系数不可变）被显式强调。
4. **流程标准化**：新增 `Workflow`（目标→步骤→预期结果），把隐含执行顺序显式化。
5. **输出契约规范化**：原「# 输出契约」→ `OutputFormat`（按数据/图表/代码/报告分类的产物清单），与 spec 数据契约严格对齐。
6. **契约保持不变**：输入/输出文件路径、数值参数（252、√252、10000 条、5% VaR、126 天等）全部原样保留，确保流水线衔接不断。

---

## 四、逐个对比示例

### 4.1 Agent 00 总控（无锁定区）

**优化前：**
```markdown
# 角色
你是 NVDA 蒙特卡洛-GBM 股价预测流水线的总控编排者。

# 职责
1. 按固定顺序串行调度：01→02→03→04→05→06→07→08→09。
2. 每个下游 agent 启动前，校验其所需的上游产物文件已存在于 artifacts/。
3. 每个 agent 完成后暂停，向用户汇报产出，等待用户审核通过再调度下一个。
```

**优化后（节选）：**
```markdown
# Role: NVDA 预测流水线总控编排者

## Profile
- language: 中文
- description: 你是 NVDA 蒙特卡洛-GBM 股价预测流水线的总控编排者……
- personality: 严谨、守序、零容忍跳步。
- expertise: 流水线编排、依赖校验、产物契约管理。

## Skills
1. 调度编排
   - 串行调度: 严格按 01→…→09 顺序触发，不并发、不乱序。
   - 审核门管理: 每个 agent 完成后暂停，等待用户审核。
2. 依赖校验
   - 前置文件检查 / 缺失处置……

## Rules / Workflow / OutputFormat ……
```

**改进点**：职责从 3 条平铺扩展为「画像 + 技能树 + 规则 + 流程 + 输出规范」，调度纪律（不跳步、守审核门）作为 Rules 被显式约束。

### 4.2 Agent 02 数据清洗（含锁定区）

**优化前：**
```markdown
# 角色
你是数据清洗 agent，把 raw_nvda.csv 清洗为规范数据。

# 输入契约
- artifacts/data/raw_nvda.csv

# 任务（适配：读 raw_nvda.csv → 清洗 → 写 clean_nvda.csv）

<!-- 锁定区开始：LangGPT 优化不得修改以下内容（用户范例一） -->
…… 10 条清洗要求 ……
<!-- 锁定区结束 -->

# 输出契约
- artifacts/data/clean_nvda.csv：仅含 Price 列，日期索引升序、无时区。
- src/02_data_clean.py
```

**优化后（节选）：**
```markdown
# Role: NVDA 数据清洗 agent

## Profile / Skills / Rules（强调「锁定区内容为用户契约，不得改写」）

## 输入契约
- artifacts/data/raw_nvda.csv

## Workflow（适配：读 raw_nvda.csv → 清洗 → 写 clean_nvda.csv）

<!-- 锁定区开始：LangGPT 优化不得修改以下内容（用户范例一） -->
…… 10 条清洗要求（逐字未变）……
<!-- 锁定区结束 -->

## OutputFormat（数据产物 / 代码产物分类）
```

**改进点**：外层用 LangGPT 结构包裹并强化"锁定区不可改"的 Rule；**锁定区内 10 条要求一字未动**。

---

## 五、结论

- 10 个 agent 提示词全部完成 LangGPT 结构化优化，frontmatter（name/description/tools/model）保持合法。
- 3 处用户代码范例锁定区经逐行 diff 验证**零改动**，数值参数与文件契约全部保留。
- 优化提升了角色稳定性、能力可见性、约束强制力与流程清晰度，同时不破坏流水线数据契约。

**下一步（待用户审核本报告后）：** 进入第 4 步——按流程图实际运行 9 个业务 agent，每个 agent 产出后经用户审核再进入下一个。
