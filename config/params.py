"""全流程参数配置（封装为 skill 时，换标的/区间/规模只改这里即可）。

所有路径基于本文件位置推导，与运行时工作目录无关，
因此任意脚本从任何目录调用都能稳定找到 config 与 artifacts。
"""
from pathlib import Path

# ===== 目录（基于本文件位置，与工作目录无关）=====
ROOT = Path(__file__).resolve().parents[1]      # 项目根
DATA_DIR = ROOT / 'artifacts' / 'data'
FIG_DIR = ROOT / 'artifacts' / 'figures'
REPORT_DIR = ROOT / 'artifacts' / 'reports'

# ===== 可调参数（封装后换标的/区间/规模只改这里）=====
PARAMS = {
    'ticker': 'NVDA',          # 股票代码
    'period': '2y',            # 历史数据区间（近 2 年）
    'seed': 42,                # 随机种子（保证可复现）
    'steps_per_year': 252,     # 年交易日数
    'horizon_days': 126,       # 预测步数（6 个月 ≈ 126 个交易日）
    'T': 0.5,                  # 预测期限（年）
    'n_sims': 10000,           # 蒙特卡洛模拟路径数
    'n_demo_paths': 5,         # GBM 演示路径数（5 条示例路径）
    # yfinance 下载失败时的模拟回退数据参数
    'sim_n': 504,              # 模拟交易日数（约 2 年）
    'sim_start_price': 100.0,  # 模拟起始价
    'sim_mu': 0.0012,          # 模拟日漂移率
    'sim_sigma': 0.025,        # 模拟日波动率
}

# ===== 产物文件路径（通用名，换标的无需改名）=====
RAW_CSV = DATA_DIR / 'raw.csv'                       # 01 原始收盘价
CLEAN_CSV = DATA_DIR / 'clean.csv'                   # 02 清洗后
LOG_RETURNS_CSV = DATA_DIR / 'log_returns.csv'       # 04 对数收益率
RETURN_STATS_JSON = DATA_DIR / 'return_stats.json'   # 04 核心统计量（供 GBM 读）
RETURN_SUMMARY_CSV = DATA_DIR / 'return_summary.csv' # 04 完整统计摘要
GBM_PARAMS_JSON = DATA_DIR / 'gbm_params.json'       # 05 GBM 参数
MC_RESULTS_NPZ = DATA_DIR / 'mc_results.npz'         # 06 蒙特卡洛结果

# 图表产物
FIG_PRICE = FIG_DIR / '01_price_trend.png'
FIG_RETURNS = FIG_DIR / '02_returns.png'
FIG_GBM_PATHS = FIG_DIR / '03_gbm_paths.png'
FIG_MC_DIST = FIG_DIR / '04_mc_dist.png'
FIG_VAR = FIG_DIR / '05_var.png'
FIG_RETURN_DIST = FIG_DIR / '06_return_dist.png'
FIG_DASHBOARD = FIG_DIR / 'summary_dashboard.png'


def ensure_dirs():
    """确保产物目录存在（脚本可独立运行，不依赖上游先建目录）。"""
    for d in (DATA_DIR, FIG_DIR, REPORT_DIR):
        d.mkdir(parents=True, exist_ok=True)
