# -*- coding: utf-8 -*-
"""生成 NVDA 项目汇报 PDF：HTML + 出版级 CSS → Edge headless 出矢量 PDF。

聚焦「具体如何做这个项目」：多 Agent 架构、实施流程、关键算法、结果与质量保障。
真实数据取自 artifacts/，图表内嵌为 base64。
"""
from __future__ import annotations

import base64
import html as html_lib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "artifacts" / "figures"
DATA = ROOT / "artifacts" / "data"
PROMPT_OLD = ROOT / "10个agent初版职责提示词"
PROMPT_NEW = ROOT / "10个agent优化后职责提示词"
SRC = ROOT / "src"
OUT_DIR = ROOT / "output" / "pdf"
OUT_DIR.mkdir(parents=True, exist_ok=True)
HTML_PATH = OUT_DIR / "NVDA项目汇报.html"
PDF_PATH = OUT_DIR / "NVDA项目汇报.pdf"
EDGE = Path(r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")


def b64(path: Path) -> str:
    """图片转 base64 data URI，内嵌进 HTML 以保证 headless 可加载。"""
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def load_metrics() -> dict:
    """汇总汇报用到的真实数值。"""
    gbm = json.loads((DATA / "gbm_params.json").read_text(encoding="utf-8"))
    rs = json.loads((DATA / "return_stats.json").read_text(encoding="utf-8"))
    d = np.load(DATA / "mc_results.npz")
    fp = d["final_prices"]
    S0 = float(d["S0"])
    m = {
        "S0": S0,
        "n_sims": int(d["n_sims"]),
        "horizon": int(d["horizon_days"]),
        "mu_annual": gbm["mu_annual"],
        "sigma_annual": gbm["sigma_annual"],
        "mu_daily": gbm["mu_daily"],
        "sigma_daily": gbm["sigma_daily"],
        "ret_skew": rs["skew"],
        "ret_kurt": rs["kurtosis"],
        "ret_count": rs["count"],
        "mean": float(d["mean"]),
        "median": float(d["median"]),
        "std": float(d["std"]),
        "p5": float(d["p5"]),
        "p25": float(d["p25"]),
        "p75": float(d["p75"]),
        "p95": float(d["p95"]),
        "pmax": float(d["max"]),
        "pmin": float(d["min"]),
        "prob_up": float((fp > S0).mean()),
        "prob_dn20": float((fp < S0 * 0.8).mean()),
        "fp_skew": float(d["skewness"]),
    }
    m["median_ret"] = m["median"] / S0 - 1
    m["mean_ret"] = m["mean"] / S0 - 1
    m["var5_ret"] = m["p5"] / S0 - 1
    return m


CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: "Microsoft YaHei", "微软雅黑", sans-serif;
  color: #1a2230; font-size: 10.5pt; line-height: 1.75;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
.cover {
  height: 247mm; display: flex; flex-direction: column; justify-content: center;
  background: linear-gradient(150deg, #0b1f3a 0%, #123d6b 55%, #1f6f4a 100%);
  color: #fff; padding: 0 18mm; page-break-after: always; border-radius: 2px;
}
.cover .kicker { font-size: 12pt; letter-spacing: 6px; color: #8fd6b4; font-weight: 600; }
.cover h1 { font-size: 33pt; line-height: 1.25; margin: 14px 0 8px; font-weight: 800; }
.cover .sub { font-size: 14pt; color: #cfe2f7; font-weight: 400; margin-bottom: 40px; }
.cover .meta { font-size: 10.5pt; color: #b9cde4; line-height: 2.1; border-top: 1px solid rgba(255,255,255,.25); padding-top: 18px; width: 70%; }
.cover .meta b { color: #fff; font-weight: 600; }
.cover .tag { display:inline-block; margin-top: 26px; padding: 6px 16px; background: rgba(143,214,180,.18); border: 1px solid #8fd6b4; border-radius: 20px; color:#bff0d6; font-size: 9.5pt; }

h2 {
  font-size: 17pt; color: #0b1f3a; font-weight: 800; margin: 4px 0 14px;
  padding-bottom: 8px; border-bottom: 3px solid #123d6b; page-break-after: avoid;
}
h2 .num { color: #1f6f4a; margin-right: 10px; }
h3 { font-size: 12.5pt; color: #123d6b; font-weight: 700; margin: 18px 0 8px; page-break-after: avoid; }
p { margin: 7px 0; text-align: justify; }
.lead { font-size: 11pt; color: #2b3a52; background: #f1f6fb; border-left: 4px solid #1f6f4a; padding: 12px 16px; margin: 12px 0 18px; border-radius: 0 6px 6px 0; }
ul, ol { margin: 8px 0 8px 22px; }
li { margin: 5px 0; }
b, strong { color: #0b1f3a; }
.section { page-break-before: always; padding-top: 4px; }
code { font-family: "Consolas","Courier New",monospace; background:#eef2f7; padding:1px 5px; border-radius:3px; font-size:9.5pt; color:#123d6b; }

table { width:100%; border-collapse: collapse; margin: 12px 0; font-size: 9.8pt; page-break-inside: avoid; }
th { background:#123d6b; color:#fff; font-weight:600; padding:8px 10px; text-align:left; }
td { padding:7px 10px; border-bottom:1px solid #dce4ee; vertical-align: top; }
tr:nth-child(even) td { background:#f5f8fc; }
table.kv td:first-child { font-weight:600; color:#123d6b; width:32%; }

.figure { margin: 16px 0; text-align:center; page-break-inside: avoid; }
.figure img { max-width:100%; border:1px solid #d7dfe9; border-radius:6px; box-shadow:0 2px 8px rgba(11,31,58,.08); }
.figure .cap { font-size:9pt; color:#5a6b82; margin-top:6px; }

.cards { display:flex; gap:12px; margin:14px 0; flex-wrap:wrap; }
.card { flex:1; min-width:30%; background:#f1f6fb; border:1px solid #d7e2ef; border-radius:8px; padding:14px 16px; }
.card .big { font-size:20pt; font-weight:800; color:#1f6f4a; line-height:1.1; }
.card .lbl { font-size:9pt; color:#5a6b82; margin-top:4px; }

.flow { background:#0b1f3a; color:#cfe2f7; font-family:"Consolas",monospace; font-size:9pt;
  padding:16px 18px; border-radius:8px; line-height:1.85; white-space:pre; margin:14px 0; page-break-inside:avoid; }
.flow .a { color:#8fd6b4; font-weight:700; }
.note { font-size:9.3pt; color:#5a6b82; font-style:italic; margin-top:6px; }
.pagefoot { position: running(footer); }

/* ---------- 附录 ---------- */
.appendix-intro { font-size:10pt; color:#2b3a52; margin-bottom:6px; }
.agent-block { page-break-inside: avoid; margin: 18px 0 8px; }
.agent-title { font-size:11.5pt; font-weight:700; color:#0b1f3a; background:#eaf1f8;
  border-left:4px solid #1f6f4a; padding:6px 12px; border-radius:0 4px 4px 0; margin-bottom:8px; }
.compare { display:flex; gap:10px; align-items:stretch; }
.compare .col { flex:1; min-width:0; }
.compare .lab { font-size:8.8pt; font-weight:700; padding:3px 8px; border-radius:4px 4px 0 0; color:#fff; }
.compare .lab.old { background:#8a6d3b; }
.compare .lab.new { background:#1f6f4a; }
pre.code { background:#0d1b2a; color:#d6e2f0; font-family:"Consolas","Courier New",monospace;
  font-size:7.4pt; line-height:1.5; padding:10px 12px; border-radius:0 0 6px 6px; margin:0;
  white-space:pre-wrap; word-break:break-word; overflow-wrap:break-word; }
pre.code.full { border-radius:6px; font-size:7.8pt; margin:6px 0 14px; }
.code-cap { font-size:9pt; font-weight:700; color:#123d6b; margin:14px 0 4px; }
.toc { font-size:10pt; line-height:2; }
.toc .n { color:#1f6f4a; font-weight:700; display:inline-block; width:28px; }
"""


def section(num: str, title: str) -> str:
    return f'<h2><span class="num">{num}</span>{title}</h2>'


def fig(path: Path, cap: str) -> str:
    return f'<div class="figure"><img src="{b64(path)}"/><div class="cap">{cap}</div></div>'


# Agent 中文名映射，用于附录小节标题
AGENT_NAMES = {
    "00-orchestrator": "00 总控编排",
    "01-data-fetch": "01 数据获取",
    "02-data-clean": "02 数据清洗",
    "03-price-viz": "03 基础股价可视化",
    "04-returns-analysis": "04 收益率分析",
    "05-gbm-modeling": "05 GBM 建模",
    "06-monte-carlo": "06 蒙特卡洛风险分析",
    "07-viz-summary": "07 可视化汇总",
    "08-code-review": "08 代码检查",
    "09-report-writer": "09 报告写作",
}

# 流水线脚本与中文标题（按执行顺序）
SRC_FILES = [
    ("01_data_fetch.py", "01 数据获取"),
    ("02_data_clean.py", "02 数据清洗"),
    ("03_price_viz.py", "03 基础股价可视化"),
    ("04_returns_analysis.py", "04 收益率分析"),
    ("05_gbm_modeling.py", "05 GBM 建模"),
    ("06_monte_carlo.py", "06 蒙特卡洛模拟"),
    ("06b_var_analysis.py", "06b VaR 风险分析"),
    ("06c_return_dist.py", "06c 收益率分布"),
    ("07_viz_summary.py", "07 可视化汇总"),
    ("09_report_writer.py", "09 报告写作"),
]


def esc(text: str) -> str:
    """转义为 HTML 安全文本，供 <pre> 展示。"""
    return html_lib.escape(text)


def build_appendix() -> list[str]:
    """附录：每个 agent 优化前后提示词 + 全流程代码。"""
    out: list[str] = []

    # ---- 附录 A：提示词优化前后 ----
    out.append('<div class="section">')
    out.append(section("附录 A", "10 个 Agent 优化前后职责提示词"))
    out.append("""<p class="appendix-intro">每个 Agent 的职责提示词都经历了
<b>初版 → LangGPT 结构化优化</b>两个版本。左栏为初版，右栏为 LangGPT 优化版
（采用 Role / Profile / Skills / Rules / Workflow / OutputFormat 六段式结构）。
代码范例锁定区在优化中逐字保留、零改动。</p>""")
    for key, cn in AGENT_NAMES.items():
        old = (PROMPT_OLD / f"{key}.md").read_text(encoding="utf-8")
        new = (PROMPT_NEW / f"{key}.md").read_text(encoding="utf-8")
        out.append(f"""
<div class="agent-block">
  <div class="agent-title">{cn}　Agent（{key}）</div>
  <div class="compare">
    <div class="col"><div class="lab old">优化前 · 初版</div><pre class="code">{esc(old)}</pre></div>
    <div class="col"><div class="lab new">优化后 · LangGPT</div><pre class="code">{esc(new)}</pre></div>
  </div>
</div>""")
    out.append("</div>")

    # ---- 附录 B：全流程代码 ----
    out.append('<div class="section">')
    out.append(section("附录 B", "全流程代码展示"))
    out.append("""<p class="appendix-intro">以下为流水线各环节的核心 Python 脚本，
按执行顺序排列。代码精简专业、每步配中文注释，统一从 <code>config/</code> 读取参数与绘图样式。</p>""")
    for fname, cn in SRC_FILES:
        fpath = SRC / fname
        if not fpath.exists():
            continue
        code = fpath.read_text(encoding="utf-8")
        out.append(f'<div class="code-cap">{cn}　<code>src/{fname}</code></div>')
        out.append(f'<pre class="code full">{esc(code)}</pre>')
    out.append("</div>")
    return out

def build_html(m: dict) -> str:
    parts: list[str] = []
    parts.append(f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>{CSS}</style></head><body>""")

    # ---------- 封面 ----------
    parts.append(f"""
<div class="cover">
  <div class="kicker">QUANTITATIVE FORECASTING</div>
  <h1>英伟达（NVDA）股价预测<br>项目实施汇报</h1>
  <div class="sub">基于 GBM 几何布朗运动 × 蒙特卡洛模拟的多 Agent 工程实践</div>
  <div class="meta">
    <div><b>预测标的：</b>英伟达 NVDA &nbsp;·&nbsp; <b>数据区间：</b>2024-06 ~ 2026-06（近 2 年日频）</div>
    <div><b>预测周期：</b>未来 6 个月（{m['horizon']} 个交易日） &nbsp;·&nbsp; <b>模拟规模：</b>{m['n_sims']:,} 条路径</div>
    <div><b>技术栈：</b>Python · yfinance · pandas · NumPy · matplotlib · SciPy</div>
    <div><b>汇报日期：</b>2026 年 6 月 10 日</div>
  </div>
  <div class="tag">10 Agent 流水线 · 数据契约驱动 · 三格式出版级报告</div>
</div>""")

    # ---------- 1. 项目概述 ----------
    parts.append('<div class="section">')
    parts.append(section("01", "项目概述与目标"))
    parts.append(f"""
<div class="lead">用英伟达近 2 年的真实股价数据，估计其收益的统计规律，再用几何布朗运动驱动
{m['n_sims']:,} 次蒙特卡洛模拟，给出未来 6 个月股价的<b>概率分布</b>与<b>下行风险</b>——
不是一个"点预测"，而是一整张可能性地图。</div>

<p>本项目的核心不在于"预测出一个数字"，而在于<b>用一套可复现、可审核、模块化的工程流程</b>，
把一个量化预测任务拆解成 10 个职责单一的 Agent，像生产线一样串联起来，每一步都有明确的输入、
输出与质量门。下面这份汇报，重点讲<b>"我们具体是怎么做的"</b>。</p>

<h3>要做的三件事</h3>
<table class="kv">
  <tr><td>建模目标</td><td>刻画 NVDA 收益率的统计特征（漂移 μ、波动 σ、偏度、峰度），作为预测的概率基础</td></tr>
  <tr><td>预测目标</td><td>输出 6 个月后股价的完整分布：中位数、均值、5%/95% 分位、上涨概率、5% VaR 下行风险</td></tr>
  <tr><td>工程目标</td><td>多 Agent + 工作树隔离的可复现流水线，一次构建、换标的即可复用</td></tr>
</table>

<h3>关键约束</h3>
<ul>
  <li><b>数据真实可回退</b>：优先 yfinance 拉取真实数据，下载失败自动回退到"英伟达风格"模拟数据，保证流水线永远跑得通。</li>
  <li><b>每步经审核</b>：严格遵循"上一步产出经人工审核才进入下一步"的审核门机制。</li>
  <li><b>专业但不冗长</b>：每个脚本精简、配中文注释，适合教学与复现场景。</li>
  <li><b>中文图表无乱码</b>：全局统一 matplotlib 样式 + SimHei 字体 + 固定随机种子（seed=42）保证可复现。</li>
</ul>
</div>""")
    # ---------- 2. 实施流程 ----------
    parts.append('<div class="section">')
    parts.append(section("02", "实施流程：从方案到落地的四个阶段"))
    parts.append("""
<p>项目不是"一口气写完代码"，而是按<b>方案 → 构造 Agent → 提示词优化 → 运行流水线</b>四个阶段推进，
每个阶段都设审核门。这套节奏保证了方向正确、产出可控。</p>

<table>
  <tr><th style="width:8%">阶段</th><th style="width:26%">做什么</th><th>关键产物</th></tr>
  <tr><td><b>①</b></td><td>用 superpower 出详细方案</td><td>系统设计方案文档（架构、数据契约、技术栈、成功标准）</td></tr>
  <tr><td><b>②</b></td><td>构造 10 个 Agent + 初版职责提示词</td><td><code>.claude/agents/00~09.md</code>，含用户提供的 4 个代码范例</td></tr>
  <tr><td><b>③</b></td><td>用 LangGPT 优化每个提示词</td><td>结构化重写 + 提示词优化前后对比报告 MD</td></tr>
  <tr><td><b>④</b></td><td>串行运行流水线，逐 Agent 审核</td><td>全部数据、图表、三格式报告</td></tr>
</table>

<h3>Agent 间的数据契约（接口表）</h3>
<table>
  <tr><th style="width:22%">Agent</th><th style="width:30%">读取</th><th>产出</th></tr>
  <tr><td>01 数据获取</td><td>yfinance（失败→模拟）</td><td>raw.csv</td></tr>
  <tr><td>02 数据清洗</td><td>raw.csv</td><td>clean.csv（仅 Price，升序、无时区、去重去负）</td></tr>
  <tr><td>03 股价可视化</td><td>clean.csv</td><td>01_price_trend.png</td></tr>
  <tr><td>04 收益率分析</td><td>clean.csv</td><td>log_returns.csv · 02_returns.png · return_stats.json</td></tr>
  <tr><td>05 GBM 建模</td><td>log_returns.csv</td><td>gbm_params.json · 03_gbm_paths.png</td></tr>
  <tr><td>06 蒙特卡洛</td><td>gbm_params.json</td><td>mc_results.npz · 04/05/06 风险图</td></tr>
  <tr><td>07 可视化汇总</td><td>全部 figures</td><td>summary_dashboard.png</td></tr>
  <tr><td>08 代码检查</td><td>全部 src/*.py</td><td>code_review.md</td></tr>
  <tr><td>09 报告写作</td><td>全部产物</td><td>NVDA_report.md / docx / pdf / html</td></tr>
</table>

<h3>LangGPT 提示词优化 + 代码范例锁定红线</h3>
<p>第 ③ 阶段用 LangGPT 结构（Role / Profile / Skills / Rules / Workflow / OutputFormat）重写每个职责提示词，
让 Agent 的角色与工作流更清晰。但这里有一条<b>硬约束</b>：用户提供的 4 个代码范例（数据清洗 10 条要求、
股价图绘图规格、收益率分析公式、统一样式配色与种子）用锁定区标记圈出，<b>LangGPT 只优化"结构与表述"，
范例实质内容逐字保留、零改动</b>。优化前后对比报告中专门声明锁定区零改动。</p>
</div>""")
    # ---------- 3. 多 Agent 架构 ----------
    parts.append('<div class="section">')
    parts.append(section("03", "多 Agent 架构：怎么把任务拆成流水线"))
    parts.append("""
<p>我们把整个预测任务拆成 <b>10 个 Agent</b>，每个 Agent 只干一件事，实现为 Claude Code
子代理定义文件（<code>.claude/agents/*.md</code>）。文件包含 YAML 头（名称/职责/可用工具/模型）
与结构化职责提示词（角色、技能、规则、工作流、输出契约）。总控 Agent 作为编排者，按固定顺序
串行调度其余 9 个，每个完成后过审核门再推进。</p>

<div class="flow"><span class="a">总控 Agent (00-orchestrator)</span>  —— 编排调度 + 审核门管理
        │
        ▼
<span class="a">01 数据获取</span>  yfinance ─────────────────▶  raw.csv
        ▼
<span class="a">02 数据清洗</span>  去重/去负/排序/去时区 ──▶  clean.csv
        ▼
<span class="a">03 股价可视化</span>  历史走势折线 ──────────▶  01_price_trend.png
        ▼
<span class="a">04 收益率分析</span>  对数收益+正态拟合 ────▶  log_returns.csv · return_stats.json
        ▼
<span class="a">05 GBM 建模</span>  估计 μ/σ + 5 条路径 ──────▶  gbm_params.json
        ▼
<span class="a">06 蒙特卡洛</span>  10000 条路径 + VaR ───────▶  mc_results.npz · 风险图×3
        ▼
<span class="a">07 可视化汇总</span>  6 图拼总览仪表盘 ──────▶  summary_dashboard.png
        ▼
<span class="a">08 代码检查</span>  规范性/正确性审查 ──────▶  code_review.md
        ▼
<span class="a">09 报告写作</span>  出版级排版 ──────────────▶  NVDA_report.md / docx / pdf</div>

<h3>两个关键设计：隔离 + 数据契约</h3>
<table>
  <tr><th style="width:26%">机制</th><th>怎么做</th><th style="width:30%">解决什么问题</th></tr>
  <tr><td><b>工作树隔离</b></td><td>每个 Agent 在自己的 git worktree（<code>.claude/worktrees/&lt;agent&gt;</code>）里编写各自的 <code>src/*.py</code></td><td>并行编辑同名文件不会互相覆盖、产生乱码或冲突</td></tr>
  <tr><td><b>数据契约</b></td><td>所有 Agent 通过绝对路径共享同一个 <code>artifacts/</code> 目录；上游写文件、下游读文件，接口就是明确的文件名</td><td>隔离的工作树之间无需直接通信，串行依赖靠"文件落地"传递，不依赖 git 分支合并</td></tr>
</table>
<p class="note">数据契约是整套架构的脊梁——每个 Agent 的输入输出都是 artifacts/ 里的确定文件，
所以任何一步都能单独重跑、单独审核、单独替换，而不影响其他环节。</p>
</div>""")
    # ---------- 4. 数据与建模方法 ----------
    parts.append('<div class="section">')
    parts.append(section("04", "数据与建模：每一步在算什么"))
    parts.append(f"""
<h3>4.1 数据获取与清洗</h3>
<p>通过 yfinance 拉取 NVDA 近 2 年日频收盘价，共 <b>{m['ret_count']+1} 个交易日</b>
（{m['ret_count']+1} 条记录）。清洗环节逐条执行：日期索引化并升序、仅保留收盘价、转数值类型、
删缺失、删去 ≤0 的异常值、重复日期去重保留最后一条、去除时区信息。最新收盘价
<b>${m['S0']:.2f}</b> 作为预测起点 S₀。</p>
{fig(FIG / "01_price_trend.png", "图 1　NVDA 近 2 年历史收盘价走势")}

<h3>4.2 对数收益率分析</h3>
<p>对清洗后的价格计算日对数收益率 <code>r = ln(Pₜ / Pₜ₋₁)</code>，得到 {m['ret_count']} 个收益样本。
统计特征如下——这是后续 GBM 的参数来源，也是判断模型适配度的依据。</p>
<table class="kv">
  <tr><td>日均收益 μ</td><td>{m['mu_daily']*100:.4f}%</td></tr>
  <tr><td>日波动 σ</td><td>{m['sigma_daily']*100:.4f}%</td></tr>
  <tr><td>偏度 Skew</td><td>{m['ret_skew']:.3f}（左偏，下跌时更剧烈）</td></tr>
  <tr><td>峰度 Kurtosis</td><td>{m['ret_kurt']:.3f}（明显尖峰厚尾，极端波动多于正态）</td></tr>
</table>
{fig(FIG / "02_returns.png", "图 2　日对数收益率时序（左）与分布 + 正态拟合（右）")}
<p class="note">峰度 {m['ret_kurt']:.1f} 远高于正态的 3，说明 NVDA 极端行情比正态分布预期更频繁——
这是 GBM 的已知局限，我们在结论中如实指出。</p>

<h3>4.3 GBM 参数估计</h3>
<p>几何布朗运动假设股价满足 <code>dS = μS dt + σS dW</code>，其离散解为
<code>Sₜ₊₁ = Sₜ · exp[(μ − σ²/2)Δt + σ√Δt · Z]</code>，其中 Z ~ N(0,1)。
把日度参数按 252 个交易日年化：</p>
<div class="cards">
  <div class="card"><div class="big">{m['mu_annual']*100:.1f}%</div><div class="lbl">年化漂移 μ（μ_daily × 252）</div></div>
  <div class="card"><div class="big">{m['sigma_annual']*100:.1f}%</div><div class="lbl">年化波动 σ（σ_daily × √252）</div></div>
  <div class="card"><div class="big">${m['S0']:.2f}</div><div class="lbl">预测起点 S₀（最新收盘价）</div></div>
</div>
{fig(FIG / "03_gbm_paths.png", "图 3　GBM 模拟的 5 条未来价格路径示例")}
</div>""")
    # ---------- 5. 蒙特卡洛结果 ----------
    parts.append('<div class="section">')
    parts.append(section("05", "蒙特卡洛模拟：预测结果与风险"))
    parts.append(f"""
<p>用上面估计的 μ、σ，一次性向量化模拟 <b>{m['n_sims']:,} 条</b> 未来 {m['horizon']} 个交易日
（约 6 个月）的价格路径，再取每条路径的终值汇成分布。这就是我们的"预测"——一张概率地图，
而非单一数字。</p>

<div class="cards">
  <div class="card"><div class="big">${m['median']:.0f}</div><div class="lbl">中位数预测价（{m['median_ret']*100:+.1f}%）</div></div>
  <div class="card"><div class="big">${m['mean']:.0f}</div><div class="lbl">均值预测价（{m['mean_ret']*100:+.1f}%）</div></div>
  <div class="card"><div class="big">{m['prob_up']*100:.0f}%</div><div class="lbl">6 个月后上涨概率</div></div>
</div>

<table class="kv">
  <tr><td>5% 分位（悲观）</td><td>${m['p5']:.0f}　对应收益 {m['var5_ret']*100:.1f}%</td></tr>
  <tr><td>25% 分位</td><td>${m['p25']:.0f}</td></tr>
  <tr><td>75% 分位</td><td>${m['p75']:.0f}</td></tr>
  <tr><td>95% 分位（乐观）</td><td>${m['p95']:.0f}</td></tr>
  <tr><td><b>5% VaR（下行风险）</b></td><td><b>6 个月内有 5% 概率亏损超过 {abs(m['var5_ret'])*100:.0f}%</b>（跌破 ${m['p5']:.0f}）</td></tr>
  <tr><td>跌超 20% 概率</td><td>{m['prob_dn20']*100:.0f}%</td></tr>
</table>

{fig(FIG / "04_mc_dist.png", f"图 4　{m['n_sims']:,} 条路径的终值扇形图（90%/50% 置信带 + 中位数路径）")}
{fig(FIG / "05_var.png", "图 5　终值分布与 5% VaR（在险价值）标注")}
{fig(FIG / "06_return_dist.png", "图 6　6 个月收益率分布")}

<div class="lead">结论要诚实：终值分布<b>右偏</b>（偏度 {m['fp_skew']:.2f}），意味着上行空间大但概率偏低、
下行更集中——中位数 {m['median_ret']*100:+.1f}% 比均值 {m['mean_ret']*100:+.1f}% 更能代表"典型情形"。
GBM 不刻画厚尾与跳跃，真实极端行情可能比模拟更剧烈，本预测仅供风险参考，不构成投资建议。</div>
</div>""")
    # ---------- 6. 汇总 + 质量保障 + 交付 ----------
    parts.append('<div class="section">')
    parts.append(section("06", "可视化汇总、质量保障与交付物"))
    parts.append(f"""
<p>第 07 个 Agent 把前面六张图拼成一张总览仪表盘，一眼看完全流程；第 08 个 Agent 做代码审查；
第 09 个 Agent 生成出版级报告。</p>
{fig(FIG / "summary_dashboard.png", "图 7　六合一总览仪表盘（历史走势 / 收益率 / GBM 路径 / 终值分布 / VaR / 收益分布）")}

<h3>质量保障：怎么保证可信</h3>
<table>
  <tr><th style="width:28%">维度</th><th>做法</th></tr>
  <tr><td><b>可复现</b></td><td>固定随机种子 seed=42，统一 matplotlib rcParams 与配色，任何人重跑结果一致</td></tr>
  <tr><td><b>代码检查</b></td><td>08 Agent 审查全部 src/*.py 的规范性与正确性，输出 code_review.md</td></tr>
  <tr><td><b>数据可回退</b></td><td>yfinance 下载失败自动切换"英伟达风格"模拟数据，流水线永不中断</td></tr>
  <tr><td><b>诚实披露局限</b></td><td>报告明确指出 GBM 不刻画厚尾/跳跃，预测为概率参考而非投资建议</td></tr>
  <tr><td><b>人工审核门</b></td><td>每个 Agent 产出经审核才推进，错误不会向下游传播</td></tr>
</table>

<h3>最终交付物</h3>
<table>
  <tr><th style="width:30%">类别</th><th>内容</th></tr>
  <tr><td>系统设计与对比报告</td><td>多 Agent 设计方案 · LangGPT 提示词优化前后对比报告</td></tr>
  <tr><td>10 个 Agent 定义</td><td><code>.claude/agents/00~09.md</code> 职责提示词</td></tr>
  <tr><td>流水线代码</td><td><code>src/01~09.py</code> + 集中配置 <code>config/params.py · style.py</code></td></tr>
  <tr><td>数据与图表</td><td>artifacts/data（含 mc_results.npz）+ 7 张专业图表</td></tr>
  <tr><td>预测报告</td><td>NVDA_report 的 <b>md / docx / pdf / html</b> 四格式</td></tr>
  <tr><td>可复用 Skill</td><td>「蒙特卡洛模拟」skill——改 params + 重写 profile 即可换标的复用</td></tr>
</table>

<div class="lead">一句话总结：我们没有去赌一个股价数字，而是搭了一条<b>可审核、可复现、可复用</b>的
量化预测生产线。换一只股票，只要改两处配置就能重新跑出一整套专业报告。</div>
</div>""")

    # ---------- 附录 ----------
    parts.extend(build_appendix())

    parts.append("</body></html>")
    return parts


def main() -> None:
    m = load_metrics()
    html = "\n".join(build_html(m))
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"[1/2] HTML 已写出：{HTML_PATH}  ({len(html):,} 字符)")

    if PDF_PATH.exists():
        PDF_PATH.unlink()
    cmd = [
        str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}", HTML_PATH.as_uri(),
    ]
    subprocess.run(cmd, check=True, timeout=120)
    size = PDF_PATH.stat().st_size if PDF_PATH.exists() else 0
    if not size:
        print("[2/2] PDF 生成失败", file=sys.stderr)
        sys.exit(1)
    print(f"[2/2] PDF 已生成：{PDF_PATH}  ({size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
