# 蒙特卡洛模拟股价预测工具

一条端到端的 Python 流水线：输入股票代码，自动下载历史数据 → 估计几何布朗运动（GBM）
参数 → 模拟 10000 条未来 6 个月价格路径 → 输出概率分布、VaR、收益率分析，
并生成一份出版级中文分析报告（Markdown / Word / PDF 三格式）。

> 本工具产出的是"概率地图"而非"价格预言"，报告综合四重视角：尾部风险、基本面估值、
> 概率与周期、认知偏差审计。**仅供统计建模与学习用途，不构成投资建议。**

> 说明：本目录是从 `.claude/skills/蒙特卡洛模拟/` 复制出来的可见副本。其中的 `SKILL.md`
> 是给 Claude Code 自动调用用的；**如果你用的是其他 AI 或想手动运行，看本 README 即可，
> 无需理会 SKILL.md。**

---

## 一、运行环境（换任何 AI 都需要先满足）

1. **Python 3.10+**（开发环境为 3.14）。
2. **安装依赖**：
   ```bash
   pip install -r requirements.txt
   ```
   依赖含 yfinance、pandas、numpy、matplotlib、scipy、python-docx、pymupdf 等。
3. **生成 PDF 需要浏览器**：脚本用 Microsoft Edge（Chromium）把网页排版打印成 PDF。
   - Windows 一般自带 Edge，默认路径：
     `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`
   - 若你的 Edge 不在此路径，或用 Chrome，请改 `pipeline/09_report_writer.py` 顶部的 `EDGE` 变量。
   - 没有浏览器也不影响 md/docx 生成，只是不出 PDF。

---

## 二、快速运行（用默认的 NVDA 跑一遍）

```bash
# 进入你希望存放产物的目录（产物会落在 当前目录/artifacts 下）
cd 任意你想放结果的文件夹

# 运行整条流水线
python "<本工具路径>/pipeline/run_all.py"
```

产物：
- `artifacts/data/`：原始/清洗数据、收益率统计、GBM 参数、模拟结果
- `artifacts/figures/`：6 张分析图 + 1 张汇总仪表盘 + `eq/`（公式图）
- `artifacts/reports/`：`NVDA_report.md` / `.docx` / `.pdf` / `.html`

## 三、换一只股票预测（核心用法）

换标的有**两个步骤**，第二步是报告质量的关键。

### 步骤 1：改参数（必做）

编辑 `pipeline/config/params.py`，在 `PARAMS` 字典里改两个值：

```python
PARAMS = {
    'ticker': 'AAPL',        # ← 改成目标股票代码（如 TSLA、MSFT、0700.HK）
    'company_cn': '苹果',     # ← 改成公司中文名
    ...                      # 其余（2 年区间、6 个月预测、10000 条路径、种子 42）一般不动
}
```

同时把 `pipeline/profile.py` 顶部的 `ticker` / `company_cn` / `report_date` 改成一致。

### 步骤 2：重写公司定性分析（关键，否则报告会"张冠李戴"）

报告里**所有数字都是脚本自动算的**（现价、分位、概率、敏感性表、历史涨跌幅、单日极值），
换股票会自动更新。**但报告里的文字分析**（业务基本面、上涨/下跌逻辑、风险事件、市场判断）
写死在 `pipeline/profile.py` 里——如果不改，就会出现"数字是苹果、分析却在讲英伟达 AI 芯片"的错乱。

所以要打开 `pipeline/profile.py`，按目标公司重写里面的文字字段。每个字段都有中文注释说明它
出现在报告的哪个位置，需要重写的有：

| 字段 | 用途 |
|------|------|
| `upside_driver` | 主要上行驱动（一句话） |
| `decision_implication` | 执行摘要的决策含义 |
| `drift_caveat` | 漂移假设的锚定提示 |
| `price_trend_note` | 历史走势点评 |
| `fundamentals`（列表） | 基本面逐条解读（收入/利润/产能/风险） |
| `fundamentals_verdict` | 基本面能否支撑漂移的判断 |
| `consensus_view` | 市场共识在定价什么 |
| `risk_reward_view` | 考虑风险后是否有吸引力 |
| `jump_risks` | GBM 没捕捉的跳跃风险事件 |
| `anchoring_note` / `availability_note` / `base_rate_note` | 偏差审计三处点评 |
| `what_changes`（列表） | 什么证据会改变结论 |

> **这一步正是 AI 发挥作用的地方**：让你的 AI 助手根据它对该公司的了解（或联网检索最新基本面）
> 来重写这些字段。保持批判性——诚实披露漂移依赖历史、强调肥尾与跳跃风险、给上行和下行同等分量、
> 不下买卖结论。当前 `profile.py` 里的英伟达内容就是写法样板。

### 步骤 3：运行

```bash
cd 你想放结果的目录
python "<本工具路径>/pipeline/run_all.py"
```

报告会命名为 `<股票代码>_report.md/.docx/.pdf`（如 `AAPL_report.pdf`）。

---

## 四、目录结构

```
pipeline/
├── run_all.py              # 一键按顺序跑全部脚本
├── config/
│   ├── params.py           # ★换标的改这里：ticker / company_cn / 区间 / 规模
│   └── style.py            # 图表样式 + 中文字体（一般不改）
├── 01_data_fetch.py        # 下载收盘价（yfinance，失败则回退模拟数据）
├── 02_data_clean.py        # 数据清洗
├── 03_price_viz.py         # 历史股价图
├── 04_returns_analysis.py  # 对数收益率 + 统计量（偏度/峰度等）
├── 05_gbm_modeling.py      # 估计 μ/σ + 5 条示例路径
├── 06_monte_carlo.py       # 10000 条路径模拟
├── 06b_var_analysis.py     # 5% VaR 下行风险图
├── 06c_return_dist.py      # 6 个月收益率分布图
├── 07_viz_summary.py       # 6 图汇总仪表盘
├── 09_report_writer.py     # 报告排版引擎（数值自动 + 公式图 + Edge 出 PDF）
└── profile.py              # ★换标的重写：公司定性叙述
references/
└── report-template.md      # 报告排版规范与 CSS（引擎已内置，供查阅）
requirements.txt            # Python 依赖
```

---

## 五、注意事项

- **数据来源**：yfinance 下载失败（无网络等）会自动回退到模拟数据并在终端打印来源；
  若用了模拟数据，请在解读时注明，不要当成真实历史。
- **公式渲染**：数学公式用 matplotlib 渲染成图片嵌入，三种格式里都清晰一致，不会乱码。
- **可复现**：随机种子固定为 42，同样输入每次结果一致。
- **单独运行某一步**：每个脚本都能独立 `python pipeline/0X_xxx.py` 运行（按编号顺序，后面的依赖前面的产物）。
- **产物位置**：默认落在"运行命令时所在目录"的 `artifacts/` 下；也可设环境变量 `MC_ARTIFACTS_DIR`
  指定其他位置。

