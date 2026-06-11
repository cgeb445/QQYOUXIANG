"""全流程参数配置 —— 蒙特卡洛模拟 skill 通用版。

换标的只改本文件 PARAMS 即可，全部脚本与产物名都从这里取。
路径基于本文件位置推导，与运行时工作目录无关，任意目录调用都能稳定找到 config 与 artifacts。

artifacts 默认落在「skill 上一级」目录（即被调用的项目根）下的 artifacts/，
这样同一个 skill 可服务于不同项目，产物各自归位。可用环境变量 MC_ARTIFACTS_DIR 覆盖。
"""
import os
from pathlib import Path

# ===== 目录（基于本文件位置）=====
PIPELINE_DIR = Path(__file__).resolve().parents[1]      # skill/pipeline
SKILL_DIR = PIPELINE_DIR.parent                          # skill 根

# 产物目录：优先环境变量；否则放到当前工作目录下的 artifacts/（即调用项目根）
_env = os.environ.get('MC_ARTIFACTS_DIR')
ARTIFACTS_ROOT = Path(_env).resolve() if _env else (Path.cwd() / 'artifacts')
DATA_DIR = ARTIFACTS_ROOT / 'data'
FIG_DIR = ARTIFACTS_ROOT / 'figures'
REPORT_DIR = ARTIFACTS_ROOT / 'reports'

# ===== 可调参数（换标的/区间/规模只改这里）=====
PARAMS = {
    'ticker': 'INTC',          # 股票代码（换标的改这里）
    'company_cn': '英特尔',     # 公司中文名（用于报告标题）
    'period': '2y',            # 历史数据区间
    'seed': 42,                # 随机种子（保证可复现）
    'steps_per_year': 252,     # 年交易日数
    'horizon_days': 126,       # 预测步数（6 个月 ≈ 126 个交易日）
    'T': 0.5,                  # 预测期限（年）
    'n_sims': 10000,           # 蒙特卡洛模拟路径数
    'n_demo_paths': 5,         # GBM 演示路径数
    # yfinance 下载失败时的模拟回退数据参数
    'sim_n': 504,              # 模拟交易日数（约 2 年）
    'sim_start_price': 100.0,  # 模拟起始价
    'sim_mu': 0.0012,          # 模拟日漂移率
    'sim_sigma': 0.025,        # 模拟日波动率
}

# ===== 产物文件路径（通用名，换标的无需改名）=====
RAW_CSV = DATA_DIR / 'raw.csv'
CLEAN_CSV = DATA_DIR / 'clean.csv'
LOG_RETURNS_CSV = DATA_DIR / 'log_returns.csv'
RETURN_STATS_JSON = DATA_DIR / 'return_stats.json'
RETURN_SUMMARY_CSV = DATA_DIR / 'return_summary.csv'
GBM_PARAMS_JSON = DATA_DIR / 'gbm_params.json'
MC_RESULTS_NPZ = DATA_DIR / 'mc_results.npz'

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
