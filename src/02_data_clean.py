# -*- coding: utf-8 -*-
# 02 数据清洗：读入原始数据 -> 清洗 -> 保存为 clean.csv

import sys
from pathlib import Path

import pandas as pd

# 统一路径机制：基于本文件位置找到 config 目录并导入集中参数配置
sys.path.append(str(Path(__file__).resolve().parents[1] / 'config'))
import params as P  # noqa: E402

# 确保产物目录存在（使本脚本可独立运行）
P.ensure_dirs()

# 读入原始数据，把 Date 列解析为日期，并设为索引
df = pd.read_csv(
    P.RAW_CSV,
    parse_dates=["Date"],   # 把 Date 列解析成日期类型
    index_col="Date",       # 把 Date 列设为索引
)

# 记录清洗前的样本数量
n_before = len(df)

# 1. 确保索引是日期格式，并按日期升序排列
df.index = pd.to_datetime(df.index)  # 再次确认索引为日期格式
df = df.sort_index()                 # 按日期从早到晚排序

# 2. 只保留价格变量 Price
df = df[["Price"]]

# 3. 将 Price 转换为数值型（无法转换的会变成 NaN）
df["Price"] = pd.to_numeric(df["Price"], errors="coerce")

# 4. 删除 Price 缺失的观测值
df = df.dropna(subset=["Price"])

# 5. 删除 Price 小于等于 0 的异常观测值
df = df[df["Price"] > 0]

# 6. 如果日期存在重复，只保留最后一条记录
df = df[~df.index.duplicated(keep="last")]

# 7. 去掉日期索引中的时区信息，方便后续画图和计算
df.index = df.index.tz_localize(None)

# 记录清洗后的样本数量
n_after = len(df)

# 8. 打印清洗前后的样本数量，方便检查是否有数据被删除
print("清洗前样本数量：", n_before)
print("清洗后样本数量：", n_after)
print("被删除的样本数量：", n_before - n_after)

# 保存清洗后的数据（保留日期索引，仅 Price 列）
df.to_csv(P.CLEAN_CSV)

# 9. 使用 df.tail() 查看清洗后的最后几行数据
print("\n清洗后最后几行数据：")
print(df.tail())

# 额外打印日期范围，方便检查
print("\n日期范围：", df.index.min().date(), "到", df.index.max().date())
