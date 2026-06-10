# NVDA 蒙特卡洛-GBM 股价预测 · 多 Agent 系统设计方案

> **日期：** 2026-06-10
> **目标：** 用英伟达（NVDA）近 2 年（2024-06 ~ 2026-06）股票数据，通过 GBM（几何布朗运动）+ 蒙特卡洛模拟，预测未来 6 个月股价走势与下行风险。
> **协作模式：** Agent 由 Claude 构造，skills/代码范例由用户提供并装入对应 agent。

---

## 1. 总体目标与约束

| 项目 | 内容 |
|------|------|
| 预测标的 | 英伟达 NVDA |
| 数据区间 | 近 2 年（约 2024-06 ~ 2026-06），日频收盘价 |
| 数据接口 | yfinance（雅虎金融）；下载失败自动回退到"英伟达风格"模拟数据 |
| 预测模型 | GBM 几何布朗运动 |
| 预测方法 | 蒙特卡洛模拟（10000 条路径，6 个月 ≈ 126 交易日） |
| 报告格式 | Markdown + Word（.docx）+ PDF 三种 |
| 图表语言 | 中文标注（需配置 Windows 中文字体 SimHei，防乱码） |
| 隔离方案 | 共享产物目录 + 独立 git 工作树 |

---

## 2. 整体架构

### 2.1 Agent 实现方式

10 个 Agent 全部实现为 **Claude Code 子代理定义文件**（`.claude/agents/*.md`），每个文件含：
- YAML frontmatter：`name` / `description` / `tools` / `model`
- 正文：结构化职责提示词（角色、技能、规则、工作流、输出契约）

**总控 Agent** 作为编排者，按下方流程图串行调度其余 9 个 agent，每个 agent 完成后由用户审核再进入下一个。

### 2.2 工作流流程图

```
                    ┌──────────────────┐
                    │   总控 Agent (00) │  编排 / 审核门管理
                    └────────┬─────────┘
                             ↓
              ┌──────────────────────────┐
              │  数据获取 Agent (01)        │  yfinance → raw_nvda.csv
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  数据清洗 Agent (02)        │  → clean_nvda.csv
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  基础股价可视化 Agent (03)   │  → 01_price_trend.png
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  收益率分析 Agent (04)      │  → log_returns.csv + 图 + 统计
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  GBM 建模 Agent (05)        │  → gbm_params.json + 5 条路径图
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  蒙特卡洛风险分析 Agent (06) │  → mc_results.npz + VaR/分布图
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  可视化汇总 Agent (07)      │  → summary_dashboard.png
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  代码检查 Agent (08)        │  → code_review.md
              └──────────────┬───────────┘
                             ↓
              ┌──────────────────────────┐
              │  报告写作 Agent (09)        │  → NVDA_report.md/.docx/.pdf
              └──────────────────────────┘
```

### 2.3 目录结构

```
英伟达（NVDA）股票预测/
├── .claude/agents/              # 10 个 agent 定义（职责提示词）
│   ├── 00-orchestrator.md
│   ├── 01-data-fetch.md
│   ├── 02-data-clean.md
│   ├── 03-price-viz.md
│   ├── 04-returns-analysis.md
│   ├── 05-gbm-modeling.md
│   ├── 06-monte-carlo.md
│   ├── 07-viz-summary.md
│   ├── 08-code-review.md
│   └── 09-report-writer.md
├── artifacts/                   # ★共享产物目录（所有 agent 读写）
│   ├── data/                    # raw_nvda.csv, clean_nvda.csv, log_returns.csv,
│   │                            #   return_stats.json, gbm_params.json, mc_results.npz
│   ├── figures/                 # 所有 PNG 图表
│   └── reports/                 # 最终 md/docx/pdf + code_review.md
├── src/                         # 各 agent 产出的 .py 脚本
├── config/style.py              # 统一图表样式 + 中文字体 + 配色 + 随机种子
├── docs/superpowers/specs/      # 本设计文档
└── requirements.txt             # 依赖清单
```

### 2.4 工作树隔离机制

- 每个 agent 在自己的 git worktree（`.claude/worktrees/<agent>`）里编写各自的 `src/*.py`，避免并行编辑同名文件冲突。
- 所有 worktree 通过**绝对路径共享同一个 `artifacts/` 目录**做数据流转。
- 串行依赖通过「上游写文件 → 下游读文件」的契约传递，**不依赖 git 分支拉取**，避免合并冲突。

---

## 3. 数据契约（Agent 间接口）

每个 agent 的输入/输出都是 `artifacts/` 里的明确文件，隔离的 worktree 之间无需直接通信。

| Agent | 读取 | 产出 |
|-------|------|------|
| 01 数据获取 | yfinance（失败→模拟数据） | `data/raw_nvda.csv` |
| 02 数据清洗 | raw_nvda.csv | `data/clean_nvda.csv`（仅 Price，日期升序、无时区、去重去负） |
| 03 股价可视化 | clean_nvda.csv | `figures/01_price_trend.png` |
| 04 收益率分析 | clean_nvda.csv | `data/log_returns.csv` + `figures/02_returns.png` + `data/return_stats.json` |
| 05 GBM 建模 | log_returns.csv | `data/gbm_params.json`（μ、σ、S0、年化参数）+ `figures/03_gbm_paths.png`（5 条路径） |
| 06 蒙特卡洛 | gbm_params.json | `data/mc_results.npz`（10000 条终值）+ `figures/04_mc_dist.png`、`05_var.png`、`06_return_dist.png` |
| 07 可视化汇总 | 全部 figures | `figures/summary_dashboard.png` |
| 08 代码检查 | 全部 src/*.py | `reports/code_review.md` |
| 09 报告写作 | 全部产物 | `reports/NVDA_report.md` + `.docx` + `.pdf` |

---

## 4. 技术栈与关键算法

- **数据获取**：yfinance（2024-06 ~ 2026-06）；失败回退 GBM 模拟数据
- **数据处理**：Pandas / NumPy
- **可视化**：matplotlib + seaborn，统一 rcParams + SimHei 中文字体
- **统计分析**：scipy.stats（正态拟合、分位数、VaR）；可选 scikit-learn
- **GBM 参数估计**：从日对数收益率估计日 μ、σ → 年化（μ×252，σ×√252）
- **蒙特卡洛**：10000 条路径，6 个月（126 交易日），输出终值分布、5% VaR、6 个月收益率分布
- **代码检查**：code-quality skill
- **报告**：docx skill（Word）+ markdown + 转 PDF

代码要求：精简专业（"专业但不宜过长"），每段配简单中文注释，适合学习/课程场景。

---

## 5. 用户提供的代码范例归属

用户提供 4 个代码范例，归属如下（**作为对应 agent 的任务规格与参考代码风格写入提示词**）：

| 范例 | 归属 | 作用 |
|------|------|------|
| **一、数据清洗范例**（10 条要求） | **02 数据清洗 Agent** | 核心任务清单。适配点：范例数据在内存 `df`，本架构改为「读 raw_nvda.csv → 清洗 → 写 clean_nvda.csv」，清洗逻辑（索引日期化升序、仅留 Price、转数值、删缺失、删≤0、去重留最后、去时区、打印前后样本数、df.tail()）逐条保留 |
| **二、股价走势图范例**（8 条要求） | **03 基础股价可视化 Agent** | 绘图规格：深蓝加粗折线、美元格式纵轴、标注最新价、标题轴名、中文注释 |
| **三、收益率分析范例**（8 条要求） | **04 收益率分析 Agent** | 核心任务清单：对数收益率 = ln(今日/昨日)、删缺失、左右两图（时序波动+y=0参考线 / 直方图叠加正态拟合曲线）；并产出 log_returns.csv 与 return_stats.json 供下游 |
| **四、统一图表样式 + 配色 + 随机种子** | **全局 `config/style.py`** | 被 03/04/05/06/07 共用。补充点：在 `font.family: sans-serif` 基础上加 SimHei 中文字体配置防乱码；保留 COLORS 配色与 `np.random.seed(42)` |

---

## 6. 三步交付流程与审核门

严格遵循"每步经用户审核才进行下一步"：

1. **方案**（本文档）→ 用户审核 ✅（当前阶段）
2. **构造 10 个 agent + 初版职责提示词**（含范例归属）→ 用户审核
3. **LangGPT 优化每个提示词 + 生成「优化前后对比报告 MD」** → 用户审核
4. **实际运行流水线**：每个 agent 跑完产出后，用户审核再进入下一个 agent

### 6.1 LangGPT 优化规则

用 LangGPT 结构（Role / Profile / Skills / Rules / Workflow / OutputFormat）重写每个职责提示词。

### 6.2 ★代码范例锁定红线（硬约束）

**LangGPT 优化阶段只优化提示词的「结构与表述」，绝不改动嵌入的 4 个代码范例 / 任务规格的实质内容。**

以下内容在优化时**逐字保留、原样保护**：
- 范例一：数据清洗 10 条要求
- 范例二：股价图 8 条绘图规格
- 范例三：收益率分析 8 条要求（公式、两张图、正态拟合曲线等）
- 范例四：`config/style.py` 的 rcParams、COLORS 配色、`seed=42`

实现方式：每个含代码范例的 agent 提示词用明确标记圈出保护区：

```
<!-- 锁定区开始：LangGPT 优化不得修改以下内容 -->
... 代码范例 / 任务规格 ...
<!-- 锁定区结束 -->
```

LangGPT 能动的只是提示词的**组织框架和语言表达**；代码范例、数值参数、绘图要求作为"任务规格契约"原封不动。第 3 步的「优化前后对比报告」中专门声明这些锁定区块零改动。

---

## 7. 成功标准

- 10 个 agent 定义文件齐全，职责清晰、接口（数据契约）明确
- 流水线串行可跑通：yfinance 取数 → 清洗 → 可视化 → 收益率 → GBM → 蒙特卡洛 → 汇总 → 检查 → 报告
- 所有图表中文标注无乱码，风格统一（config/style.py）
- 蒙特卡洛输出 5% VaR、平均预测价、6 个月收益率分布
- 最终报告含 md/docx/pdf 三格式，含数据描述、图表、结论
- LangGPT 优化对比报告完成，代码范例锁定区零改动
