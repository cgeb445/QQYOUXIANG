"""06 蒙特卡洛风险分析 agent（第三部分）：未来6个月收益率分布图。

直接读取第一部分已生成的 mc_results.npz（10000 条路径终值），不重跑模拟。
把终值换算成 6 个月简单收益率（百分比），画分布直方图，
用红色突出亏损区域（收益率 < 0），并标注盈亏平衡线 / 平均收益率，
以及盈利概率、亏损概率文本框。
保存到 artifacts/figures/06_return_dist.png。
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch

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
S0 = float(d['S0'])                        # 当前价 ≈ 208.64

# 6 个月简单收益率，换算成百分比更直观
returns = (final_prices / S0 - 1) * 100    # 单位：%

# ===== 2. 统计指标 =====
mean_ret = float(returns.mean())
median_ret = float(np.median(returns))
std_ret = float(returns.std())
p5_ret = float(np.percentile(returns, 5))
p95_ret = float(np.percentile(returns, 95))

# 盈利 / 亏损概率（转百分比）
prob_loss = float((returns < 0).mean()) * 100      # 亏损概率
prob_gain = float((returns > 0).mean()) * 100      # 盈利概率

# ===== 3. 画直方图：主体中性色，亏损区（<0）红色突出 =====
fig, ax = plt.subplots()
bins = 80
counts, edges, patches = ax.hist(
    returns, bins=bins,
    color=COLORS['light'], edgecolor=COLORS['primary'], linewidth=0.6,
)
# 把收益率 < 0 的柱子（亏损区）染成红色
for left_edge, patch in zip(edges[:-1], patches):
    if left_edge < 0:
        patch.set_facecolor(COLORS['danger'])
        patch.set_edgecolor(COLORS['danger'])
        patch.set_alpha(0.85)

ymax = counts.max()

# ===== 4. 竖线 + 文字标注 =====
# 0% 盈亏平衡线（深色虚线）
ax.axvline(0, color=COLORS['primary'], lw=2.0, ls='--', zorder=5)
ax.annotate(
    '盈亏平衡线 0%',
    xy=(0, ymax * 0.98), xytext=(-10, 0), textcoords='offset points',
    ha='right', va='top', fontsize=11, color=COLORS['primary'],
    fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.3', fc='white',
              ec=COLORS['primary'], alpha=0.9),
)
# 平均收益率（金色竖线）
ax.axvline(mean_ret, color=COLORS['accent'], lw=2.2, ls='-', zorder=5)
ax.annotate(
    f'平均收益率 = {mean_ret:+.1f}%',
    xy=(mean_ret, ymax * 0.82), xytext=(12, 0), textcoords='offset points',
    ha='left', va='center', fontsize=11, color=COLORS['accent'],
    fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.3', fc='white',
              ec=COLORS['accent'], alpha=0.9),
)

# ===== 5. 盈利 / 亏损概率文本框 =====
# 亏损概率（放左上，红色区上方）
ax.text(
    0.02, 0.70, f'亏损概率\n= {prob_loss:.1f}%',
    transform=ax.transAxes, ha='left', va='top', fontsize=12,
    color=COLORS['danger'], fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.4', fc='white',
              ec=COLORS['danger'], alpha=0.9),
)
# 盈利概率（放右上，盈利区上方）
ax.text(
    0.98, 0.70, f'盈利概率\n= {prob_gain:.1f}%',
    transform=ax.transAxes, ha='right', va='top', fontsize=12,
    color=COLORS['success'], fontweight='bold',
    bbox=dict(boxstyle='round,pad=0.4', fc='white',
              ec=COLORS['success'], alpha=0.9),
)

# ===== 6. 坐标轴 / 标题 / 图例 =====
# 横轴用百分比格式（加 % 号）
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f'{v:.0f}%'))
ax.set_title('NVDA 未来6个月收益率分布（10,000条模拟）',
             fontsize=15, fontweight='bold', pad=12)
ax.set_xlabel('6个月收益率')
ax.set_ylabel('频数')

# 图例（代理图块说明红色亏损区域）
legend_handles = [
    Patch(facecolor=COLORS['light'], edgecolor=COLORS['primary'],
          label='收益率分布（10,000 条路径）'),
    Patch(facecolor=COLORS['danger'], alpha=0.85,
          label='亏损区域（收益率 < 0）'),
    plt.Line2D([0], [0], color=COLORS['primary'], lw=2.0, ls='--',
               label='盈亏平衡线 0%'),
    plt.Line2D([0], [0], color=COLORS['accent'], lw=2.2, label='平均收益率'),
]
ax.legend(handles=legend_handles, loc='upper center', framealpha=0.85,
          edgecolor=COLORS['light'], facecolor='white')

fig.tight_layout()
fig.savefig(FIG / '06_return_dist.png', dpi=120)
plt.close(fig)

# ===== 7. 控制台报告 =====
print('=== NVDA 未来6个月收益率分布分析 ===')
print(f'当前价格 S0    = ${S0:,.2f}')
print(f'平均收益率      = {mean_ret:+.1f}%')
print(f'中位数收益率    = {median_ret:+.1f}%')
print(f'标准差          = {std_ret:.1f}%')
print(f'5% 分位收益率   = {p5_ret:+.1f}%')
print(f'95% 分位收益率  = {p95_ret:+.1f}%')
print(f'盈利概率        = {prob_gain:.1f}%')
print(f'亏损概率        = {prob_loss:.1f}%')
print(f'红色亏损区柱数  = {sum(1 for e in edges[:-1] if e < 0)} / {bins}')
print('已保存 artifacts/figures/06_return_dist.png')
