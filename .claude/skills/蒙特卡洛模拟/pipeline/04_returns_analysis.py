# -*- coding: utf-8 -*-
"""NVDA 每日对数收益率分析（04 收益率分析 agent）。

输入：artifacts/data/clean.csv（Date 索引 + Price 列）
输出：
  - artifacts/figures/02_returns.png（1x2 子图：左时序，右分布+正态拟合）
  - artifacts/data/log_returns.csv（Date + Price + Log_Return）
  - artifacts/data/return_stats.json（mean/std/skew/kurtosis/count）
"""
import sys
import json
from pathlib import Path

# 统一路径机制：基于本文件位置找到 config 目录并导入
sys.path.append(str(Path(__file__).resolve().parents[0] / 'config'))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

# 复用全局样式（含 SimHei 中文字体，防乱码）
from style import setup_style, COLORS
import params as P
setup_style()
P.ensure_dirs()

# 1. 读取已清洗的收盘价数据，把 Date 解析为日期索引
df = pd.read_csv(P.CLEAN_CSV, parse_dates=['Date'], index_col='Date')

# 2. 计算每日对数收益率：Log_Return = ln(今日价格 / 前一日价格)
df['Log_Return'] = np.log(df['Price'] / df['Price'].shift(1))

# 3. 删除计算收益率产生的缺失值（第一行没有前一日价格，结果为 NaN）
df = df.dropna()

# 4. 描述性统计（供下游 GBM 使用）
mean = df['Log_Return'].mean()      # 均值
std = df['Log_Return'].std()        # 标准差
skew = stats.skew(df['Log_Return']) # 偏度
kurt = stats.kurtosis(df['Log_Return'])  # 峰度（超额峰度，正态=0）
count = int(df['Log_Return'].count())    # 样本数

# 5. 画图：1 行 2 列的两个子图
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

# 左图：收益率随时间变化（时序波动）
ax1.plot(df.index, df['Log_Return'], color=COLORS['primary'], linewidth=0.9)
ax1.axhline(0, color=COLORS['danger'], linestyle='--', linewidth=1)  # y=0 参考线
ax1.set_title('每日对数收益率变化')
ax1.set_xlabel('日期')
ax1.set_ylabel('Log_Return')

# 右图：收益率分布直方图 + 正态分布拟合曲线
# density=True 让直方图归一化，方便与正态 pdf 同尺度叠加
ax2.hist(df['Log_Return'], bins=40, density=True,
         color=COLORS['primary'], alpha=0.6, edgecolor='white')
# 基于均值和标准差生成正态分布拟合曲线
x = np.linspace(df['Log_Return'].min(), df['Log_Return'].max(), 200)
ax2.plot(x, stats.norm.pdf(x, mean, std), color=COLORS['accent'],
         linewidth=2, label='正态拟合')
ax2.set_title('对数收益率分布')
ax2.set_xlabel('Log_Return')
ax2.set_ylabel('密度')
ax2.legend()

fig.tight_layout()
fig.savefig(P.FIG_RETURNS, dpi=120, bbox_inches='tight')
plt.close(fig)

# 6. 保存对数收益率数据（含 Price + Log_Return）
df.to_csv(P.LOG_RETURNS_CSV)

# 7. 保存描述性统计为 JSON（均为浮点数）
stats_dict = {
    'mean': float(mean),
    'std': float(std),
    'skew': float(skew),
    'kurtosis': float(kurt),
    'count': count,
}
with open(P.RETURN_STATS_JSON, 'w', encoding='utf-8') as f:
    json.dump(stats_dict, f, ensure_ascii=False, indent=2)

# 7b. 生成完整描述性统计摘要（供展示与报告使用）
#     在 describe() 基础上补充偏度、峰度，以及年化收益/年化波动（×252、×√252）
r = df['Log_Return']
summary = r.describe()  # count/mean/std/min/25%/50%/75%/max
summary_dict = {
    '样本数': int(summary['count']),
    '均值': float(summary['mean']),
    '标准差': float(summary['std']),
    '最小值': float(summary['min']),
    '25%分位': float(summary['25%']),
    '中位数': float(summary['50%']),
    '75%分位': float(summary['75%']),
    '最大值': float(summary['max']),
    '偏度': float(skew),
    '峰度': float(kurt),
    '年化收益率': float(mean * P.PARAMS['steps_per_year']),       # 日均收益年化
    '年化波动率': float(std * np.sqrt(P.PARAMS['steps_per_year'])),  # 日波动年化
}
# 存为摘要 CSV（两列：指标 / 数值），方便报告引用
pd.Series(summary_dict, name='对数收益率').to_csv(
    P.RETURN_SUMMARY_CSV, encoding='utf-8-sig')

# 8. 控制台简单报告
print('样本数 count :', count)
print('均值  mean   :', round(mean, 6))
print('标准差 std   :', round(std, 6))
print('偏度  skew   :', round(skew, 6))
print('峰度  kurt   :', round(kurt, 6))

# 8b. 展示完整描述性统计摘要
print('\n===== NVDA 对数收益率 · 描述性统计摘要 =====')
for k, v in summary_dict.items():
    print(f'{k:　<8}: {v:.6f}' if isinstance(v, float) else f'{k:　<8}: {v}')

print('\n已保存：02_returns.png, log_returns.csv, return_stats.json, return_summary.csv')
