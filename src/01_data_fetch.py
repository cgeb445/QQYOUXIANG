# NVDA 数据获取脚本：优先 Yahoo Finance 真实数据，失败则回退 GBM 模拟数据
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# 统一路径机制：基于本文件位置找到 config 目录并导入集中参数配置
sys.path.append(str(Path(__file__).resolve().parents[1] / 'config'))
import params as P  # noqa: E402

# 确保产物目录存在
P.ensure_dirs()


def fetch_real():
    """从 Yahoo Finance 下载 NVDA 近 2 年日频收盘价"""
    import yfinance as yf
    df = yf.download(P.PARAMS['ticker'], period=P.PARAMS['period'],
                     interval="1d", auto_adjust=True, progress=False)
    if df is None or df.empty:
        raise ValueError("下载返回空数据")
    # 只取收盘价，整理为单列 DataFrame
    close = df["Close"]
    price = pd.DataFrame({"Price": close.values.ravel()}, index=df.index)
    price.index.name = "Date"
    return price


def fetch_simulated(n=P.PARAMS['sim_n'], start_price=P.PARAMS['sim_start_price'],
                    seed=P.PARAMS['seed']):
    """回退方案：用几何布朗运动(GBM)生成英伟达风格的模拟股价"""
    rng = np.random.default_rng(seed)
    mu, sigma = P.PARAMS['sim_mu'], P.PARAMS['sim_sigma']  # 日漂移率与波动率（高成长高波动风格）
    rets = rng.normal(mu, sigma, n)    # 每日对数收益
    prices = start_price * np.exp(np.cumsum(rets))  # 累积得到价格路径
    # 构造近 2 年的交易日索引（工作日）
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n)
    price = pd.DataFrame({"Price": prices}, index=dates)
    price.index.name = "Date"
    return price


# 优先尝试真实数据，异常时回退模拟数据
try:
    data = fetch_real()
    source = "真实数据（Yahoo Finance）"
except Exception as e:
    print(f"下载失败，原因：{e}")
    data = fetch_simulated()
    source = "模拟数据（下载失败回退）"

# 清理缺失值（如当日尚未收盘产生的 NaN）
data = data.dropna()

# 打印数据来源与末尾几行
print(f"数据来源：{source}")
print(f"数据行数：{len(data)}")
print(f"日期范围：{data.index.min().date()} ~ {data.index.max().date()}")
print("df.tail():")
print(data.tail())

# 保存为 CSV（保留日期索引）
data.to_csv(P.RAW_CSV)
print(f"已保存至：{P.RAW_CSV}")
