"""一键运行整条蒙特卡洛预测流水线（01→07 + 09 报告）。

用法：
    python run_all.py            # 用 config/params.py 当前 ticker
产物落在「当前工作目录/artifacts」下（data / figures / reports）。
换标的：改 config/params.py 的 ticker/company_cn，并重写 profile.py 的定性字段，再跑本脚本。
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# 按依赖顺序执行
STEPS = [
    '01_data_fetch.py',
    '02_data_clean.py',
    '03_price_viz.py',
    '04_returns_analysis.py',
    '05_gbm_modeling.py',
    '06_monte_carlo.py',
    '06b_var_analysis.py',
    '06c_return_dist.py',
    '07_viz_summary.py',
    '09_report_writer.py',
]


def main():
    py = sys.executable
    for step in STEPS:
        script = HERE / step
        print(f'\n===== 运行 {step} =====')
        r = subprocess.run([py, str(script)], cwd=Path.cwd())
        if r.returncode != 0:
            print(f'[中断] {step} 失败（退出码 {r.returncode}）')
            sys.exit(r.returncode)
    print('\n===== 全流程完成 =====')
    print('产物目录：', Path.cwd() / 'artifacts')


if __name__ == '__main__':
    main()
