"""07 可视化汇总：把流水线已产出的 6 张 PNG 拼成一张总览仪表盘。

实现方式（关键）：
    这些图已经是渲染好的 PNG，最稳妥的做法是用 plt.imread 读入每张图，
    放进 3 行 2 列的 subplot 网格里（ax.imshow + ax.axis('off')），而不是重画。
    这样既保证清晰，又不会因重绘引入差异。
"""
# 让脚本能找到项目根目录下的 config 模块
import sys
sys.path.insert(0, '.')

import os
import matplotlib.pyplot as plt                 # 画图 + 读图（plt.imread）

from config.style import setup_style            # 全局样式（含 SimHei 中文字体）

# 第 0 步：应用全局样式，保证子图标题中文不乱码
setup_style()

# 第 1 步：定义 6 张子图的（文件名, 中文小标题），顺序即 3x2 网格的填充顺序
FIG_DIR = 'artifacts/figures'
PANELS = [
    ('01_price_trend.png', '历史收盘价走势'),
    ('02_returns.png',     '每日对数收益率分析'),
    ('03_gbm_paths.png',   'GBM 未来价格路径（5条）'),
    ('04_mc_dist.png',     '蒙特卡洛模拟：10000种未来走势'),
    ('05_var.png',         '5% VaR 下行风险'),
    ('06_return_dist.png', '未来6个月收益率分布'),
]

# 第 2 步：创建 3 行 2 列的画布。figsize 大一些保证清晰
fig, axes = plt.subplots(3, 2, figsize=(20, 24))
axes = axes.ravel()   # 把 3x2 的二维数组拉平成一维，方便按顺序遍历

# 第 3 步：逐个格子贴图
embedded = 0
for ax, (fname, title) in zip(axes, PANELS):
    path = os.path.join(FIG_DIR, fname)
    img = plt.imread(path)              # 读入 PNG 为像素数组
    ax.imshow(img)                      # 把图片贴到子图上
    ax.set_title(title, fontsize=18, fontweight='bold', pad=12)
    ax.axis('off')                      # 贴图模式：关掉坐标轴
    embedded += 1
    print(f'  已嵌入 [{embedded}/6] {fname}  ({img.shape[1]}x{img.shape[0]} px)')

# 第 4 步：加总标题，字号大、加粗
fig.suptitle('NVDA 蒙特卡洛-GBM 预测总览',
             fontsize=34, fontweight='bold', y=0.995)

# 第 5 步：紧凑布局，并下压顶部留出 suptitle 空间，避免与子图重叠
fig.tight_layout()
fig.subplots_adjust(top=0.955, hspace=0.12, wspace=0.05)

# 第 6 步：保存。dpi 适中（120），避免整图过大
out_path = os.path.join(FIG_DIR, 'summary_dashboard.png')
fig.savefig(out_path, dpi=120, bbox_inches='tight')
plt.close(fig)

size_kb = os.path.getsize(out_path) / 1024
print(f'\n总览仪表盘已保存：{out_path}')
print(f'共嵌入 {embedded} 张子图，文件大小 {size_kb:.0f} KB')
