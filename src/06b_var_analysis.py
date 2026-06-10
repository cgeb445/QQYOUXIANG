"""06 蒙特卡洛风险分析 agent（第二部分）：5% VaR 左尾风险图。

直接读取第一部分已生成的 mc_results.npz（10000 条路径终值），不重跑模拟。
画 6 个月后价格分布直方图，红色突出最差 5% 的下行风险区（VaR 左尾），
并标注 5% VaR / 平均预测价 / 当前价 三条竖线。
保存到 artifacts/figures/05_var.png。
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# 复用全局样式（含 SimHei 中文字体，防中文乱码）
sys.path.append(str(Path(__file__).resolve().parents[1] / 'config'))
from style import setup_style, COLORS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'artifacts' / 'data'
FIG = ROOT / 'artifacts' / 'figures'
FIG.mkdir(parents=True, exist_ok=True)

setup_style()

# ===== 1. 读取第一部分保存的模拟结果（不重跑） =====
d = np.load(DATA / 'mc_results.npz')
final_prices = d['final_prices']          # 10000 个 6 个月后终值
S0 = float(d['S0'])                        # 当前价 208.64
mean_price = float(d['mean'])              # 平均预测价 ≈ 237.64
p5 = float(d['p5'])                        # 5% 分位数 ≈ 127.55（即 5% VaR 价位）

# 相对当前价的潜在跌幅（最差 5% 情形）
var_drop_pct = (p5 / S0 - 1) * 100         # ≈ -38.9%

# ===== 2. 画直方图：主体中性色，左尾 5% 红色突出 =====
fig, ax = plt.subplots()
bins = 80
counts, edges, patches = ax.hist(
    final_prices, bins=bins,
    color=COLORS['light'], edgecolor=COLORS['primary'], linewidth=0.6,
)
# 把低于 5% 分位数的柱子（最差 5% 下行风险区）染成红色
for cnt_left, patch in zip(edges[:-1], patches):
    if cnt_left < p5:
        patch.set_facecolor(COLORS['danger'])
        patch.set_edgecolor(COLORS['danger'])
        patch.set_alpha(0.85)

ymax = counts.max()

# ===== 3. 三条竖线 + 文字标注（错开 y 高度，避免重叠） =====
# 5% VaR（红色竖线）
ax.axvline(p5, color=COLORS['danger'], lw=2.2, ls='--', zorder=5)
ax.annotate(
    f'5% VaR = ${p5:,.2f}\n(较当前价 {var_drop_pct:.1f}%)',
    xy=(p5, ymax * 0.90), xytext=(-12, 0), textcoords='offset points',
    ha='right', va='center', fontsize=11, color=COLORS['danger'],
    fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.3', fc='white',
              ec=COLORS['danger'], alpha=0.9),
)
# 平均预测价格（金色竖线）
ax.axvline(mean_price, color=COLORS['accent'], lw=2.2, ls='-', zorder=5)
ax.annotate(
    f'平均预测价格 = ${mean_price:,.2f}',
    xy=(mean_price, ymax * 0.72), xytext=(12, 0), textcoords='offset points',
    ha='left', va='center', fontsize=11, color=COLORS['accent'],
    fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.3', fc='white',
              ec=COLORS['accent'], alpha=0.9),
)
# 当前价格 S0（绿色竖线）
ax.axvline(S0, color=COLORS['success'], lw=2.2, ls='-', zorder=5)
ax.annotate(
    f'当前价格 = ${S0:,.2f}',
    xy=(S0, ymax * 0.55), xytext=(12, 0), textcoords='offset points',
    ha='left', va='center', fontsize=11, color=COLORS['success'],
    fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.3', fc='white',
              ec=COLORS['success'], alpha=0.9),
)

# ===== 4. 坐标轴 / 标题 / 图例 =====
# 横轴价格用美元格式
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f'${v:,.0f}'))
ax.set_title('NVDA 6个月后价格分布与 5% VaR 风险',
             fontsize=15, fontweight='bold', pad=12)
ax.set_xlabel('6个月后模拟价格（美元）')
ax.set_ylabel('频数')

# 图例（用代理图块说明红色左尾区域）
from matplotlib.patches import Patch  # noqa: E402
legend_handles = [
    Patch(facecolor=COLORS['light'], edgecolor=COLORS['primary'],
          label='模拟价格分布（10,000 条路径）'),
    Patch(facecolor=COLORS['danger'], alpha=0.85,
          label='最差 5% 下行风险区（VaR 左尾）'),
    plt.Line2D([0], [0], color=COLORS['danger'], lw=2.2, ls='--',
               label='5% VaR'),
    plt.Line2D([0], [0], color=COLORS['accent'], lw=2.2, label='平均预测价格'),
    plt.Line2D([0], [0], color=COLORS['success'], lw=2.2, label='当前价格'),
]
ax.legend(handles=legend_handles, loc='upper right', framealpha=0.85,
          edgecolor=COLORS['light'], facecolor='white')

fig.tight_layout()
fig.savefig(FIG / '05_var.png', dpi=120)
plt.close(fig)

# ===== 5. 控制台报告 =====
print('=== NVDA 5% VaR 左尾风险分析 ===')
print(f'当前价格 S0      = ${S0:,.2f}')
print(f'平均预测价格 mean = ${mean_price:,.2f}')
print(f'5% VaR (p5)      = ${p5:,.2f}')
print(f'相对当前价跌幅    = {var_drop_pct:.1f}%')
print(f'左尾红色区柱数    = {sum(1 for e in edges[:-1] if e < p5)} / {bins}')
print('已保存 artifacts/figures/05_var.png')
