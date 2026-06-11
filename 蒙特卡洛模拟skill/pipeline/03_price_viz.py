"""03 基础股价可视化：绘制 NVIDIA（NVDA）历史收盘价走势折线图。

适合初学者阅读：每一步都有中文注释，重点是清楚、规范、容易解释。
"""
# 统一路径机制：基于本文件位置找到 config 目录并导入
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[0] / 'config'))

import pandas as pd                                   # 读取数据
import matplotlib.pyplot as plt                       # 画图
from matplotlib.ticker import FuncFormatter           # 自定义纵轴格式（美元）

from style import setup_style, COLORS                 # 全局样式 + 配色
import params as P                                    # 集中参数配置

# 第 0 步：应用全局样式（统一字体、尺寸、中文字体防乱码）
setup_style()
P.ensure_dirs()

# 第 1 步：读取已清洗好的数据，把 Date 列解析为日期并设为索引
df = pd.read_csv(P.CLEAN_CSV, parse_dates=['Date'], index_col='Date')

# 第 2 步：创建一张折线图（一个画布 fig 和一个坐标系 ax）
fig, ax = plt.subplots()

# 第 3 步：画折线——横轴是日期(df.index)，纵轴是收盘价(df['Price'])
#          颜色用深蓝色，linewidth 把线条稍微加粗
ax.plot(df.index, df['Price'], color=COLORS['primary'], linewidth=2)

# 第 4 步：添加标题和横纵轴名称
ax.set_title(f"{P.PARAMS['company_cn']}（{P.PARAMS['ticker']}）历史收盘价走势", fontsize=15, fontweight='bold')
ax.set_xlabel('日期')
ax.set_ylabel('股票价格')

# 第 5 步：把纵轴价格显示成美元格式，例如 $200
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f'${x:.0f}'))

# 第 6 步：标注最后一个交易日的最新价格
last_date = df.index[-1]          # 最后一个交易日的日期
last_price = df['Price'].iloc[-1]  # 对应的收盘价
# 先在最新点上画一个圆点，方便定位
ax.scatter(last_date, last_price, color=COLORS['danger'], zorder=5)
# 再用 annotate 在点的旁边写出价格文字
ax.annotate(f'最新价 ${last_price:.2f}',
            xy=(last_date, last_price),                 # 箭头指向的点
            xytext=(-110, 10), textcoords='offset points',  # 文字相对偏移
            color=COLORS['danger'], fontweight='bold',
            arrowprops=dict(arrowstyle='->', color=COLORS['danger']))

# 第 7 步：整体保持简洁——自动收紧布局
fig.tight_layout()

# 第 8 步：保存图片（dpi 用样式默认 120，bbox_inches 去掉多余白边）
fig.savefig(P.FIG_PRICE, bbox_inches='tight')

# 在终端打印结果，方便确认
print(f'图表已生成：{P.FIG_PRICE}')
print(f'最新交易日 {last_date.date()} 的收盘价为 ${last_price:.2f}')
