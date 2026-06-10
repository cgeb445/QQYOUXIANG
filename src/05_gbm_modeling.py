"""05 GBM 建模 agent：估计几何布朗运动(GBM)参数并模拟 NVDA 未来 6 个月价格路径。

A. 从日对数收益率估计日/年化 μ、σ，保存 gbm_params.json。
B. 用 GBM 模拟 5 条未来路径并绘图，保存 03_gbm_paths.png。
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# 复用全局样式（含 SimHei 中文字体 + seed）
sys.path.append(str(Path(__file__).resolve().parents[1] / 'config'))
from style import setup_style, COLORS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'artifacts' / 'data'
FIG = ROOT / 'artifacts' / 'figures'
FIG.mkdir(parents=True, exist_ok=True)

setup_style()
np.random.seed(42)  # 显式再设一次，保证可复现

# ===== A. 估计 GBM 参数 =====
# 从日对数收益率重算日 μ、日 σ（与 return_stats.json 一致）
log_ret = pd.read_csv(DATA / 'log_returns.csv')['Log_Return'].dropna()
mu_daily = float(log_ret.mean())       # 日对数收益率均值
sigma_daily = float(log_ret.std())     # 日对数收益率标准差（样本std）

# 年化：252 个交易日
steps_per_year = 252
mu_annual = mu_daily * steps_per_year
sigma_annual = sigma_daily * np.sqrt(steps_per_year)

# 初始股价取最新收盘价
clean = pd.read_csv(DATA / 'clean_nvda.csv')
S0 = float(clean['Price'].iloc[-1])
last_date = pd.to_datetime(clean['Date'].iloc[-1])

T = 0.5              # 预测期限（年）
horizon_days = 126   # 6 个月交易日步数

params = {
    'S0': S0,
    'mu_daily': mu_daily,
    'sigma_daily': sigma_daily,
    'mu_annual': mu_annual,
    'sigma_annual': sigma_annual,
    'T': T,
    'steps_per_year': steps_per_year,
    'horizon_days': horizon_days,
}
with open(DATA / 'gbm_params.json', 'w', encoding='utf-8') as f:
    json.dump(params, f, ensure_ascii=False, indent=2)

# ===== B. 模拟 5 条未来路径 =====
# GBM 离散按日步进（dt=1天）：S(t+1)=S(t)*exp((mu_d-0.5*sigma_d^2)+sigma_d*Z)
# 随机因子 Z ~ N(0,1)：每天的标准正态随机数，代表市场的随机冲击/不确定性，
# 正是它让 5 条路径走出不同的未来，体现股价的随机性。
n_paths = 5
drift = mu_daily - 0.5 * sigma_daily ** 2
Z = np.random.standard_normal((horizon_days, n_paths))   # 每天每条路径的随机冲击
daily_factor = np.exp(drift + sigma_daily * Z)           # 每日价格乘子
paths = S0 * np.cumprod(daily_factor, axis=0)            # 累乘得到价格路径
paths = np.vstack([np.full(n_paths, S0), paths])         # 在最前面接上 S0

# 未来交易日横轴（工作日，从最后交易日次日起 126 个）
future_days = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=horizon_days)
x_axis = pd.DatetimeIndex([last_date]).append(future_days)  # 含起点 S0

# 绘图
fig, ax = plt.subplots()
palette = [COLORS['primary'], COLORS['accent'], COLORS['danger'],
           COLORS['success'], '#7B5EA7']
for i in range(n_paths):
    ax.plot(x_axis, paths[:, i], color=palette[i], lw=1.6, label=f'路径{i + 1}')
ax.axhline(S0, color='gray', ls='--', lw=1.2, label=f'初始价格 S0={S0:.2f}')
ax.set_title('NVDA 未来6个月 GBM 模拟价格路径（5条）')
ax.set_xlabel('未来交易日')
ax.set_ylabel('价格 (USD)')
ax.legend(loc='best')
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(FIG / '03_gbm_paths.png', dpi=120)
plt.close(fig)

# ===== 控制台报告 =====
finals = paths[-1, :]
print('=== GBM 参数 ===')
print(f'S0           = {S0:.4f}')
print(f'mu_daily     = {mu_daily:.6f}')
print(f'sigma_daily  = {sigma_daily:.6f}')
print(f'mu_annual    = {mu_annual:.6f}')
print(f'sigma_annual = {sigma_annual:.6f}')
print(f'T={T}  steps_per_year={steps_per_year}  horizon_days={horizon_days}')
print(f'最后交易日   = {last_date.date()}')
print('=== 5 条路径 6 个月后终值 ===')
print(', '.join(f'{v:.2f}' for v in finals))
print(f'终值范围: {finals.min():.2f} ~ {finals.max():.2f}')
print('随机因子 Z 作用：Z~N(0,1) 是每天的标准正态随机数，代表市场随机冲击/不确定性，'
      '让每条路径走出不同未来，体现股价随机性。')
print('已保存 gbm_params.json 与 03_gbm_paths.png')
