# NVDA 数据获取脚本：优先 Yahoo Finance 真实数据，失败则回退 GBM 模拟数据
import os
import numpy as np
import pandas as pd

# 确保输出目录存在
OUT_PATH = os.path.join("artifacts", "data", "raw_nvda.csv")
os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)


def fetch_real():
    """从 Yahoo Finance 下载 NVDA 近 2 年日频收盘价"""
    import yfinance as yf
    df = yf.download("NVDA", period="2y", interval="1d", auto_adjust=True, progress=False)
    if df is None or df.empty:
        raise ValueError("下载返回空数据")
    # 只取收盘价，整理为单列 DataFrame
    close = df["Close"]
    price = pd.DataFrame({"Price": close.values.ravel()}, index=df.index)
    price.index.name = "Date"
    return price


def fetch_simulated(n=504, start_price=100.0, seed=42):
    """回退方案：用几何布朗运动(GBM)生成英伟达风格的模拟股价"""
    rng = np.random.default_rng(seed)
    mu, sigma = 0.0012, 0.025          # 日漂移率与波动率（高成长高波动风格）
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
data.to_csv(OUT_PATH)
print(f"已保存至：{OUT_PATH}")
