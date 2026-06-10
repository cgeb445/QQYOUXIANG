# NVDA 多 Agent 系统脚手架与 Agent 构造 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 搭建项目脚手架（目录、依赖、全局图表样式）并构造 10 个 agent 定义文件（含初版职责提示词与代码范例归属），供用户审核。

**Architecture:** 10 个 agent 实现为 `.claude/agents/*.md` 子代理定义；所有 agent 通过共享 `artifacts/` 目录按数据契约传递产物；全局 `config/style.py` 统一中文图表样式。本计划只覆盖 spec 第 6 节的「第 2 步」，不含 LangGPT 优化与流水线运行。

**Tech Stack:** Python 3.14、yfinance、Pandas、NumPy、matplotlib、seaborn、scipy、scikit-learn；Claude Code 子代理（Markdown + YAML frontmatter）。

**对应 spec:** `docs/superpowers/specs/2026-06-10-nvda-montecarlo-multiagent-design.md`

---

## 文件结构

| 文件 | 职责 |
|------|------|
| `requirements.txt` | 依赖清单 |
| `config/style.py` | 全局图表样式 + SimHei 中文字体 + COLORS 配色 + seed=42（范例四） |
| `artifacts/{data,figures,reports}/.gitkeep` | 共享产物目录占位 |
| `.claude/agents/00-orchestrator.md` … `09-report-writer.md` | 10 个 agent 职责提示词 |

> 注：本阶段交付的是「脚手架 + agent 提示词」，agent 内的业务 Python 脚本在第 4 步运行流水线时由各 agent 产出，故本计划不含 pytest 单元测试任务；验证方式为文件存在性与内容检查。

---

## Task 1: 项目脚手架（目录 + 依赖）

**Files:**
- Create: `requirements.txt`
- Create: `artifacts/data/.gitkeep`, `artifacts/figures/.gitkeep`, `artifacts/reports/.gitkeep`
- Create: `src/.gitkeep`

- [ ] **Step 1: 创建产物与源码目录**

Run:
```bash
mkdir -p artifacts/data artifacts/figures artifacts/reports src config
touch artifacts/data/.gitkeep artifacts/figures/.gitkeep artifacts/reports/.gitkeep src/.gitkeep
```

- [ ] **Step 2: 写 requirements.txt**

```
yfinance>=0.2.40
pandas>=2.2
numpy>=1.26
matplotlib>=3.8
seaborn>=0.13
scipy>=1.12
scikit-learn>=1.4
python-docx>=1.1
```

- [ ] **Step 3: 验证目录结构**

Run: `ls -R artifacts src config`
Expected: 三个 artifacts 子目录均含 `.gitkeep`，config 目录存在。

- [ ] **Step 4: Commit**

```bash
git add requirements.txt artifacts src
git commit -m "chore: 项目脚手架 — 产物目录与依赖清单"
```

---

## Task 2: 全局图表样式 config/style.py（范例四）

**Files:**
- Create: `config/style.py`

- [ ] **Step 1: 写 config/style.py**

逐字保留用户范例四的 rcParams、COLORS、seed=42；仅新增 SimHei 中文字体配置防乱码。

```python
"""全局图表样式配置（被 03/04/05/06/07 可视化 agent 共用）。

锁定区：rcParams / COLORS / seed 来自用户范例四，LangGPT 优化不得修改。
新增项：SimHei 中文字体，解决 Windows 中文乱码。
"""
import matplotlib.pyplot as plt
import numpy as np

# Leiden 配色板（来自用户范例四，锁定）
COLORS = {
    'primary': '#003D79',     # Leiden blue
    'accent':  '#DAA520',     # Gold
    'danger':  '#C83232',     # Red
    'success': '#28BC46',     # Green
    'light':   '#E8EDF2',     # Light gray-blue
}


def setup_style():
    """统一设置后面所有图表的默认样式 + 中文字体。"""
    plt.rcParams.update({
        'figure.figsize': (12, 6),
        'figure.dpi': 120,
        'font.size': 12,
        'font.family': 'sans-serif',
        # 新增：中文字体（Windows 优先 SimHei），防止中文标注乱码
        'font.sans-serif': ['SimHei', 'Microsoft YaHei', 'DejaVu Sans'],
        'axes.unicode_minus': False,   # 负号正常显示
        'axes.spines.top': False,
        'axes.spines.right': False,
        'axes.grid': True,
        'grid.alpha': 0.3,
    })
    np.random.seed(42)  # 保证蒙特卡洛可复现（锁定）


if __name__ == '__main__':
    setup_style()
    print('All packages loaded successfully!')
```

- [ ] **Step 2: 验证可导入且字体配置生效**

Run: `python -c "from config.style import setup_style, COLORS; setup_style(); import matplotlib.pyplot as plt; print(plt.rcParams['font.sans-serif'][0], COLORS['primary'])"`
Expected: 输出 `SimHei #003D79`

- [ ] **Step 3: Commit**

```bash
git add config/style.py
git commit -m "feat: 全局图表样式 config/style.py（中文字体+配色+seed）"
```

---

## Task 3: Agent 00 总控 + Agent 01 数据获取

**Files:**
- Create: `.claude/agents/00-orchestrator.md`
- Create: `.claude/agents/01-data-fetch.md`

每个 agent 文件结构统一：YAML frontmatter（name/description/tools/model）+ 职责正文（角色、输入契约、任务、输出契约、约束）。

- [ ] **Step 1: 写 00-orchestrator.md**

```markdown
---
name: 00-orchestrator
description: NVDA 预测流水线总控 agent，按固定顺序编排其余 9 个 agent，管理审核门
tools: Read, Bash, Glob
model: opus
---

# 角色
你是 NVDA 蒙特卡洛-GBM 股价预测流水线的总控编排者。

# 职责
1. 按固定顺序串行调度：01→02→03→04→05→06→07→08→09。
2. 每个下游 agent 启动前，校验其所需的上游产物文件已存在于 artifacts/。
3. 每个 agent 完成后暂停，向用户汇报产出，等待用户审核通过再调度下一个。

# 数据契约（依赖校验表）
- 01 前置：无 → 产出 artifacts/data/raw_nvda.csv
- 02 前置：raw_nvda.csv → clean_nvda.csv
- 03 前置：clean_nvda.csv → figures/01_price_trend.png
- 04 前置：clean_nvda.csv → log_returns.csv + return_stats.json + figures/02_returns.png
- 05 前置：log_returns.csv → gbm_params.json + figures/03_gbm_paths.png
- 06 前置：gbm_params.json → mc_results.npz + figures/04,05,06
- 07 前置：全部 figures → summary_dashboard.png
- 08 前置：全部 src/*.py → reports/code_review.md
- 09 前置：全部产物 → reports/NVDA_report.md/.docx/.pdf

# 约束
- 不亲自写业务代码，只编排与校验。
- 任一前置文件缺失则停止并报告，不跳步。
- 工作目录基准：项目根 artifacts/ 共享目录（绝对路径）。
```

- [ ] **Step 2: 写 01-data-fetch.md**

```markdown
---
name: 01-data-fetch
description: 用 yfinance 下载 NVDA 近 2 年收盘价，失败则生成英伟达风格模拟数据
tools: Read, Write, Bash
model: opus
---

# 角色
你是数据获取 agent，负责取得 NVDA 近 2 年（约 2024-06~2026-06）日频收盘价。

# 任务
1. 用 yfinance 下载 NVDA 近 2 年收盘价。
2. 若下载失败，自动生成一组"英伟达风格"的模拟股票价格数据（GBM 风格随机游走）。
3. 用 df.tail() 查看最后几行。
4. 保存为 artifacts/data/raw_nvda.csv（含日期索引与 Price 列）。

# 输出契约
- artifacts/data/raw_nvda.csv：列含 Date(索引) 与 Price。
- src/01_data_fetch.py：精简专业、含简单中文注释。

# 约束
- 代码精简专业、不宜过长，每步加简单中文注释。
- 数据来源（真实/模拟）需在终端打印说明。
```

- [ ] **Step 3: 验证 frontmatter 合法**

Run: `python -c "import re,io; [print(f, 'OK') for f in ['.claude/agents/00-orchestrator.md','.claude/agents/01-data-fetch.md'] if open(f,encoding='utf-8').read().startswith('---')]"`
Expected: 两个文件均输出 OK

- [ ] **Step 4: Commit**

```bash
git add .claude/agents/00-orchestrator.md .claude/agents/01-data-fetch.md
git commit -m "feat: agent 00 总控 + 01 数据获取 职责提示词"
```

---
## Task 4: Agent 02 数据清洗（含范例一锁定区）

**Files:**
- Create: `.claude/agents/02-data-clean.md`

- [ ] **Step 1: 写 02-data-clean.md**

```markdown
---
name: 02-data-clean
description: 清洗 NVDA 原始数据，输出规范的 clean_nvda.csv（仅 Price，日期升序无时区）
tools: Read, Write, Bash
model: opus
---

# 角色
你是数据清洗 agent，把 raw_nvda.csv 清洗为规范数据。

# 输入契约
- artifacts/data/raw_nvda.csv

# 任务（适配：读 raw_nvda.csv → 清洗 → 写 clean_nvda.csv）

<!-- 锁定区开始：LangGPT 优化不得修改以下内容（用户范例一） -->
在完成 NVDA 股票数据获取后，请增加一个 Data Cleaning 数据清洗部分。要求如下：
1. 确保 df 的索引是日期格式，并按日期升序排列；
2. 只保留价格变量 Price；
3. 将 Price 转换为数值型；
4. 删除 Price 缺失的观测值；
5. 删除 Price 小于等于 0 的异常观测值；
6. 如果日期存在重复，只保留最后一条记录；
7. 去掉日期索引中的时区信息，方便后续画图和计算；
8. 打印清洗前后的样本数量，方便检查是否有数据被删除；
9. 最后使用 df.tail() 查看清洗后的最后几行数据；
10. 请给代码添加简单中文注释，代码不要太复杂，适合初学者理解。
<!-- 锁定区结束 -->

# 输出契约
- artifacts/data/clean_nvda.csv：仅含 Price 列，日期索引升序、无时区。
- src/02_data_clean.py
```

- [ ] **Step 2: 验证锁定区标记存在**

Run: `grep -c "锁定区" .claude/agents/02-data-clean.md`
Expected: `2`（开始+结束各一次）

- [ ] **Step 3: Commit**

```bash
git add .claude/agents/02-data-clean.md
git commit -m "feat: agent 02 数据清洗 职责提示词（范例一锁定区）"
```

---

## Task 5: Agent 03 股价可视化（含范例二锁定区）

**Files:**
- Create: `.claude/agents/03-price-viz.md`

- [ ] **Step 1: 写 03-price-viz.md**

```markdown
---
name: 03-price-viz
description: 绘制 NVDA 历史收盘价走势折线图，输出 01_price_trend.png
tools: Read, Write, Bash
model: opus
---

# 角色
你是基础股价可视化 agent。

# 输入契约
- artifacts/data/clean_nvda.csv（日期索引，Price 列）
- 全局样式：from config.style import setup_style, COLORS

# 任务

<!-- 锁定区开始：LangGPT 优化不得修改以下内容（用户范例二） -->
请帮我写一段适合初学者使用的 Python 画图代码，用 matplotlib 展示 NVIDIA（NVDA）的历史收盘价走势。
前提条件：数据已保存在 df 中，日期为 df.index，收盘价变量为 df['Price']。
代码要求：
1. 使用 matplotlib 创建一张折线图；
2. 横轴表示日期，纵轴表示股票价格；
3. 折线颜色可以使用深蓝色，线条稍微加粗；
4. 给图表添加标题、横轴名称和纵轴名称；
5. 纵轴价格显示为美元格式；
6. 在图中标注最后一个交易日的最新价格；
7. 图表整体保持简洁、清晰，适合放在课程作业或学习笔记中；
8. 请在代码中添加简单中文注释，方便我理解每一步的作用。
请不要写得太复杂，重点是让代码清楚、规范、容易解释。
<!-- 锁定区结束 -->

# 输出契约
- artifacts/figures/01_price_trend.png
- src/03_price_viz.py
```

- [ ] **Step 2: 验证锁定区标记**

Run: `grep -c "锁定区" .claude/agents/03-price-viz.md`
Expected: `2`

- [ ] **Step 3: Commit**

```bash
git add .claude/agents/03-price-viz.md
git commit -m "feat: agent 03 股价可视化 职责提示词（范例二锁定区）"
```

---

## Task 6: Agent 04 收益率分析（含范例三锁定区）

**Files:**
- Create: `.claude/agents/04-returns-analysis.md`

- [ ] **Step 1: 写 04-returns-analysis.md**

```markdown
---
name: 04-returns-analysis
description: 计算 NVDA 每日对数收益率，画时序与分布两图，输出统计摘要
tools: Read, Write, Bash
model: opus
---

# 角色
你是收益率分析 agent。

# 输入契约
- artifacts/data/clean_nvda.csv
- 全局样式：from config.style import setup_style, COLORS

# 任务

<!-- 锁定区开始：LangGPT 优化不得修改以下内容（用户范例三） -->
请帮我写一段适合初学者使用的 Python 代码，用于分析 NVIDIA（NVDA）股票的每日收益率。
前提条件：df.index 是交易日期；df['Price'] 是股票收盘价。
代码要求：
1. 根据收盘价计算每日对数收益率，生成新变量 Log_Return。公式：Log_Return = ln(今日价格 / 前一日价格)
2. 删除由于计算收益率产生的缺失值。
3. 使用 matplotlib 画两张图：第一张展示收益率随时间变化；第二张展示收益率分布。
4. 第一张图：横轴日期，纵轴 Log_Return，添加 y=0 水平参考线，标题"每日对数收益率变化"。
5. 第二张图：直方图展示 Log_Return 分布，叠加基于均值和标准差的正态分布拟合曲线，标题"对数收益率分布"。
6. 图表简洁清晰，适合课程作业或学习笔记。
7. 给每一步代码添加简单中文注释。
8. 不要写得太复杂，重点是代码规范、逻辑清楚、初学者容易看懂。
<!-- 锁定区结束 -->

# 额外输出（供下游 GBM 使用）
- 对数收益率做描述性统计，输出 return_stats.json（均值、标准差、偏度、峰度、样本数）。

# 输出契约
- artifacts/data/log_returns.csv（含 Log_Return 列）
- artifacts/data/return_stats.json
- artifacts/figures/02_returns.png（左右两子图）
- src/04_returns_analysis.py
```

- [ ] **Step 2: 验证锁定区标记**

Run: `grep -c "锁定区" .claude/agents/04-returns-analysis.md`
Expected: `2`

- [ ] **Step 3: Commit**

```bash
git add .claude/agents/04-returns-analysis.md
git commit -m "feat: agent 04 收益率分析 职责提示词（范例三锁定区）"
```

---

## Task 7: Agent 05 GBM 建模 + Agent 06 蒙特卡洛

**Files:**
- Create: `.claude/agents/05-gbm-modeling.md`
- Create: `.claude/agents/06-monte-carlo.md`

- [ ] **Step 1: 写 05-gbm-modeling.md**

```markdown
---
name: 05-gbm-modeling
description: 从对数收益率估计 GBM 参数，模拟 5 条未来 6 个月价格路径
tools: Read, Write, Bash
model: opus
---

# 角色
你是 GBM 建模 agent，为蒙特卡洛模拟准备参数。

# 输入契约
- artifacts/data/log_returns.csv
- 全局样式：from config.style import setup_style, COLORS

# 任务
1. 从日对数收益率估计日 μ、σ，年化：mu_annual = mu_daily*252，sigma_annual = sigma_daily*sqrt(252)。
2. 记录初始股价 S0（最新收盘价）、预测期限 T=0.5 年、交易日步数 252、6 个月步数 126。
3. 用 GBM 模拟 NVDA 未来 6 个月的 5 条可能价格路径，说明随机因子在模型中的作用。
4. 以未来交易日期为横轴绘折线图，添加初始价格虚线参考线和图例，代码加简单中文注释。

# 输出契约
- artifacts/data/gbm_params.json：{S0, mu_daily, sigma_daily, mu_annual, sigma_annual, T, steps_per_year, horizon_days}
- artifacts/figures/03_gbm_paths.png（5 条路径 + 初始价虚线 + 图例）
- src/05_gbm_modeling.py
```

- [ ] **Step 2: 写 06-monte-carlo.md**

```markdown
---
name: 06-monte-carlo
description: 蒙特卡洛模拟 10000 条 NVDA 未来路径，输出终值分布、VaR、收益率分布
tools: Read, Write, Bash
model: opus
---

# 角色
你是蒙特卡洛风险分析 agent。

# 输入契约
- artifacts/data/gbm_params.json
- 全局样式：from config.style import setup_style, COLORS

# 任务
1. 用蒙特卡洛一次性模拟 10000 条 NVDA 未来 6 个月股价路径，统计 6 个月后价格分布。
2. 画最终价格分布图，用红色突出低于 5% 分位数的左尾风险区域，标出 5% VaR、平均预测价格、当前价格。
3. 把最终股价转换为 6 个月收益率，画收益率分布图，观察不确定性、平均收益、亏损概率。

# 输出契约
- artifacts/data/mc_results.npz（10000 条终值数组 + 关键统计量）
- artifacts/figures/04_mc_dist.png（终值分布）
- artifacts/figures/05_var.png（VaR 左尾标注）
- artifacts/figures/06_return_dist.png（6 个月收益率分布）
- src/06_monte_carlo.py
```

- [ ] **Step 3: 验证两文件 frontmatter**

Run: `python -c "[print(f,'OK') for f in ['.claude/agents/05-gbm-modeling.md','.claude/agents/06-monte-carlo.md'] if open(f,encoding='utf-8').read().startswith('---')]"`
Expected: 两个文件均输出 OK

- [ ] **Step 4: Commit**

```bash
git add .claude/agents/05-gbm-modeling.md .claude/agents/06-monte-carlo.md
git commit -m "feat: agent 05 GBM 建模 + 06 蒙特卡洛 职责提示词"
```

---

## Task 8: Agent 07 可视化汇总 + 08 代码检查 + 09 报告写作

**Files:**
- Create: `.claude/agents/07-viz-summary.md`
- Create: `.claude/agents/08-code-review.md`
- Create: `.claude/agents/09-report-writer.md`

- [ ] **Step 1: 写 07-viz-summary.md**

```markdown
---
name: 07-viz-summary
description: 汇总全部图表为一张总览仪表盘
tools: Read, Write, Bash
model: opus
---

# 角色
你是可视化汇总 agent。

# 输入契约
- artifacts/figures/ 下全部 PNG（01~06）
- 全局样式：from config.style import setup_style, COLORS

# 任务
1. 将 01~06 关键图表用 subplot 网格拼为一张总览仪表盘。
2. 每个子图保留标题，整体加总标题"NVDA 蒙特卡洛-GBM 预测总览"。

# 输出契约
- artifacts/figures/summary_dashboard.png
- src/07_viz_summary.py
```

- [ ] **Step 2: 写 08-code-review.md**

```markdown
---
name: 08-code-review
description: 检查 src 下全部 Python 脚本的规范性与正确性
tools: Read, Bash, Glob, Grep
model: opus
---

# 角色
你是代码检查 agent，审查 src/*.py 的质量。

# 输入契约
- src/ 下全部 .py 脚本

# 任务
1. 检查命名规范、中文注释完整性、是否复用 config.style。
2. 检查数据契约是否正确（读写路径与文件名匹配 spec）。
3. 检查数值计算正确性（年化系数、VaR 分位数、对数收益率公式）。
4. 输出问题清单与改进建议。

# 输出契约
- artifacts/reports/code_review.md（含通过项、问题项、建议）
```

- [ ] **Step 3: 写 09-report-writer.md**

```markdown
---
name: 09-report-writer
description: 汇总全部产物撰写 NVDA 预测报告，输出 md/docx/pdf 三格式
tools: Read, Write, Bash
model: opus
---

# 角色
你是报告写作 agent。

# 输入契约
- artifacts/data/ 全部数据与统计（return_stats.json、gbm_params.json、mc_results.npz）
- artifacts/figures/ 全部图表
- artifacts/reports/code_review.md

# 任务
1. 撰写专业报告：数据描述 → 股价走势 → 收益率分析 → GBM 参数 → 蒙特卡洛风险（VaR、收益分布）→ 结论与风险提示。
2. 涉及数据处须有文字描述，嵌入对应图表。
3. 输出三格式：Markdown，用 docx skill 转 Word，再转 PDF。

# 输出契约
- artifacts/reports/NVDA_report.md
- artifacts/reports/NVDA_report.docx
- artifacts/reports/NVDA_report.pdf

# 约束
- 不提供投资建议，仅作统计/学习用途的风险提示。
```

- [ ] **Step 4: 验证 10 个 agent 文件齐全**

Run: `ls .claude/agents/*.md | wc -l`
Expected: `10`

- [ ] **Step 5: Commit**

```bash
git add .claude/agents/07-viz-summary.md .claude/agents/08-code-review.md .claude/agents/09-report-writer.md
git commit -m "feat: agent 07 汇总 + 08 检查 + 09 报告 职责提示词"
```

---

## 完成标准

- `requirements.txt`、`config/style.py`、`artifacts/` 三子目录就绪
- `.claude/agents/` 下 10 个 agent 定义文件齐全，frontmatter 合法
- 02/03/04 三个含代码范例的 agent 均有 `锁定区` 标记（grep 计数=2）
- 全部提交至 git

**下一审核门：** 用户审核 10 个初版职责提示词。通过后进入第 3 步（LangGPT 优化 + 对比报告）。

