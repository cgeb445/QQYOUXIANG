"""09 报告写作 — 出版级排版（遵循 nvda-report-typeset skill）。

管线：
  1) 用 matplotlib mathtext 把数学公式渲染成高清透明 PNG（md/docx/pdf 共用，保证工整一致）。
  2) 由结构化报告内容生成出版级 HTML（内联 CSS 模板）→ 用 Edge headless 打印成矢量 PDF。
  3) 用 python-docx 生成同内容 docx（公式用同一批 PNG，统一表格样式）。
  4) 同步写出 Markdown 版。
全程离线、可复现。Edge 渲染引擎为 Chromium，提供出版级布局与正确的中文/公式呈现。
"""
import html as _html
import os
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / 'artifacts' / 'data'
FIG_DIR = ROOT / 'artifacts' / 'figures'
EQ_DIR = FIG_DIR / 'eq'                      # 公式 PNG 专用目录
REPORT_DIR = ROOT / 'artifacts' / 'reports'
MD_PATH = REPORT_DIR / 'NVDA_report.md'
HTML_PATH = REPORT_DIR / 'NVDA_report.html'
DOCX_PATH = REPORT_DIR / 'NVDA_report.docx'
PDF_PATH = REPORT_DIR / 'NVDA_report.pdf'

EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

# matplotlib 公式字体（mathtext 用 stix，希腊字母/上下标清晰）
plt.rcParams['mathtext.fontset'] = 'cm'


# ============ 公式渲染 ============
EQUATIONS = {
    'gbm':   r'dS = \mu S\,dt + \sigma S\,dW',
    'step':  r'S_{t+1} = S_t\,\exp\left[\left(\mu_d - \frac{1}{2}\sigma_d^{2}\right) + \sigma_d Z\right],\ \ Z\sim N(0,1)',
    'annual': r'\mu_{ann} = \mu_d \times 252,\ \ \ \sigma_{ann} = \sigma_d \sqrt{252}',
    'logret': r'r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)',
    'var':   r'\mathrm{VaR}_{5\%} = P_{5} - S_0',
}


def render_equations():
    """把每个公式渲染成透明高清 PNG，返回 {key: Path}。"""
    EQ_DIR.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key, latex in EQUATIONS.items():
        out = EQ_DIR / f'eq_{key}.png'
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f'${latex}$', fontsize=22, color='#1d1d1f')
        fig.savefig(str(out), dpi=220, transparent=True,
                    bbox_inches='tight', pad_inches=0.08)
        plt.close(fig)
        paths[key] = out
    print(f'[eq] 渲染 {len(paths)} 个公式 PNG -> {EQ_DIR}')
    return paths


# 占位：后续 chunk 追加内容数据、HTML 生成、docx 生成、main
def load_data():
    """读取全部上游产物，返回供报告使用的数值字典。"""
    import json
    import numpy as np
    g = json.loads((DATA_DIR / 'gbm_params.json').read_text(encoding='utf-8'))
    rs = json.loads((DATA_DIR / 'return_stats.json').read_text(encoding='utf-8'))
    d = np.load(DATA_DIR / 'mc_results.npz')
    S0 = float(d['S0'])
    fp = d['final_prices']
    def pct(x):
        return (x / S0 - 1) * 100
    return {
        'S0': S0,
        'mu_d': g['mu_daily'], 'sig_d': g['sigma_daily'],
        'mu_a': g['mu_annual'], 'sig_a': g['sigma_annual'],
        'horizon': int(d['horizon_days']), 'n_sims': int(d['n_sims']),
        'mean': float(d['mean']), 'median': float(d['median']),
        'std': float(d['std']), 'min': float(d['min']), 'max': float(d['max']),
        'p5': float(d['p5']), 'p25': float(d['p25']),
        'p75': float(d['p75']), 'p95': float(d['p95']),
        'skew_final': float(d['skewness']),
        'mean_r': pct(float(d['mean'])), 'median_r': pct(float(d['median'])),
        'p5_r': pct(float(d['p5'])), 'p25_r': pct(float(d['p25'])),
        'p75_r': pct(float(d['p75'])), 'p95_r': pct(float(d['p95'])),
        'prob_loss': float((fp < S0).mean()) * 100,
        'prob_12': float((fp > 1.2 * S0).mean()) * 100,
        'prob_15': float((fp > 1.5 * S0).mean()) * 100,
        'prob_08': float((fp < 0.8 * S0).mean()) * 100,
        'prob_05': float((fp < 0.5 * S0).mean()) * 100,
        'ret_skew': rs['skew'], 'ret_kurt': rs['kurtosis'], 'ret_n': int(rs['count']),
        'ret_mean': rs['mean'], 'ret_std': rs['std'],
    }


# 占位
def build_content(D):
    """返回报告块列表。块为 (type, payload)：
       sec/sub/para/callout 文本；eq 公式key；table (headers, rows, align);
       figure (relpath, caption)。文本支持 **粗体** 标记。"""
    f = lambda x: f'{x:,.2f}'
    f1 = lambda x: f'{x:,.1f}'
    B = []
    A = B.append

    # ---- 一、执行摘要 ----
    A(('sec', '一、执行摘要'))
    A(('para', '本报告以英伟达（NVDA）为标的，基于近 2 年历史对数收益率估计几何布朗运动（GBM）参数，'
               f'模拟 **{D["n_sims"]:,}** 条未来 6 个月（{D["horizon"]} 个交易日）价格路径，得到终值的概率分布。'
               '核心结论以概率而非单一目标价表述：'))
    A(('para', f'**基准分布**：估值日（2026-06-08）收盘价为 **${f(D["S0"])}**。模拟终值的'
               f'**中位数约 ${f1(D["median"])}（{D["median_r"]:+.1f}%）**，**均值约 ${f1(D["mean"])}'
               f'（{D["mean_r"]:+.1f}%）**。均值显著高于中位数，反映分布**右偏**（偏度 {D["skew_final"]:+.2f}）——'
               '少数极端上涨路径抬高了均值，中位数更能代表"典型"结果。'))
    A(('para', f'**主要上行驱动**：AI 加速器与数据中心需求延续、毛利率维持高位，对应历史样本中年化 '
               f'{D["mu_a"]*100:.1f}% 的强劲漂移。模拟中价格涨破 1.2 倍的概率约 **{D["prob_12"]:.1f}%**，'
               f'涨破 1.5 倍的概率约 **{D["prob_15"]:.1f}%**。'))
    A(('para', f'**主要下行风险**：分布左尾偏厚。**6 个月内出现亏损的概率约 {D["prob_loss"]:.1f}%**；'
               f'5% 分位（VaR）对应价格 **${f1(D["p5"])}，即约 {D["p5_r"]:.1f}%** 的回撤；'
               f'跌破 0.8 倍的概率约 **{D["prob_08"]:.1f}%**。'))
    A(('para', f'**最影响信心的模型局限**：GBM 假设波动率恒定、收益率服从对数正态、价格路径连续无跳跃。'
               f'而 NVDA 真实日收益呈现**超额峰度 {D["ret_kurt"]:.2f}（肥尾）与负偏（{D["ret_skew"]:.2f}）**，'
               '意味着真实世界的极端下跌比模型假设更频繁、更剧烈。'
               '**模型最大的风险不是算错了数，而是生成收益的世界变化得比参数更快。**'))
    A(('para', '**决策含义（在上述假设下）**：当前价格隐含"优秀执行已被部分定价"的情形。'
               '回报呈**正偏但非对称**——上行尾部诱人，但下行尾部足够厚，'
               '使得仓位规模与风险承受能力比方向判断更关键。'))
    A(('figure', ('summary_dashboard.png', '图 0　六图总览仪表盘：历史股价、收益率、GBM 路径、终值分布、VaR 与收益率分布。')))

    # ---- 二、数据与假设 ----
    A(('sec', '二、数据与假设'))
    A(('table', (
        ['项目', '取值', '来源 / 说明'],
        [
            ['标的', '英伟达 NVDA', '—'],
            ['估值日 / 现价', f'2026-06-08 / ${f(D["S0"])}', '历史数据末日收盘价'],
            ['历史数据窗口', '2024-06-10 ～ 2026-06-08（约 2 年，500 个交易日）', 'yfinance，失败回退模拟'],
            ['预测期限', f'6 个月（{D["horizon"]} 个交易日，T=0.5 年）', '配置参数'],
            ['漂移率 μ（日 / 年化）', f'{D["mu_d"]:.6f} / {D["mu_a"]*100:.1f}%', '历史对数收益率均值 ×252'],
            ['波动率 σ（日 / 年化）', f'{D["sig_d"]:.6f} / {D["sig_a"]*100:.1f}%', '历史对数收益率标准差 ×√252'],
            ['模拟路径数', f'{D["n_sims"]:,} 条', '蒙特卡洛规模'],
            ['随机种子', '42', '保证结果可复现'],
        ],
        ['left', 'left', 'left'])))
    A(('para', '**数据日期提示**：所有参数均源自截至 2026-06-08 的历史窗口。'
               '若市场已发生新的重大变化（财报、政策、估值切换），参数会迅速过时，请以最新数据重估。'))
    A(('para', f'**关键假设的诚实披露**：μ 与 σ 完全由"近 2 年历史"估出。这 2 年恰逢 AI 行情强势期'
               '（区间累计涨幅 +71.6%），因此**漂移假设很可能被一段异常强劲的历史所锚定**'
               '（详见第八节偏差审计）。本报告不假装这个 μ 是中性的。'))

    # ---- 三、模型方法论 ----
    A(('sec', '三、模型方法论'))
    A(('para', '几何布朗运动的连续形式为：'))
    A(('eq', 'gbm'))
    A(('para', '其中 **μ（漂移）** 为价格的期望增长率（取历史年化收益率），'
               '**σ（波动率）** 决定路径发散程度，**dW** 为维纳过程增量，提供随机性。'))
    A(('para', '离散模拟采用对数正态步进（避免负价、数值稳定）：'))
    A(('eq', 'step'))
    A(('para', '日参数与年化参数的换算关系为：'))
    A(('eq', 'annual'))
    A(('para', f'用日参数迭代 {D["horizon"]} 步、重复 {D["n_sims"]:,} 次，即得终值分布。'
               '**GBM 的价值在于提供一个透明、可复现的基线**；但它对跳跃（财报/政策冲击）、波动率聚集、'
               '估值压缩、离散业务事件处理薄弱。换言之，GBM 适合回答"平稳世界里价格大致怎么扩散"，'
               '不适合回答"黑天鹅来了会怎样"。'))
    A(('para', '下图为按上述步进生成的 5 条示例路径，直观展示同一组参数下路径如何向不同方向发散：'))
    A(('figure', ('03_gbm_paths.png', '图 1　GBM 模拟的 5 条未来 6 个月示例价格路径。')))

    # ---- 四、历史股价与收益率分析 ----
    A(('sec', '四、历史股价与收益率分析'))
    A(('sub', '4.1　历史股价走势'))
    A(('para', '过去 2 年 NVDA 从约 $121.6 上行至 $208.64，区间累计涨幅约 **+71.6%**，'
               '期间最低 $94.18、最高 $235.47。走势整体向上但波动剧烈，体现高成长科技股的典型特征。'))
    A(('figure', ('01_price_trend.png', '图 2　NVDA 近 2 年收盘价走势。')))
    A(('sub', '4.2　对数收益率分析'))
    A(('para', '对数收益率定义为：'))
    A(('eq', 'logret'))
    A(('para', f'基于 {D["ret_n"]} 个日对数收益率样本，核心统计量如下：'))
    A(('table', (
        ['统计量', '数值', '含义'],
        [
            ['日均值', f'{D["ret_mean"]:.6f}', f'年化 ≈ {D["mu_a"]*100:.1f}%'],
            ['日标准差', f'{D["ret_std"]:.6f}', f'年化 ≈ {D["sig_a"]*100:.1f}%（高波动）'],
            ['偏度', f'{D["ret_skew"]:.3f}', '左偏：极端下跌略多于极端上涨'],
            ['超额峰度', f'{D["ret_kurt"]:.2f}', '远高于正态基准 0，肥尾：极端事件频率高于正态假设'],
            ['单日最大跌幅', '−18.6%', '真实存在的剧烈单日冲击（简单收益口径）'],
            ['单日最大涨幅', '+17.2%', '简单收益口径'],
        ],
        ['left', 'num', 'left'])))
    A(('figure', ('02_returns.png', '图 3　日对数收益率时序与分布。')))
    A(('para', '**这里埋下了 GBM 的第一道裂缝**：GBM 假设收益率服从正态（超额峰度=0、偏度=0），'
               '而真实数据是**负偏 + 肥尾**。这意味着后续模拟很可能**低估了左尾的厚度与下跌的剧烈程度**——'
               '一个在第七节会被反复强调的结构性局限。'))

    # ---- 五、蒙特卡洛模拟结果 ----
    A(('sec', '五、蒙特卡洛模拟结果'))
    A(('para', f'{D["n_sims"]:,} 条路径在 6 个月末的终值分布如下：'))
    A(('table', (
        ['指标', '结果', '相对现价', '解读'],
        [
            ['均值终值', f'${f(D["mean"])}', f'{D["mean_r"]:+.1f}%', '受上行尾部抬高，非典型结果'],
            ['中位数终值', f'${f(D["median"])}', f'{D["median_r"]:+.1f}%', '更具代表性的中枢情形'],
            ['标准差', f'${f(D["std"])}', '—', '分布很宽，不确定性大'],
            ['5% 分位（VaR）', f'${f(D["p5"])}', f'{D["p5_r"]:.1f}%', '严重下行情景'],
            ['25% 分位', f'${f(D["p25"])}', f'{D["p25_r"]:.1f}%', '温和下行情景'],
            ['75% 分位', f'${f(D["p75"])}', f'{D["p75_r"]:+.1f}%', '温和上行情景'],
            ['95% 分位', f'${f(D["p95"])}', f'{D["p95_r"]:+.1f}%', '强势上行情景'],
            ['最小 / 最大', f'${f1(D["min"])} / ${f1(D["max"])}', '−75% / +289%', '模拟极值'],
        ],
        ['left', 'num', 'num', 'left'])))
    A(('para', '**关键概率（在给定假设下）**：'))
    A(('table', (
        ['事件', '概率'],
        [
            ['6 个月内亏损 P(终值 < 现价)', f'{D["prob_loss"]:.1f}%'],
            ['涨破 1.2×（>$250）', f'{D["prob_12"]:.1f}%'],
            ['涨破 1.5×（>$313）', f'{D["prob_15"]:.1f}%'],
            ['跌破 0.8×（<$167）', f'{D["prob_08"]:.1f}%'],
            ['跌破 0.5×（<$104，腰斩）', f'{D["prob_05"]:.1f}%'],
        ],
        ['left', 'num'])))
    A(('figure', ('04_mc_dist.png', '图 4　10,000 条路径的终值分布与扇形区间。')))
    A(('para', '**分布特征解读**：'))
    A(('para', '**① 右偏**——源于 GBM 的对数正态结构：价格不会跌破 0，却可无限上涨，故均值被右尾拉高。'
               f'中位数 ${f1(D["median"])} 比均值 ${f1(D["mean"])} 更适合作为"典型预期"，用均值会系统性高估。'))
    A(('para', f'**② 置信带很宽**——5%–95% 区间从 ${f1(D["p5"])} 到 ${f1(D["p95"])}，跨度近 $260，'
               '超过现价本身。这是 48% 年化波动率的直接后果：高波动意味着模型本身就承认"我不太确定"。'))
    A(('para', f'**③ 盈亏近乎五五开**——尽管漂移为正，亏损概率仍达 {D["prob_loss"]:.1f}%，'
               '因为高波动稀释了正漂移的方向性优势。这正是"业务很好"与"股票现在值不值得买"必须分开看的量化证据。'))

    # ---- 六、基本面解读 ----
    A(('sec', '六、基本面解读：假设能否被业务支撑？'))
    A(('para', '模拟里的 μ=27.3% 不是凭空而来，它隐含着对 NVDA 业务的一组判断。把模型输入"翻译"回业务驱动，逐项追问：'))
    A(('para', '**收入增长**——数据中心与 AI 加速器需求是核心引擎，叠加网络（NVLink/InfiniBand）、'
               '软件（CUDA 生态）、汽车与机器人等增量。27.3% 的年化漂移要求需求继续高速兑现，'
               '等于假设 AI 资本开支周期不在预测期内见顶。'))
    A(('para', '**利润率**——高毛利依赖定价权与产品组合。竞争（AMD、自研 ASIC）、供给约束放松、'
               '客户议价力上升，都可能压缩毛利。'))
    A(('para', '**再投资与产能**——依赖晶圆代工先进制程与高带宽存储（HBM）供给、客户部署节奏，'
               '产能与供给链是兑现增长的物理约束。'))
    A(('para', '**风险项**——出口管制、超大规模客户的议价权与自研芯片替代、需求周期性，'
               '以及**估值倍数压缩**：即便业绩达标，市场愿意支付的市盈率下降也会独立打击股价。'))
    A(('para', '**核心追问**：业务基本面是否足以支撑模型采用的漂移？答案是"部分支撑、但高度依赖 AI 周期不转向"。'
               '**强劲的业务质量不等于此刻的股票吸引力**——后者还取决于当前价格已经定价了多少乐观预期。'))

    # ---- 七、概率与市场周期视角 ----
    A(('sec', '七、概率与市场周期视角'))
    A(('para', '把结论放进"赔率—赔付—风险补偿"的框架：'))
    A(('para', '**市场共识在定价什么？** 当前 $208 的价位，大概率已隐含"AI 龙头地位稳固 + 数据中心持续高增"的'
               '乐观叙事。也就是说，**优秀执行已被部分定价**，平庸的好消息未必能再推高股价，'
               '而任何低于预期都可能引发剧烈回调。'))
    A(('para', '**哪个情景赔率最高，哪个赔付最高？** 赔率最高的是中枢区间（25%–75% 分位，约 $178–$284，'
               '占一半概率）；赔付最高的是右尾（涨破 1.5× 概率 16.4%，但回报 +50% 以上）。'
               '二者并不重合——**最可能的结果不是最诱人的结果**。'))
    A(('para', '**考虑风险后是否有吸引力？** 上行尾部诱人，但 41% 的亏损概率与 −39% 的 5% 分位意味着'
               '风险补偿并不慷慨。是否吸引取决于投资者能否承受 6 个月内约 20% 概率跌破 $167 的波动，'
               '而非取决于均值是否为正。**赔率有利不代表单次结果有利。**'))

    # ---- 八、尾部风险与模型脆弱性 ----
    A(('sec', '八、尾部风险与模型脆弱性审查'))
    A(('para', '这是本报告最该被认真对待的一节。GBM 的最大问题不是公式错，而是它对世界的假设太温和。'))
    A(('para', '**GBM 没有捕捉的下行事件**——出口管制升级、重大客户削减资本开支、供应链冲击（HBM/代工）、'
               '监管或反垄断、会计意外、AI 资本开支周期突然回调。这些都是**跳跃（jump）**，'
               '而 GBM 的连续路径假设里根本没有跳跃。'))
    A(('para', f'**真实数据已经在报警**——第 4.2 节显示历史日收益超额峰度 {D["ret_kurt"]:.2f}（肥尾）、'
               f'负偏 {D["ret_skew"]:.2f}，单日曾跌 18.6%。GBM 用正态生成冲击，'
               f'**系统性低估了左尾**——真实的 5% 分位很可能比模型的 ${f1(D["p5"])} 更低。'))
    A(('para', '**路径依赖**——即使终值回到高位，中途一次深度回撤也可能触发止损、追加保证金，'
               '或迫使投资者在最差时点离场。终值分布看不见"过程中的痛"。'))
    A(('para', '**对参数的脆弱性**——μ 与 σ 都是从一段异常强劲历史估出的点估计。'
               '波动率小幅上升或漂移回归常态，结论就会明显恶化（见第九节）。'))
    A(('callout', '最重要的风险不是模拟在数值上算错了，而是生成收益的世界变化得比模型参数更新得更快。'))

    # ---- 九、敏感性与压力测试 ----
    A(('sec', '九、敏感性与压力测试'))
    A(('para', 'VaR 定义为最差分位相对现价的损失：'))
    A(('eq', 'var'))
    A(('para', '把关键假设各自施压，观察中位数与 5% 分位的移动（解析近似，与模拟基准一致）：'))
    A(('table', (
        ['情景', '漂移 μ', '波动率 σ', '中位数终值', '5% 分位', '相对基准'],
        [
            ['基准', '27.3%', '48.3%', '$225.6', '$128.6', '—'],
            ['漂移减半', '13.6%', '48.3%', '$210.7', '~$120', '中枢 −7%'],
            ['漂移归零（回归常态）', '0%', '48.3%', '$196.8', '$112.2', '中枢 −13%，已低于现价'],
            ['波动率 ×1.3（regime shift）', '27.3%', '62.8%', '$216.7', '$104.4', '左尾急剧恶化'],
            ['组合下行（低漂移+高波动）', '0%', '62.8%', '~$188', '~$96', '跌破现价且左尾击穿 $100'],
        ],
        ['left', 'num', 'num', 'num', 'num', 'left'])))
    A(('para', '**对中枢影响最大的是漂移 μ**：一旦漂移从"AI 异常期"回归常态（归零），中位数跌到 $197，'
               '低于现价——正回报的故事几乎完全由那段异常强劲的历史漂移撑着。'))
    A(('para', '**对左尾影响最大的是波动率 σ**：波动率上调 30%，5% 分位从 $128 砸到 $104。'
               '而在市场转向时，恰恰是波动率会先飙升，GBM 却假设它恒定——这是模型最危险的盲区。'))
    A(('figure', ('05_var.png', '图 5　5% VaR 左尾风险：最差 5% 情景的损失分布。')))
    A(('figure', ('06_return_dist.png', '图 6　6 个月持有期收益率分布与盈亏概率。')))

    # ---- 十、认知偏差审计 ----
    A(('sec', '十、认知偏差审计'))
    A(('para', '用一组检查清单审视本报告自身可能的偏差：'))
    A(('para', '**锚定（Anchoring）**——最大的偏差风险。μ=27.3% 直接锚定于近 2 年 +71.6% 的异常行情。'
               '若用更长周期或考虑均值回归，漂移理应更保守。报告已在第二、九节披露并做了归零压力测试。'))
    A(('para', '**可得性（Availability）**——AI 叙事过于鲜活，容易把"听得最多的故事"当成"最可能的结果"。'
               '报告刻意用概率（亏损 41%）对冲叙事诱惑。'))
    A(('para', '**过度自信（Overconfidence）**——10,000 条路径容易制造"很精确"的错觉。'
               '但路径再多也只是在重复同一组可能错误的假设，精度不等于准确。'))
    A(('para', '**确认偏差（Confirmation）**——报告刻意给下行假设与上行假设同等笔墨（压力测试、肥尾披露）。'))
    A(('para', '**基率忽视（Base-rate neglect）**——历史上能长期维持 27% 年化漂移的大型科技股极为稀少；'
               '对照大盘科技股的历史基率，会自然得出更谨慎的漂移。'))
    A(('para', '**最大的偏差风险一句话**：整份分析对正回报的信心，主要来自一段**可能不可重复的强势历史**'
               '被当成了对未来的中性估计——这是锚定与基率忽视的叠加。'))

    # ---- 十一、结论与风险提示 ----
    A(('sec', '十一、结论与风险提示'))
    A(('para', f'**模型在给定假设下提示什么**：未来 6 个月，NVDA 终值中位数约 ${f1(D["median"])}'
               f'（{D["median_r"]:+.1f}%），分布右偏、置信带很宽（5%–95% 为 ${f1(D["p5"])}–${f1(D["p95"])}）。'
               f'涨破 1.2× 概率约 {D["prob_12"]:.0f}%，但 6 个月内亏损概率也高达 {D["prob_loss"]:.0f}%，'
               f'5% 分位对应约 {D["p5_r"]:.0f}% 的回撤。回报呈**正偏但高度非对称**的特征。'))
    A(('para', '**模型不知道什么**：它不知道任何跳跃事件（政策、财报、供应链、估值切换），'
               '不知道波动率会在市场转向时飙升，也不知道当前价格已经定价了多少乐观预期。'
               '它的正回报中枢几乎完全依赖一段异常强劲历史所估出的漂移。'))
    A(('para', '**什么证据会改变结论**：'))
    A(('para', '· 漂移层面——AI 资本开支见顶信号、数据中心收入增速放缓、毛利率拐点、自研芯片替代加速，'
               '应下调 μ，中枢可能跌破现价。'))
    A(('para', '· 波动率层面——宏观或行业进入高波动 regime，应上调 σ，左尾显著恶化。'))
    A(('para', '· 估值层面——市场风险偏好下降导致倍数压缩，GBM 完全未建模，需独立评估。'))
    A(('callout', '本报告基于几何布朗运动这一简化模型和历史参数，仅用于统计建模与学习目的。'
                  '蒙特卡洛模拟输出的是概率分布，不是对未来价格的预测或保证，'
                  '更不构成任何个性化的买入、卖出或持有建议。模拟系统性低估了肥尾与跳跃风险，'
                  '真实损失可能超过 5% 分位所示。任何投资决策都应结合最新的基本面、估值、'
                  '个人风险承受能力并咨询持牌专业人士。据此操作，风险自负。'))
    A(('footer', '报告生成日期：2026-06-10　|　数据截至：2026-06-08　|　'
                 '模拟规模：10,000 条路径 × 126 交易日　|　随机种子：42（可复现）'))
    A(('footer', '分析框架：综合运用尾部风险（肥尾与脆弱性）、基本面估值（漂移与业务驱动桥接）、'
                 '概率与周期（赔率—赔付）、认知偏差审计四重视角。'))

    return B


def _esc(text):
    """转义 HTML 并把 **粗体** 转成 <strong>。"""
    import re
    text = _html.escape(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    return text


CSS = """
@page { size: A4; margin: 20mm 18mm 18mm 18mm; }
* { box-sizing: border-box; }
body { font-family:"Microsoft YaHei","SimHei",sans-serif; font-size:10.8pt;
  line-height:1.75; color:#1d1d1f; margin:0; }
.cover { text-align:center; padding-top:55mm; page-break-after:always; }
.cover h1 { font-size:27pt; color:#1a2a5e; margin:0 0 6mm; letter-spacing:1px; }
.cover .sub { font-size:14pt; color:#2c5aa0; margin-bottom:22mm; }
.cover .meta-bar { display:inline-block; border-top:2px solid #76b900;
  border-bottom:1px solid #d0d7e2; padding:6mm 10mm; font-size:11pt; color:#333; line-height:2; }
.cover .meta-bar b { color:#1a2a5e; }
.cover .disc { margin-top:20mm; font-size:9.5pt; color:#999; max-width:120mm;
  margin-left:auto; margin-right:auto; }
h1.sec { font-size:16pt; color:#1a2a5e; border-bottom:2px solid #1a2a5e;
  padding-bottom:2mm; margin:9mm 0 4mm; page-break-after:avoid; }
h2.sub { font-size:12.5pt; color:#2c5aa0; border-left:4px solid #76b900;
  padding-left:3mm; margin:6mm 0 3mm; page-break-after:avoid; }
p { margin:2.5mm 0; text-align:justify; }
strong { color:#1a2a5e; }
table { border-collapse:collapse; width:100%; margin:4mm 0; font-size:9.6pt;
  page-break-inside:avoid; }
th,td { border:1px solid #c3cdde; padding:1.8mm 3mm; vertical-align:middle; }
th { background:#e8eef7; color:#1a2a5e; font-weight:bold; text-align:center; }
tbody tr:nth-child(even){ background:#f6f8fc; }
td.num { text-align:center; font-variant-numeric:tabular-nums; }
td.left { text-align:left; }
.eq { text-align:center; margin:4mm 0; }
.eq img { height:26px; }
.eq.big img { height:34px; }
figure { text-align:center; margin:5mm 0; page-break-inside:avoid; }
figure img { width:84%; max-width:158mm; border:1px solid #e4e8f0; }
figcaption { font-size:9pt; color:#777; font-style:italic; margin-top:1.5mm; }
.callout { background:#fff8e6; border:1px solid #e0a800; border-left:5px solid #e0a800;
  padding:4mm 5mm; margin:5mm 0; font-size:10pt; page-break-inside:avoid; }
.callout::before { content:"\\26A0  风险提示"; display:block; font-weight:bold;
  color:#b8860b; margin-bottom:2mm; }
.footer-note { font-size:8.6pt; color:#999; border-top:1px solid #ddd;
  margin-top:6mm; padding-top:2mm; text-align:center; line-height:1.6; }
"""


def render_html(blocks, eq_paths):
    """把块列表渲染成出版级 HTML 字符串。"""
    def img_uri(p):
        return Path(p).resolve().as_uri()

    out = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
           f'<style>{CSS}</style></head><body>']
    # 封面
    out.append(
        '<section class="cover">'
        '<h1>英伟达（NVDA）股价预测报告</h1>'
        '<div class="sub">基于几何布朗运动（GBM）的蒙特卡洛模拟</div>'
        '<div class="meta-bar">估值日 <b>2026-06-08</b>　|　现价 <b>$208.64</b><br>'
        '模拟 <b>10,000</b> 条 × 126 交易日　|　随机种子 <b>42</b></div>'
        '<div class="disc">本报告为统计建模与学习用途的概率分析，'
        '不构成任何个性化投资建议、买卖指令或收益承诺。</div>'
        '</section>')

    footer_buf = []
    for kind, payload in blocks:
        if kind == 'sec':
            out.append(f'<h1 class="sec">{_esc(payload)}</h1>')
        elif kind == 'sub':
            out.append(f'<h2 class="sub">{_esc(payload)}</h2>')
        elif kind == 'para':
            out.append(f'<p>{_esc(payload)}</p>')
        elif kind == 'callout':
            out.append(f'<div class="callout">{_esc(payload)}</div>')
        elif kind == 'eq':
            big = ' big' if payload in ('step', 'annual') else ''
            out.append(f'<div class="eq{big}"><img src="{img_uri(eq_paths[payload])}"></div>')
        elif kind == 'figure':
            rel, cap = payload
            out.append(f'<figure><img src="{img_uri(FIG_DIR / rel)}">'
                       f'<figcaption>{_esc(cap)}</figcaption></figure>')
        elif kind == 'table':
            out.append(_html_table(payload))
        elif kind == 'footer':
            footer_buf.append(_esc(payload))
    if footer_buf:
        out.append('<div class="footer-note">' + '<br>'.join(footer_buf) + '</div>')
    out.append('</body></html>')
    return '\n'.join(out)


def _html_table(payload):
    headers, rows, align = payload
    h = ''.join(f'<th>{_esc(c)}</th>' for c in headers)
    body = []
    for row in rows:
        tds = []
        for ci, cell in enumerate(row):
            cls = align[ci] if ci < len(align) else 'left'
            tds.append(f'<td class="{cls}">{_esc(cell)}</td>')
        body.append('<tr>' + ''.join(tds) + '</tr>')
    return f'<table><thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def build_pdf(html_text):
    """写出 HTML 后用 Edge headless 打印成矢量 PDF。"""
    HTML_PATH.write_text(html_text, encoding='utf-8')
    if not Path(EDGE).exists():
        print('[pdf] 未找到 Edge，跳过 PDF；HTML 已生成 ->', HTML_PATH)
        return False
    cmd = [EDGE, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
           '--virtual-time-budget=12000',
           f'--print-to-pdf={PDF_PATH}', HTML_PATH.resolve().as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding='utf-8', errors='ignore')
    # Edge headless 会向 stderr 打 task_manager 噪音，按产物判断成功
    if PDF_PATH.exists() and PDF_PATH.stat().st_size > 10000:
        print('[pdf]  已输出 ->', PDF_PATH, f'({PDF_PATH.stat().st_size//1024} KB)')
        return True
    print('[pdf] 失败：', r.stderr[-300:])
    return False


def build_docx(blocks, eq_paths):
    """用 python-docx 生成同内容 docx；公式用同一批 PNG。"""
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn

    def set_cjk(run, name='微软雅黑'):
        run.font.name = name
        run._element.rPr.rFonts.set(qn('w:eastAsia'), name)

    def add_rich(p, text):
        """把 **粗体** 写入段落。"""
        import re
        for i, seg in enumerate(re.split(r'\*\*(.+?)\*\*', text)):
            if not seg:
                continue
            run = p.add_run(seg)
            set_cjk(run)
            if i % 2 == 1:
                run.bold = True
                run.font.color.rgb = RGBColor(0x1a, 0x2a, 0x5e)

    doc = Document()
    normal = doc.styles['Normal']
    normal.font.size = Pt(10.5)
    set_cjk(normal)
    # 封面
    t = doc.add_heading('英伟达（NVDA）股价预测报告', level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in t.runs:
        set_cjk(r)
    sub = doc.add_paragraph('基于几何布朗运动（GBM）的蒙特卡洛模拟')
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in sub.runs:
        set_cjk(r); r.font.size = Pt(13); r.font.color.rgb = RGBColor(0x2c, 0x5a, 0xa0)
    bar = doc.add_paragraph('估值日 2026-06-08  |  现价 $208.64  |  模拟 10,000 条 × 126 日  |  种子 42')
    bar.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in bar.runs:
        set_cjk(r); r.font.size = Pt(10.5)

    for kind, payload in blocks:
        if kind == 'sec':
            h = doc.add_heading(level=1); add_rich(h, payload)
            for r in h.runs:
                set_cjk(r)
        elif kind == 'sub':
            h = doc.add_heading(level=2); add_rich(h, payload)
            for r in h.runs:
                set_cjk(r)
        elif kind == 'para':
            add_rich(doc.add_paragraph(), payload)
        elif kind == 'callout':
            p = doc.add_paragraph()
            run = p.add_run('⚠ 风险提示：')
            set_cjk(run); run.bold = True; run.font.color.rgb = RGBColor(0xb8, 0x86, 0x0b)
            add_rich(p, payload)
            p.paragraph_format.left_indent = Inches(0.2)
        elif kind == 'footer':
            p = doc.add_paragraph()
            run = p.add_run(payload.replace('**', ''))
            set_cjk(run); run.font.size = Pt(8.5); run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == 'eq':
            doc.add_picture(str(eq_paths[payload]), height=Inches(0.32 if payload in ('gbm', 'logret', 'var') else 0.42))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == 'figure':
            rel, cap = payload
            img = FIG_DIR / rel
            if img.exists():
                doc.add_picture(str(img), width=Inches(5.9))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                c = doc.add_paragraph(cap)
                c.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in c.runs:
                    set_cjk(r); r.italic = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
        elif kind == 'table':
            _docx_table(doc, payload, set_cjk)

    doc.save(str(DOCX_PATH))
    print('[docx] 已输出 ->', DOCX_PATH, f'({DOCX_PATH.stat().st_size//1024} KB)')


def _docx_table(doc, payload, set_cjk):
    from docx.shared import Pt
    headers, rows, _align = payload
    t = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    t.style = 'Light Grid Accent 1'
    for ci, htext in enumerate(headers):
        cell = t.rows[0].cells[ci]
        cell.text = htext
        for r in cell.paragraphs[0].runs:
            set_cjk(r); r.bold = True; r.font.size = Pt(9)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            if ci < len(headers):
                cell = t.rows[ri].cells[ci]
                cell.text = str(val)
                for r in cell.paragraphs[0].runs:
                    set_cjk(r); r.font.size = Pt(8.5)


def build_md(blocks, eq_paths):
    """同步写出 markdown（公式用 PNG 图片引用，相对 reports 目录）。"""
    lines = ['# 英伟达（NVDA）股价预测报告',
             '## 基于几何布朗运动（GBM）的蒙特卡洛模拟', '',
             '> 估值日 2026-06-08 | 现价 $208.64 | 模拟 10,000 条 × 126 日 | 种子 42',
             '>', '> 本报告为统计建模与学习用途的概率分析，不构成投资建议。', '']
    for kind, payload in blocks:
        if kind == 'sec':
            lines += ['', f'## {payload}', '']
        elif kind == 'sub':
            lines += ['', f'### {payload}', '']
        elif kind == 'para':
            lines += [payload, '']
        elif kind == 'callout':
            lines += [f'> **⚠ 风险提示**：{payload}', '']
        elif kind == 'eq':
            rel = os.path.relpath(eq_paths[payload], REPORT_DIR).replace('\\', '/')
            lines += [f'![公式]({rel})', '']
        elif kind == 'figure':
            rel, cap = payload
            lines += [f'![{cap}](../figures/{rel})', '', f'*{cap}*', '']
        elif kind == 'table':
            headers, rows, _a = payload
            lines.append('| ' + ' | '.join(headers) + ' |')
            lines.append('|' + '|'.join(['---'] * len(headers)) + '|')
            for row in rows:
                lines.append('| ' + ' | '.join(str(c) for c in row) + ' |')
            lines.append('')
        elif kind == 'footer':
            lines += ['', f'*{payload.replace("**", "")}*']
    MD_PATH.write_text('\n'.join(lines), encoding='utf-8')
    print('[md]   已输出 ->', MD_PATH)


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    eq_paths = render_equations()
    D = load_data()
    blocks = build_content(D)
    print(f'[content] 共 {len(blocks)} 个内容块')
    build_md(blocks, eq_paths)
    build_docx(blocks, eq_paths)
    ok = build_pdf(render_html(blocks, eq_paths))
    print('[done] 三格式就绪：md / docx' + (' / pdf' if ok else '（pdf 未生成）'))


if __name__ == '__main__':
    main()





