# -*- coding: utf-8 -*-
"""生成 NVDA vs INTC 股票预测对比报告 PDF。

先用 matplotlib 生成对比图表，再 HTML + 出版级 CSS → Edge headless 出矢量 PDF。
数据取自两个项目的 mc_results.npz / gbm_params.json / return_stats.json。
"""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
NVDA_DATA = ROOT / "artifacts" / "data"
INTC_DATA = ROOT / "英特尔" / "artifacts" / "data"
OUT_DIR = ROOT / "output" / "pdf"
CMP_FIG = OUT_DIR / "compare_assets"
CMP_FIG.mkdir(parents=True, exist_ok=True)
HTML_PATH = OUT_DIR / "NVDA_vs_INTC对比报告.html"
PDF_PATH = OUT_DIR / "NVDA_vs_INTC对比报告.pdf"
EDGE = Path(r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")

# 品牌色：NVDA 英伟达绿，INTC 英特尔蓝
C_NVDA = "#76b900"
C_INTC = "#0068b5"
C_INK = "#1a2230"
C_GRID = "#d7dfe9"

# 中文字体
for fp in [r"C:/Windows/Fonts/msyh.ttc", r"C:/Windows/Fonts/simhei.ttf"]:
    if Path(fp).exists():
        font_manager.fontManager.addfont(fp)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 11


def load(tag: str, data_dir: Path) -> dict:
    """读取一家公司的全部预测指标。"""
    gbm = json.loads((data_dir / "gbm_params.json").read_text(encoding="utf-8"))
    rs = json.loads((data_dir / "return_stats.json").read_text(encoding="utf-8"))
    d = np.load(data_dir / "mc_results.npz")
    fp = d["final_prices"]
    S0 = float(d["S0"])
    return {
        "tag": tag, "S0": S0, "fp": fp,
        "mu": gbm["mu_annual"], "sigma": gbm["sigma_annual"],
        "skew_ret": rs["skew"], "kurt": rs["kurtosis"],
        "mean": float(d["mean"]), "median": float(d["median"]), "std": float(d["std"]),
        "p5": float(d["p5"]), "p25": float(d["p25"]), "p75": float(d["p75"]),
        "p95": float(d["p95"]), "skew_fp": float(d["skewness"]),
        "median_ret": float(d["median"]) / S0 - 1,
        "mean_ret": float(d["mean"]) / S0 - 1,
        "var5_ret": float(d["p5"]) / S0 - 1,
        "p95_ret": float(d["p95"]) / S0 - 1,
        "prob_up": float((fp > S0).mean()),
        "prob_15x": float((fp > S0 * 1.5).mean()),
        "prob_dn20": float((fp < S0 * 0.8).mean()),
        "disp": float(d["std"]) / S0,
    }


# 占位：后续追加 图表生成 / CSS / HTML / main


def _style_ax(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#9aa7b8")
    ax.grid(axis="y", color=C_GRID, lw=0.8, alpha=0.7)
    ax.set_axisbelow(True)


def fig_return_hist(n: dict, i: dict) -> Path:
    """归一化 6 个月收益率分布叠加图（最公平的对比口径）。"""
    nr = n["fp"] / n["S0"] - 1
    ir = i["fp"] / i["S0"] - 1
    fig, ax = plt.subplots(figsize=(9.2, 4.2), dpi=200)
    bins = np.linspace(-0.8, 1.6, 90)
    ax.hist(nr, bins=bins, color=C_NVDA, alpha=0.55, label="NVDA 英伟达", density=True)
    ax.hist(ir, bins=bins, color=C_INTC, alpha=0.50, label="INTC 英特尔", density=True)
    ax.axvline(0, color="#5a6b82", lw=1.1, ls="--")
    ax.axvline(n["median_ret"], color=C_NVDA, lw=1.8)
    ax.axvline(i["median_ret"], color=C_INTC, lw=1.8)
    ax.axvline(n["var5_ret"], color=C_NVDA, lw=1.4, ls=":")
    ax.axvline(i["var5_ret"], color=C_INTC, lw=1.4, ls=":")
    ax.set_xlabel("6 个月持有期收益率")
    ax.set_ylabel("概率密度")
    ax.set_xlim(-0.8, 1.6)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0%}")
    ax.legend(frameon=False, fontsize=11, loc="upper right")
    ax.set_title("收益率分布对比（实线=中位数，点线=5% VaR）", fontsize=12, color=C_INK, pad=10)
    _style_ax(ax)
    fig.tight_layout()
    p = CMP_FIG / "cmp_return_hist.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    return p


def fig_risk_return(n: dict, i: dict) -> Path:
    """风险-收益散点：横轴年化波动，纵轴年化漂移，等夏普射线。"""
    fig, ax = plt.subplots(figsize=(5.6, 4.4), dpi=200)
    for d, c in [(n, C_NVDA), (i, C_INTC)]:
        ax.scatter(d["sigma"], d["mu"], s=420, color=c, zorder=5, edgecolor="white", lw=2)
        ax.annotate(d["tag"], (d["sigma"], d["mu"]), color=c, fontweight="bold",
                    fontsize=12, ha="center", va="center", zorder=6,
                    xytext=(0, 0), textcoords="offset points")
    # 等风险补偿射线（μ/σ 相同 → 同一条过原点直线）
    xs = np.linspace(0, 0.6, 50)
    ax.plot(xs, (n["mu"] / n["sigma"]) * xs, color="#9aa7b8", lw=1.0, ls="--", zorder=1)
    ax.text(0.50, (n["mu"] / n["sigma"]) * 0.50, "等风险补偿线\nμ/σ≈0.57", fontsize=8.5,
            color="#5a6b82", va="bottom")
    ax.set_xlabel("年化波动率 σ（风险）")
    ax.set_ylabel("年化漂移 μ（预期回报）")
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    ax.set_xlim(0, 0.6); ax.set_ylim(0, 0.35)
    ax.set_title("风险-收益定位", fontsize=12, color=C_INK, pad=10)
    _style_ax(ax)
    ax.grid(axis="both", color=C_GRID, lw=0.8, alpha=0.6)
    fig.tight_layout()
    p = CMP_FIG / "cmp_risk_return.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    return p


def fig_prob_bars(n: dict, i: dict) -> Path:
    """关键概率对比条形图。"""
    labels = ["上涨概率", "涨破 1.5×\n(强势上行)", "跌破 0.8×\n(显著下行)"]
    nv = [n["prob_up"], n["prob_15x"], n["prob_dn20"]]
    iv = [i["prob_up"], i["prob_15x"], i["prob_dn20"]]
    x = np.arange(len(labels)); w = 0.36
    fig, ax = plt.subplots(figsize=(5.6, 4.4), dpi=200)
    b1 = ax.bar(x - w/2, nv, w, color=C_NVDA, label="NVDA")
    b2 = ax.bar(x + w/2, iv, w, color=C_INTC, label="INTC")
    for bars in (b1, b2):
        for r in bars:
            ax.text(r.get_x() + r.get_width()/2, r.get_height() + 0.01,
                    f"{r.get_height():.0%}", ha="center", fontsize=9.5, color=C_INK)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=10)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_ylim(0, max(nv + iv) * 1.25)
    ax.legend(frameon=False, fontsize=11)
    ax.set_title("关键事件概率对比", fontsize=12, color=C_INK, pad=10)
    _style_ax(ax)
    fig.tight_layout()
    p = CMP_FIG / "cmp_prob_bars.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    return p


def fig_fan(n: dict, i: dict) -> Path:
    """两家终值分位区间对比（箱形 / 区间棒）。"""
    fig, ax = plt.subplots(figsize=(9.2, 3.4), dpi=200)
    rows = [(n, C_NVDA, 1), (i, C_INTC, 0)]
    for d, c, y in rows:
        r5, r25, r50, r75, r95 = (d["p5"]/d["S0"]-1, d["p25"]/d["S0"]-1,
                                   d["median_ret"], d["p75"]/d["S0"]-1, d["p95"]/d["S0"]-1)
        ax.plot([r5, r95], [y, y], color=c, lw=2.2, alpha=0.45, zorder=2)
        ax.plot([r25, r75], [y, y], color=c, lw=11, alpha=0.65, solid_capstyle="round", zorder=3)
        ax.scatter([r50], [y], s=130, color="white", edgecolor=c, lw=2.5, zorder=5)
        ax.text(r5, y + 0.18, f"{r5:+.0%}", color=c, fontsize=8.5, ha="center")
        ax.text(r95, y + 0.18, f"{r95:+.0%}", color=c, fontsize=8.5, ha="center")
        ax.text(r50, y - 0.26, f"中位 {r50:+.1%}", color=c, fontsize=9, ha="center", fontweight="bold")
        ax.text(-0.92, y, d["tag"], color=c, fontsize=12, fontweight="bold", va="center", ha="right")
    ax.axvline(0, color="#5a6b82", lw=1.0, ls="--")
    ax.set_xlim(-1.0, 1.7); ax.set_ylim(-0.6, 1.6)
    ax.set_yticks([])
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0%}")
    ax.set_xlabel("6 个月收益率分位区间（细线 5–95%，粗棒 25–75%，圆点=中位数）")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#9aa7b8")
    ax.grid(axis="x", color=C_GRID, lw=0.8, alpha=0.6)
    fig.tight_layout()
    p = CMP_FIG / "cmp_fan.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    return p


# 占位：后续追加 CSS / HTML / main


def b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family:"Microsoft YaHei","微软雅黑",sans-serif; color:#1a2230; font-size:10.5pt; line-height:1.75;
  -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.cover { height:250mm; display:flex; flex-direction:column; justify-content:center;
  background:linear-gradient(135deg,#0a1428 0%,#10243f 50%,#0a2e1a 100%); color:#fff; padding:0 18mm;
  page-break-after:always; }
.cover .kicker { font-size:12pt; letter-spacing:5px; color:#9fe06a; font-weight:600; }
.cover h1 { font-size:30pt; line-height:1.25; margin:14px 0 6px; font-weight:800; }
.cover .vs { font-size:40pt; font-weight:800; margin:18px 0; }
.cover .vs .n { color:#9fe06a; } .cover .vs .i { color:#5aa9e6; } .cover .vs .x { color:#fff; font-size:22pt; margin:0 14px; }
.cover .sub { font-size:13.5pt; color:#cfe2f7; margin-bottom:38px; }
.cover .meta { font-size:10pt; color:#b9cde4; line-height:2.1; border-top:1px solid rgba(255,255,255,.25); padding-top:16px; width:74%; }
.cover .meta b { color:#fff; }
.cover .tag { display:inline-block; margin-top:24px; padding:6px 16px; background:rgba(159,224,106,.15); border:1px solid #9fe06a; border-radius:20px; color:#c8f0a0; font-size:9.5pt; }

h2 { font-size:16.5pt; color:#0a1428; font-weight:800; margin:4px 0 13px; padding-bottom:8px;
  border-bottom:3px solid #10243f; page-break-after:avoid; }
h2 .num { color:#0a2e1a; margin-right:10px; }
h3 { font-size:12.5pt; color:#10243f; font-weight:700; margin:16px 0 7px; page-break-after:avoid; }
p { margin:7px 0; text-align:justify; }
.lead { font-size:11pt; color:#2b3a52; background:#f0f5fb; border-left:4px solid #0a2e1a; padding:12px 16px; margin:12px 0 16px; border-radius:0 6px 6px 0; }
ul,ol { margin:8px 0 8px 22px; } li { margin:5px 0; }
b,strong { color:#0a1428; }
.section { page-break-before:always; padding-top:4px; }
code { font-family:"Consolas",monospace; background:#eef2f7; padding:1px 5px; border-radius:3px; font-size:9.5pt; color:#10243f; }

table { width:100%; border-collapse:collapse; margin:12px 0; font-size:9.8pt; page-break-inside:avoid; }
th { background:#10243f; color:#fff; font-weight:600; padding:8px 10px; text-align:left; }
td { padding:7px 10px; border-bottom:1px solid #dce4ee; vertical-align:top; }
tr:nth-child(even) td { background:#f5f8fc; }
td.nvda { color:#5c8f00; font-weight:600; } td.intc { color:#0068b5; font-weight:600; }
td.win { background:#eef7e0 !important; font-weight:700; }
table.kv td:first-child { font-weight:600; color:#10243f; width:34%; }

.figure { margin:14px 0; text-align:center; page-break-inside:avoid; }
.figure img { max-width:100%; border:1px solid #d7dfe9; border-radius:6px; box-shadow:0 2px 8px rgba(10,20,40,.08); }
.figure .cap { font-size:9pt; color:#5a6b82; margin-top:6px; }
.two { display:flex; gap:12px; align-items:flex-start; } .two .figure { flex:1; margin:6px 0; }

.cards { display:flex; gap:12px; margin:14px 0; flex-wrap:wrap; }
.card { flex:1; min-width:30%; border-radius:8px; padding:13px 15px; }
.card.n { background:#f1f8e6; border:1px solid #c5e39a; }
.card.i { background:#eaf3fb; border:1px solid #a9d2ef; }
.card .big { font-size:19pt; font-weight:800; line-height:1.1; }
.card.n .big { color:#5c8f00; } .card.i .big { color:#0068b5; }
.card .lbl { font-size:8.8pt; color:#5a6b82; margin-top:4px; }
.verdict { background:linear-gradient(135deg,#0a2e1a,#10243f); color:#fff; border-radius:10px; padding:18px 22px; margin:16px 0; }
.verdict h3 { color:#9fe06a; margin-top:0; } .verdict p { color:#e8f0f8; }
.note { font-size:9.3pt; color:#5a6b82; font-style:italic; margin-top:6px; }
.disc { font-size:8.8pt; color:#7a8699; border-top:1px solid #dce4ee; margin-top:18px; padding-top:10px; }
"""


def section(num: str, title: str) -> str:
    return f'<h2><span class="num">{num}</span>{title}</h2>'


def fig_block(path: Path, cap: str) -> str:
    return f'<div class="figure"><img src="{b64(path)}"/><div class="cap">{cap}</div></div>'


# 占位：后续追加 build_html / main


def build_html(n: dict, i: dict, figs: dict) -> str:
    P = []
    P.append(f"<!DOCTYPE html><html lang=zh-CN><head><meta charset=utf-8><style>{CSS}</style></head><body>")

    # 封面
    P.append(f"""
<div class="cover">
  <div class="kicker">STOCK FORECAST · COMPARATIVE ANALYSIS</div>
  <h1>英伟达 与 英特尔<br>股价预测对比报告</h1>
  <div class="vs"><span class="n">NVDA</span><span class="x">VS</span><span class="i">INTC</span></div>
  <div class="sub">基于 GBM 几何布朗运动 × 蒙特卡洛模拟的同口径横向对比</div>
  <div class="meta">
    <div><b>估值日：</b>2026-06-10 &nbsp;·&nbsp; <b>预测期：</b>未来 6 个月（126 个交易日）</div>
    <div><b>模拟规模：</b>各 10,000 条路径 &nbsp;·&nbsp; <b>随机种子：</b>42（可复现）</div>
    <div><b>现价：</b>NVDA ${n['S0']:.2f} &nbsp;·&nbsp; INTC ${i['S0']:.2f}</div>
    <div><b>方法：</b>同一模型、同一方法、同一估值日，保证可比性</div>
  </div>
  <div class="tag">同口径对比 · 风险-收益定位 · 投资取舍结论</div>
</div>""")

    # 1. 概述 + 核心指标表
    P.append('<div class="section">')
    P.append(section("01", "对比概述与核心指标"))
    P.append("""
<div class="lead">两份报告采用<b>完全相同</b>的模型（GBM）、方法（10,000 条蒙特卡洛路径）、
估值日（2026-06-10）与预测期（6 个月），因此可以做严格的同口径横向对比。本报告不预测单一价格，
而是比较两家股票<b>未来 6 个月收益的概率分布形态、风险结构与投资性价比</b>。</div>""")
    def w(cond):  # 胜出方高亮类
        return ' class="win"'
    P.append(f"""
<table>
  <tr><th style="width:30%">维度</th><th>NVDA 英伟达</th><th>INTC 英特尔</th><th style="width:20%">解读</th></tr>
  <tr><td>现价 S₀</td><td class="nvda">${n['S0']:.2f}</td><td class="intc">${i['S0']:.2f}</td><td>—</td></tr>
  <tr><td>年化漂移 μ（预期回报）</td><td class="nvda">{n['mu']:.1%}</td><td class="intc">{i['mu']:.1%}</td><td>NVDA 更高</td></tr>
  <tr><td>年化波动 σ（风险）</td><td class="nvda">{n['sigma']:.1%}</td><td class="intc">{i['sigma']:.1%}</td><td>INTC 更稳</td></tr>
  <tr><td><b>风险补偿 μ/σ</b></td><td class="nvda">{n['mu']/n['sigma']:.3f}</td><td class="intc">{i['mu']/i['sigma']:.3f}</td><td><b>几乎相同</b></td></tr>
  <tr><td>中位数终值（典型情形）</td><td class="nvda">${n['median']:.0f}（{n['median_ret']:+.1%}）</td><td class="intc">${i['median']:.0f}（{i['median_ret']:+.1%}）</td><td>NVDA 略高</td></tr>
  <tr><td>均值终值</td><td class="nvda">${n['mean']:.0f}（{n['mean_ret']:+.1%}）</td><td class="intc">${i['mean']:.0f}（{i['mean_ret']:+.1%}）</td><td>NVDA 略高</td></tr>
  <tr><td>6 个月上涨概率</td><td class="nvda">{n['prob_up']:.1%}</td><td class="intc">{i['prob_up']:.1%}</td><td>相近</td></tr>
  <tr><td>涨破 1.5×（强势上行）</td><td class="nvda">{n['prob_15x']:.1%}</td><td class="intc">{i['prob_15x']:.1%}</td><td>NVDA 上行尾厚</td></tr>
  <tr><td>5% VaR（最差 5% 回撤）</td><td class="nvda">{n['var5_ret']:.1%}</td><td class="intc">{i['var5_ret']:.1%}</td><td>INTC 回撤浅</td></tr>
  <tr><td>95% 分位（乐观上行）</td><td class="nvda">{n['p95_ret']:+.1%}</td><td class="intc">{i['p95_ret']:+.1%}</td><td>NVDA 空间大</td></tr>
  <tr><td>离散度（std/现价）</td><td class="nvda">{n['disp']:.1%}</td><td class="intc">{i['disp']:.1%}</td><td>INTC 更集中</td></tr>
  <tr><td>日收益超额峰度</td><td class="nvda">{n['kurt']:.2f}（厚尾）</td><td class="intc">{i['kurt']:.2f}（近正态）</td><td>INTC 更温顺</td></tr>
</table>
<p class="note">注：μ/σ 为风险补偿的近似度量；两家几乎相等（约 0.57），是本报告最关键的发现之一。</p>
</div>""")
    return P


# 占位：后续追加 其余章节 / main


def build_html_rest(P, n, i, figs):
    # 2. 分布与风险结构对比
    P.append('<div class="section">')
    P.append(section("02", "分布形态与风险结构对比"))
    P.append("""
<p>把两家未来 6 个月的收益率分布画在同一坐标系下，差异一目了然：NVDA（绿）分布更宽、
右尾更长；INTC（蓝）更集中、形态更对称。这正是"高波动双向极端"与"中波动温顺"两种风险形态的直观体现。</p>""")
    P.append(fig_block(figs["hist"], "图 1　NVDA vs INTC 6 个月收益率分布（归一化口径，最公平的对比基准）"))
    P.append(fig_block(figs["fan"], "图 2　收益率分位区间对比：NVDA 区间显著更宽，上下行幅度都更大"))
    P.append(f"""
<h3>读图要点</h3>
<ul>
  <li><b>中位数几乎重合</b>：NVDA {n['median_ret']:+.1%}、INTC {i['median_ret']:+.1%}，"典型情形"下两者预期回报接近。</li>
  <li><b>NVDA 尾部双向更厚</b>：上行 95% 分位达 {n['p95_ret']:+.0%}（INTC {i['p95_ret']:+.0%}），
      但下行 5% VaR 也深至 {n['var5_ret']:.0%}（INTC {i['var5_ret']:.0%}）。</li>
  <li><b>INTC 更"窄"</b>：离散度 {i['disp']:.0%} 低于 NVDA 的 {n['disp']:.0%}，意味着结果不确定性更小、过程更平稳。</li>
  <li><b>厚尾差异</b>：NVDA 日收益超额峰度 {n['kurt']:.1f} 显著厚尾，真实极端涨跌比正态更频繁；INTC 仅 {i['kurt']:.2f}，接近正态。</li>
</ul>
</div>""")

    # 3. 风险-收益定位 + 概率
    P.append('<div class="section">')
    P.append(section("03", "风险-收益定位与关键概率"))
    P.append("""
<p>把两家放到"风险-收益"坐标里看：NVDA 在更高波动的位置换取更高漂移，INTC 则以更低波动换取略低漂移。
关键在于——<b>两点几乎落在同一条过原点的射线上</b>，说明单位风险换来的预期回报几乎相同。</p>
<div class="two">""")
    P.append(fig_block(figs["rr"], "图 3　风险-收益定位：两家几乎在同一条等风险补偿线上"))
    P.append(fig_block(figs["bars"], "图 4　关键事件概率对比"))
    P.append("</div>")
    P.append(f"""
<div class="cards">
  <div class="card n"><div class="big">{n['mu']/n['sigma']:.3f}</div><div class="lbl">NVDA 风险补偿 μ/σ</div></div>
  <div class="card i"><div class="big">{i['mu']/i['sigma']:.3f}</div><div class="lbl">INTC 风险补偿 μ/σ</div></div>
  <div class="card n" style="background:#f5f7fa;border-color:#dce4ee"><div class="big" style="color:#10243f">≈ 0</div><div class="lbl">两者差异（可忽略）</div></div>
</div>
<p>这条"等风险补偿线"是全报告的核心：<b>选择不取决于"哪个回报率高"，而取决于你想要哪一种风险形态</b>，
以及——更重要的——<b>哪一家的漂移 μ 更可信</b>。</p>
</div>""")

    # 4. 漂移可信度（质的差异）
    P.append('<div class="section">')
    P.append(section("04", "关键差异：漂移 μ 的可信度"))
    P.append(f"""
<div class="lead">数据表上看不到、却决定结论的，是两家漂移 μ 的<b>质量</b>。同样是"历史年化收益"，
NVDA 的 {n['mu']:.0%} 背后是已兑现的 AI 算力霸主业绩；INTC 的 {i['mu']:.0%} 被它自己的报告判定为
"可能锚定于一段不可重复的行情"。</div>

<h3>NVDA：漂移有真实业绩支撑</h3>
<p>英伟达是 AI 算力的绝对龙头，数据中心 GPU 需求与现金流真实兑现，护城河清晰。高漂移虽也含高估值预期，
但其增长由<b>已发生的业绩</b>驱动，μ 的"质量"相对扎实。代价是真实的高波动与厚尾（超额峰度 {n['kurt']:.1f}），
极端单日涨跌比模型假设更频繁。</p>

<h3>INTC：漂移押注单一转型叙事</h3>
<p>英特尔报告<b>自我披露</b>：21.7% 的漂移锚定于近 2 年 +54.2% 的行情，而这段行情"由预期驱动、而非业绩驱动"；
上行<b>完全依赖代工（Foundry）转型这一单点叙事兑现</b>。报告自评存在显著的<b>锚定偏差</b>与
<b>基率忽视</b>——历史上大型半导体公司完成制程级反转的成功基率很低、周期很长。换言之，
INTC 那个看似不错的 μ，<b>可能根本不可重复</b>，一旦代工时间表延误或证伪就会剧烈回调。</p>

<table>
  <tr><th style="width:22%">维度</th><th>NVDA</th><th>INTC</th></tr>
  <tr><td>漂移来源</td><td class="nvda">已兑现的 AI 业绩与现金流</td><td class="intc">尚未发生的代工转型预期</td></tr>
  <tr><td>上行逻辑</td><td class="nvda">多引擎（数据中心/AI/网络）</td><td class="intc">单点叙事（Foundry 拐点）</td></tr>
  <tr><td>报告自评偏差</td><td class="nvda">高估值，但漂移质量扎实</td><td class="intc">锚定 + 基率忽视，漂移或不可重复</td></tr>
  <tr><td>主要脆弱性</td><td class="nvda">高波动、厚尾、估值压缩</td><td class="intc">转型证伪、估值压缩（三位数 PE）</td></tr>
</table>
<p class="note">两家共同的盲区：GBM 都不刻画跳跃事件与估值压缩，真实下行可能比 5% VaR 更深。</p>
</div>""")
    return P


# 占位：追加 结论章节 / main


def build_conclusion(P, n, i):
    # 5. 结论 + 投资取舍
    P.append('<div class="section">')
    P.append(section("05", "结论与投资取舍"))
    P.append("""
<h3>三句话总结</h3>
<ul>
  <li><b>模型层面的性价比几乎相同。</b>两家风险补偿 μ/σ 约 0.57，单位风险换来的预期回报基本相等——
      这不是"高风险换高收益"的简单取舍。</li>
  <li><b>风险形态不同。</b>NVDA 是"高波动、双向极端、上行尾厚"；INTC 是"中波动、形态温顺、分布更窄"。</li>
  <li><b>漂移可信度不同（决定性差异）。</b>NVDA 的预期回报有已兑现业绩支撑；INTC 的预期回报押注一个
      连其自身报告都打问号的代工转型故事。</li>
</ul>

<div class="verdict">
  <h3>要买的话，选哪个？ → 在两份报告框架内，倾向 NVDA</h3>
  <p><b>① 漂移质量更高。</b>风险补偿既然相同，就该选预期回报有真实业绩支撑的一方。NVDA 的漂移来自
  AI 龙头的实际盈利；INTC 的漂移被判定"可能锚定于不可重复的行情"，且系于代工转型这一单点叙事。</p>
  <p><b>② 赔付结构更优。</b>承担相近的单位风险，NVDA 给的上行赔付更大（涨破 1.5× 概率
  {n15:.0%} vs {i15:.0%}，95% 分位 {np95:+.0%} vs {ip95:+.0%}）。</p>
  <p><b>③ 业务确定性更高。</b>NVDA 护城河清晰；INTC 是困境反转，变量更集中、更脆弱。</p>
</div>

<h3>但这个倾向有明确前提</h3>
<p>NVDA 的波动与厚尾是<b>真实代价</b>——5% VaR 深达 {nvar:.0%}、跌破 0.8× 概率近 {ndn:.0%}，
且厚尾意味着极端单日暴跌比模型预期更频繁。<b>NVDA 只适合风险承受力较强、能控制仓位、扛得住中途深度回撤的投资者。</b>
若你高度厌恶波动、更看重过程平稳，INTC 较窄的分布反而更匹配——代价是押注一个尚未兑现的转型。</p>

<table class="kv">
  <tr><td>适合买 NVDA 的人</td><td>风险承受力强、看重上行空间与业务确定性、能扛波动与回撤、注重仓位管理</td></tr>
  <tr><td>适合买 INTC 的人</td><td>偏好过程平稳、能接受单点叙事的赌性、愿以较窄分布换较低上行，并认可代工转型逻辑</td></tr>
  <tr><td>两者都需牢记</td><td>均不便宜、均已计入大量乐观预期；GBM 不刻画跳跃与估值压缩，真实下行可能更深</td></tr>
</table>

<div class="disc"><b>⚠ 重要声明：</b>本对比完全基于两份 GBM 蒙特卡洛报告的模型输出与其中定性分析。
GBM 系统性低估跳跃事件、波动率聚集与估值压缩；蒙特卡洛输出的是概率分布，并非价格预测或保证。
本报告为统计建模与学习用途的横向对比，<b>不构成任何个性化投资建议</b>。任何投资决策都应结合最新基本面、
估值与个人风险承受能力，并咨询持牌专业人士。据此操作，风险自负。</div>
</div>""".format(
        n15=n["prob_15x"], i15=i["prob_15x"], np95=n["p95_ret"], ip95=i["p95_ret"],
        nvar=n["var5_ret"], ndn=n["prob_dn20"]))
    P.append("</body></html>")
    return P


def main() -> None:
    n = load("NVDA", NVDA_DATA)
    i = load("INTC", INTC_DATA)
    figs = {
        "hist": fig_return_hist(n, i),
        "fan": fig_fan(n, i),
        "rr": fig_risk_return(n, i),
        "bars": fig_prob_bars(n, i),
    }
    print("[1/3] 对比图表已生成：", ", ".join(p.name for p in figs.values()))

    P = build_html(n, i, figs)
    P = build_html_rest(P, n, i, figs)
    P = build_conclusion(P, n, i)
    html = "\n".join(P)
    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"[2/3] HTML 已写出：{HTML_PATH.name}  ({len(html):,} 字符)")

    if PDF_PATH.exists():
        PDF_PATH.unlink()
    cmd = [str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={PDF_PATH}", HTML_PATH.as_uri()]
    subprocess.run(cmd, check=True, timeout=120)
    size = PDF_PATH.stat().st_size if PDF_PATH.exists() else 0
    if not size:
        print("[3/3] PDF 生成失败", file=sys.stderr); sys.exit(1)
    print(f"[3/3] PDF 已生成：{PDF_PATH}  ({size/1024:.0f} KB)")


if __name__ == "__main__":
    main()



