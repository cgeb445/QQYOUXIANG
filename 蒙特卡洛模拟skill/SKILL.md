---
name: 蒙特卡洛模拟
description: 用几何布朗运动（GBM）蒙特卡洛模拟对任意股票做未来价格的概率预测，并产出出版级中文分析报告（md/docx/pdf 三格式）。当用户想预测某只股票（给出代码如 AAPL、TSLA、NVDA 或公司名）未来走势、做蒙特卡洛/GBM 模拟、估计漂移与波动率、看终值分布/VaR/置信区间/盈亏概率，或要一份股价预测报告时使用。整条流水线已封装：下载数据→清洗→可视化→收益率分析→GBM 建模→10000 条路径模拟→VaR/收益分布→汇总仪表盘→出版级报告。
---

# 蒙特卡洛模拟股价预测

一条封装好的端到端流水线：输入股票代码，输出概率预测与出版级报告。
**核心定位**：把蒙特卡洛模拟当成"概率地图"而非"价格预言"，报告综合四重视角——
尾部风险（肥尾/脆弱性）、基本面估值（漂移与业务桥接）、概率与周期（赔率—赔付）、认知偏差审计。

## 目录结构

```
蒙特卡洛模拟/
├── SKILL.md                  # 本文件
├── requirements.txt          # 依赖
├── pipeline/
│   ├── run_all.py            # 一键跑全流程（01→07 + 09）
│   ├── config/
│   │   ├── params.py         # ★换标的只改这里：ticker / company_cn / 区间 / 规模
│   │   └── style.py          # 图表样式 + 中文字体（锁定，勿改）
│   ├── 01_data_fetch.py      # 下载收盘价（yfinance，失败回退 GBM 模拟）
│   ├── 02_data_clean.py      # 清洗 → clean.csv
│   ├── 03_price_viz.py       # 历史股价图
│   ├── 04_returns_analysis.py# 对数收益率 + 统计量
│   ├── 05_gbm_modeling.py    # 估计 μ/σ + 5 条示例路径
│   ├── 06_monte_carlo.py     # 10000 条路径模拟
│   ├── 06b_var_analysis.py   # 5% VaR 左尾风险图
│   ├── 06c_return_dist.py    # 6 个月收益率分布图
│   ├── 07_viz_summary.py     # 6 图汇总仪表盘
│   ├── 09_report_writer.py   # ★出版级排版引擎（数值全自动，定性读 profile）
│   └── profile.py            # ★换标的需重写：公司定性叙述（业务/逻辑/风险）
└── references/
    └── report-template.md    # 排版规范与 CSS（引擎已内置，供查阅）
```

## 用法：对新股票做预测

按顺序执行，**两个需要你（Claude）介入的关键点用 ★ 标注**：

### 步骤 1 — 改参数（★）

编辑 `pipeline/config/params.py` 的 `PARAMS`：
- `ticker`：股票代码（如 `'AAPL'`、`'TSLA'`、`'0700.HK'`）。
- `company_cn`：公司中文名（如 `'苹果'`、`'特斯拉'`、`'腾讯'`）。
- 其余（区间 2y、6 个月预测、10000 条路径、种子 42）一般不动。

`profile.py` 顶部的 `ticker`/`company_cn`/`report_date` 同步改一致。

### 步骤 2 — 重写公司定性叙述（★，这是质量关键）

报告里的**数值全部由脚本自动算**（现价、分位、概率、敏感性表、历史区间、单日极值都会随新股票自动更新）。
但**定性叙述**（业务基本面、上行/下行逻辑、跳跃风险、市场共识、偏差点评）必须按新公司重写，
否则会出现"数值是新股票、分析却还在讲英伟达 AI"的错乱。

做法：用你对该公司的了解（必要时联网检索最新基本面）重写 `pipeline/profile.py` 的各字段。
每个字段都有注释说明它嵌入报告的哪一处。需要重写的字段：
`upside_driver` / `decision_implication` / `drift_caveat` / `price_trend_note` /
`fundamentals`(列表) / `fundamentals_verdict` / `consensus_view` / `risk_reward_view` /
`jump_risks` / `anchoring_note` / `availability_note` / `base_rate_note` / `what_changes`(列表)。

保持四镜头框架的批判性：诚实披露漂移锚定、强调肥尾与跳跃、给下行与上行同等笔墨、不给投资建议。

### 步骤 3 — 跑全流程

在**目标项目目录**下运行（产物落到该目录的 `artifacts/`）：

```bash
python "<skill路径>/pipeline/run_all.py"
```

或先 `cd` 到想放产物的目录再运行。产物：
- `artifacts/data/`：raw/clean/log_returns/return_stats/gbm_params/mc_results
- `artifacts/figures/`：6 张分图 + 汇总仪表盘 + `eq/` 公式 PNG
- `artifacts/reports/`：`<TICKER>_report.{md,docx,pdf,html}`

### 步骤 4 — 校验

`09_report_writer.py` 用 matplotlib 渲染公式、Edge 出矢量 PDF。运行后确认：
- 终端无报错，三格式都生成（PDF 文件 >1MB 即正常）。
- 抽查报告：标题/现价/历史窗口是新股票；profile 定性内容已是新公司；敏感性表数值合理。
- 如需肉眼看排版，用 pymupdf 把 PDF 渲染成图，或直接打开 PDF。

## 工具链（本机离线可复现）

- 公式：matplotlib mathtext → 高清透明 PNG（md/docx/pdf 共用，工整一致）。
  注意 mathtext 不支持 `\tfrac`、`\!`、`\quad`、`\dfrac`，已在引擎里规避。
- PDF：出版级 HTML + CSS → Edge headless `--print-to-pdf`（Chromium，矢量、中文正确）。
  Edge 路径：`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`，
  headless 会打印 task_manager 噪音到 stderr，**非失败**，按产物大小判断成功。
- docx：python-docx。依赖见 `requirements.txt`（python-docx、matplotlib、pymupdf、scipy、yfinance 等）。

## 严禁

- 严禁换标的时不重写 profile，导致数值与定性叙述张冠李戴。
- 严禁用纯文本拼数学公式。
- 严禁把蒙特卡洛终值当成确定预测或内在价值。
- 严禁提供个性化投资建议；报告须含非投资建议声明。
- 严禁因 yfinance 下载失败就静默用模拟数据却不在报告中说明数据来源。
