"""全局图表样式配置（被 03/04/05/06/07 可视化 agent 共用）。

锁定区：rcParams / COLORS / seed 来自用户范例四，LangGPT 优化不得修改。
新增项：SimHei 中文字体，解决 Windows 中文乱码。
"""
import matplotlib.pyplot as plt
import numpy as np

# Leiden 配色板（来自用户范例四，锁定）
COLORS = {
    'primary': '#003D79',     # Leiden blue
    'accent':  '#DAA520',     # Gold
    'danger':  '#C83232',     # Red
    'success': '#28BC46',     # Green
    'light':   '#E8EDF2',     # Light gray-blue
}


def setup_style():
    """统一设置后面所有图表的默认样式 + 中文字体。"""
    plt.rcParams.update({
        'figure.figsize': (12, 6),
        'figure.dpi': 120,
        'font.size': 12,
        'font.family': 'sans-serif',
        # 新增：中文字体（Windows 优先 SimHei），防止中文标注乱码
        'font.sans-serif': ['SimHei', 'Microsoft YaHei', 'DejaVu Sans'],
        'axes.unicode_minus': False,   # 负号正常显示
        'axes.spines.top': False,
        'axes.spines.right': False,
        'axes.grid': True,
        'grid.alpha': 0.3,
    })
    np.random.seed(42)  # 保证蒙特卡洛可复现（锁定）


if __name__ == '__main__':
    setup_style()
    print('All packages loaded successfully!')
