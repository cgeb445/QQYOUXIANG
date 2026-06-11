# 英伟达（NVDA）股票预测

用英伟达近 2 年（截至 2026.06）的股票数据，基于 **GBM（几何布朗运动）+ 蒙特卡洛模拟**，预测未来 6 个月的股价走势与风险。

项目采用 **多 Agent + Skills** 模式构建：由 10 个职责单一的 agent 串成一条流水线，每一步产出经审核后进入下一步，最终输出一份出版级预测报告。

---

## 核心信息

| 项 | 内容 |
|----|------|
| 标的 | 英伟达 NVDA |
| 数据区间 | 近 2 年（截至 2026.06） |
| 预测周期 | 未来 6 个月（约 126 个交易日） |
| 数据接口 | yfinance（雅虎金融） |
| 模型 | GBM 几何布朗运动 |
| 预测方法 | 蒙特卡洛模拟（10000 条路径） |
| 技术栈 | pandas / numpy / matplotlib / seaborn / scipy / scikit-learn |

---

## 工作流

```
总控 Agent (00-orchestrator)
   ↓
数据获取 Agent (01-data-fetch)        →  raw.csv
   ↓
数据清洗 Agent (02-data-clean)        →  clean.csv
   ↓
基础股价可视化 Agent (03-price-viz)    →  01_price_trend.png
   ↓
收益率分析 Agent (04-returns-analysis) →  log_returns.csv / 02_returns.png
   ↓
GBM 建模 Agent (05-gbm-modeling)      →  gbm_params.json / 03_gbm_paths.png
   ↓
蒙特卡洛风险分析 Agent (06-monte-carlo) →  mc_results.npz / 04_mc_dist.png / 05_var.png / 06_return_dist.png
   ↓
可视化汇总 Agent (07-viz-summary)      →  summary_dashboard.png
   ↓
代码检查 Agent (08-code-review)        →  code_review.md
   ↓
报告写作 Agent (09-report-writer)      →  NVDA_report.md / .docx / .pdf / .html
```

每个 agent 在独立工作树（worktree）中运行，避免并行时相互冲突；每一步产出需人工审核后才推进。

---

## 目录结构

```
英伟达（NVDA）股票预测/
├── src/                     # 流水线脚本（按 01~09 编号对应各 agent）
│   ├── 01_data_fetch.py
│   ├── 02_data_clean.py
│   ├── 03_price_viz.py
│   ├── 04_returns_analysis.py
│   ├── 05_gbm_modeling.py
│   ├── 06_monte_carlo.py
│   ├── 06b_var_analysis.py
│   ├── 06c_return_dist.py
│   ├── 07_viz_summary.py
│   └── 09_report_writer.py
├── config/                  # 集中配置
│   ├── params.py            # 全局参数（标的、区间、路径数、随机种子等）
│   └── style.py             # 统一绘图样式（中文字体 + 配色）
├── artifacts/               # 流水线产物
│   ├── data/                # raw.csv / clean.csv / log_returns.csv / gbm_params.json / mc_results.npz ...
│   ├── figures/             # 各阶段图表 + summary_dashboard.png
│   └── reports/             # NVDA_report.{md,docx,pdf,html} + code_review.md
├── tools/                   # 辅助工具（如 PDF 构建脚本）
├── output/                  # PDF 输出
├── .claude/
│   ├── agents/              # 10 个 agent 职责提示词（00~09）
│   └── skills/蒙特卡洛模拟/  # 封装好的可复用 skill（换标的即可复用）
├── 蒙特卡洛模拟skill/        # skill 的可见副本
├── docs/                    # superpowers 方案文档
├── requirements.txt
└── 各阶段中文工作目录（01产出、02数据清洗 …）  # 分步骤的中间产物与说明
```

> 说明：`01产出/`、`02数据清洗/` 等中文目录是分步骤推进时的工作产物存档，与 `src/` 中的脚本一一对应。

---

## 快速开始

```bash
# 1. 创建并激活虚拟环境（可选）
python -m venv .venv
source .venv/Scripts/activate    # Windows Git Bash

# 2. 安装依赖
pip install -r requirements.txt

# 3. 按顺序运行流水线
python src/01_data_fetch.py
python src/02_data_clean.py
python src/03_price_viz.py
python src/04_returns_analysis.py
python src/05_gbm_modeling.py
python src/06_monte_carlo.py
python src/06b_var_analysis.py
python src/06c_return_dist.py
python src/07_viz_summary.py
python src/09_report_writer.py
```

数据获取失败时，`01_data_fetch.py` 会自动回退生成英伟达风格的模拟数据，保证流水线可跑通。

---

## 依赖

```
yfinance>=0.2.40   # 股票数据获取
pandas>=2.2        # 数据处理
numpy>=1.26        # 数值计算与向量化模拟
matplotlib>=3.8    # 绘图
seaborn>=0.13      # 统计可视化
scipy>=1.12        # 统计分布拟合
scikit-learn>=1.4  # 辅助分析
python-docx>=1.1   # 生成 docx 报告
```

---

## 主要产出

- **图表**：历史股价走势、对数收益率时序与分布、GBM 模拟路径、蒙特卡洛终值扇形图、VaR 风险分析、收益率分布，以及一张总览仪表盘。
- **报告**：`artifacts/reports/NVDA_report.{md,docx,pdf,html}`，出版级排版，含数据描述、建模过程、模拟结果与风险结论。
- **可复用 Skill**：`蒙特卡洛模拟` skill 已将整条流水线封装，更换标的只需修改 `params` 并重写 profile 即可复用。
