"""06 蒙特卡洛风险分析 agent（第一部分）：模拟 NVDA 未来 6 个月价格分布。

1. 读 gbm_params.json 拿 GBM 参数。
2. 一次性向量化模拟 10000 条日步进路径（126 天）。
3. 保留完整逐日价格矩阵 price_paths (127,10000)，提取终值并统计分布。
4. 画扇形图（fan chart）：90%/50% 置信带 + 中位数路径，保存 04_mc_dist.png。
5. 保存 mc_results.npz（终值数组 + 全价格矩阵 + 日期轴 + 统计量）供后续复用。
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from scipy import stats

# 复用全局样式（含 SimHei 中文字体 + seed）
sys.path.append(str(Path(__file__).resolve().parents[1] / 'config'))
from style import setup_style, COLORS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'artifacts' / 'data'
FIG = ROOT / 'artifacts' / 'figures'
FIG.mkdir(parents=True, exist_ok=True)

setup_style()
np.random.seed(42)  # 显式再设一次，保证蒙特卡洛可复现

# ===== 1. 读取 GBM 参数 =====
with open(DATA / 'gbm_params.json', encoding='utf-8') as f:
    p = json.load(f)
S0 = p['S0']
mu_daily = p['mu_daily']
sigma_daily = p['sigma_daily']
horizon_days = p['horizon_days']   # 126 个交易日（6 个月）

# ===== 2. 蒙特卡洛：一次性向量化模拟 10000 条路径 =====
# GBM 离散按日步进：S(t+1)=S(t)*exp((mu_d-0.5*sigma_d^2)+sigma_d*Z)，Z~N(0,1)
n_sims = 10000
drift = mu_daily - 0.5 * sigma_daily ** 2
Z = np.random.standard_normal((horizon_days, n_sims))   # (126,10000) 每日每路径随机冲击
daily_factor = np.exp(drift + sigma_daily * Z)          # 每日价格乘子
price_paths = S0 * np.cumprod(daily_factor, axis=0)     # (126,10000) 累乘得价格矩阵
price_paths = np.vstack([np.full(n_sims, S0), price_paths])  # 接上起点 S0 → (127,10000)

# ===== 3. 提取每条路径终值（10000 个）=====
final_prices = price_paths[-1, :]

# ===== 3b. 构造未来交易日轴（含起点共 127 个时间点）=====
# clean_nvda.csv 最后交易日 2026-06-08，从次日起取 126 个工作日
last_date = pd.read_csv(DATA / 'clean_nvda.csv').iloc[-1, 0]
future_dates = pd.bdate_range(
    start=pd.Timestamp(last_date) + pd.Timedelta(days=1),
    periods=horizon_days,
)
# 起点（最后交易日）+ 126 个未来工作日 → 127 个时间点，与 price_paths 行数对齐
date_axis = np.concatenate([[pd.Timestamp(last_date)], future_dates.values])

# ===== 4. 统计 6 个月后价格分布 =====
stats_dict = {
    'mean':   float(np.mean(final_prices)),
    'median': float(np.median(final_prices)),
    'std':    float(np.std(final_prices)),
    'min':    float(np.min(final_prices)),
    'max':    float(np.max(final_prices)),
    'p5':     float(np.percentile(final_prices, 5)),
    'p25':    float(np.percentile(final_prices, 25)),
    'p75':    float(np.percentile(final_prices, 75)),
    'p95':    float(np.percentile(final_prices, 95)),
}
skewness = float(stats.skew(final_prices))  # 偏度，判断右偏

print('=== NVDA 6个月后模拟价格分布（10000条路径）===')
print(f'当前价 S0   = {S0:.2f}')
print(f'均值 mean    = {stats_dict["mean"]:.2f}')
print(f'中位数 median= {stats_dict["median"]:.2f}')
print(f'标准差 std   = {stats_dict["std"]:.2f}')
print(f'最小值 min   = {stats_dict["min"]:.2f}')
print(f'最大值 max   = {stats_dict["max"]:.2f}')
print(f'5%分位  p5   = {stats_dict["p5"]:.2f}')
print(f'25%分位 p25  = {stats_dict["p25"]:.2f}')
print(f'75%分位 p75  = {stats_dict["p75"]:.2f}')
print(f'95%分位 p95  = {stats_dict["p95"]:.2f}')
print(f'偏度 skew    = {skewness:.4f}  ({"右偏" if skewness > 0 else "左偏"})')

# ===== 5. 画扇形图（fan chart）：不确定性带随时间演化 =====
# 对每个时间点在 10000 条路径上求分位数 → (127,) 各分位曲线
q05 = np.percentile(price_paths, 5,  axis=1)
q25 = np.percentile(price_paths, 25, axis=1)
q50 = np.percentile(price_paths, 50, axis=1)   # 中位数路径
q75 = np.percentile(price_paths, 75, axis=1)
q95 = np.percentile(price_paths, 95, axis=1)

fig, ax = plt.subplots()
x = date_axis
# 外层 90% 置信带（浅蓝，低 alpha）—— primary 淡填充
ax.fill_between(x, q05, q95, color=COLORS['primary'], alpha=0.18,
                linewidth=0, label='90% 置信区间')
# 内层 50% 置信带（深，较高 alpha）—— primary 深填充
ax.fill_between(x, q25, q75, color=COLORS['primary'], alpha=0.38,
                linewidth=0, label='50% 置信区间')
# 中位数路径（醒目红色实线）
ax.plot(x, q50, color=COLORS['danger'], lw=2.4, label='中位数路径', zorder=5)

# 起点标注：当前价 S0，用小圆点 + 文字注明
ax.scatter([x[0]], [S0], s=42, color=COLORS['danger'], zorder=6,
           edgecolor='white', linewidth=1.0)
ax.annotate(f'当前价 ${S0:,.2f}',
            xy=(x[0], S0), xytext=(14, 18), textcoords='offset points',
            fontsize=11, color=COLORS['primary'], fontweight='bold',
            arrowprops=dict(arrowstyle='->', color=COLORS['primary'], lw=1.0))

# 纵轴价格用美元格式
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f'${v:,.0f}'))

ax.set_title('NVDA 蒙特卡洛模拟：10,000 种可能的未来走势（未来6个月）',
             fontsize=15, fontweight='bold', pad=12)
ax.set_xlabel('交易日期')
ax.set_ylabel('价格（美元）')
ax.legend(loc='upper left', framealpha=0.85, edgecolor=COLORS['light'],
          facecolor='white')
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(FIG / '04_mc_dist.png', dpi=120)
plt.close(fig)

# ===== 6. 保存结果供后续复用 =====
np.savez(
    DATA / 'mc_results.npz',
    final_prices=final_prices,
    price_paths=price_paths,                       # 全价格矩阵 (127,10000)
    dates=date_axis.astype('datetime64[D]'),       # 未来日期轴 (127,)
    S0=S0,
    horizon_days=horizon_days,
    n_sims=n_sims,
    skewness=skewness,
    **stats_dict,
)

print(f'扇形图末端(第126天) 90%带: [{q05[-1]:.2f}, {q95[-1]:.2f}]  '
      f'50%带: [{q25[-1]:.2f}, {q75[-1]:.2f}]  中位数: {q50[-1]:.2f}')
print('已保存 artifacts/data/mc_results.npz 与 artifacts/figures/04_mc_dist.png')
