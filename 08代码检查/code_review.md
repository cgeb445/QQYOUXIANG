# NVDA 流水线代码审查报告（08 代码检查 agent）

- 审查时间：2026-06-10
- 审查范围：`src/` 下 9 个脚本 + `config/style.py`
- 审查方式：只读静态审查 + 少量运行验证（tz 行为、数据契约核对），未修改任何业务代码

## 一、概述

本次共审查 9 个脚本，覆盖数据获取、清洗、可视化、GBM 建模、蒙特卡洛模拟与风险分析全链路。

**总体结论：代码质量良好，可以通过审查（DONE_WITH_CONCERNS）。**

- 数据契约：上下游文件名 **全部对得上**（9/9 链路一致）。
- 数值公式：对数收益率、GBM 年化、GBM 离散步进、蒙特卡洛、VaR、收益率分布 **全部正确**。
- 中文注释与命名：规范清晰，每步均有中文注释，初学者可读性强。
- 主要遗留问题集中在 **import / 路径机制不统一**（部分脚本依赖运行时工作目录为项目根），以及若干健壮性/冗余的次要项。

问题数量统计：
- 严重（Critical）：**0**
- 重要（Important）：**1**
- 次要（Minor）：**5**

## 二、通过项（做得好的）

### 命名规范与中文注释
- 变量命名语义清晰：`mu_daily / sigma_daily / mu_annual / sigma_annual / horizon_days / final_prices / price_paths / var_drop_pct / prob_gain / prob_loss` 等一看即懂。
- 每一步都有中文注释，且多处给出"为什么"而非只有"做什么"（如 05 对随机因子 Z 的解释、04 对 `density=True` 的解释）。
- 函数封装合理：01 用 `fetch_real()` / `fetch_simulated()` 分离真实与回退逻辑。

### 复用 config 样式（统一样式 + SimHei 中文字体）
- 所有绘图脚本（03/04/05/06/06b/06c/07）均导入并调用了 `setup_style()`，并使用 `COLORS` 调色板，中文字体（SimHei）统一生效。
- 01/02 不绘图，未强制要求，符合预期。

### 数值与可复现性
- `seed=42` 在 `setup_style()` 内统一设置；05/06 又显式 `np.random.seed(42)` 再设一次，蒙特卡洛可复现。
- 验证：`gbm_params.json` 中 `mu_daily=0.00108224645`、`sigma_daily=0.03043137905`，与 `return_stats.json` 完全一致（仅末位浮点误差），说明 04→05 参数链路自洽。

### 健壮性亮点
- 01 `fetch_real()` 用 `close.values.ravel()` 兼容 yfinance 返回的 MultiIndex 列，避免常见的列名报错。
- 01 真实数据失败时回退 GBM 模拟，并打印数据来源，链路不中断。
- 02 清洗步骤完整：数值化、去 NaN、去非正价、去重复日期、去时区、按日期升序，符合"仅 Price、升序、无时区"契约。
- 06/05 路径模拟全程向量化（`cumprod`），起点 `S0` 用 `np.vstack` 接回，时间轴与价格矩阵行数严格对齐（127 = 1 起点 + 126 步）。

## 三、问题项（按严重程度）

### 重要（Important）

**[I-1] import / 路径机制不统一，03/04/07 依赖工作目录为项目根**
- 涉及脚本：`03_price_viz.py:7`、`04_returns_analysis.py:14`、`07_viz_summary.py:10`
- 现象：03/04/07 使用 `sys.path.insert(0, '.')` + `from config.style import ...`，并用相对路径 `'artifacts/data/...'` 读写文件；而 05/06/06b/06c 使用 `sys.path.append(.../config)`（基于 `__file__`）+ `from style import ...`，并用 `Path(__file__).resolve().parents[1]` 构造绝对路径。
- 影响：前者（含 01/02 的相对路径）**只有在工作目录恰为项目根时才能运行**；若从其它目录执行（如 `python src/03_price_viz.py`），`sys.path.insert(0,'.')` 与相对路径都会失效，导致 import 失败或找不到 CSV。后者（05/06 系列）则与工作目录无关，更健壮。
- 建议：统一为 `__file__` 基准的方案（参考 05/06）——`ROOT = Path(__file__).resolve().parents[1]`，import 与文件路径都基于 `ROOT`。这样整条流水线无论从哪个目录调用都稳定。

### 次要（Minor）

**[M-1] 05 重新读取 log_returns.csv 重算 μ/σ，而非直接读 return_stats.json**
- 位置：`05_gbm_modeling.py:28-30`
- 说明：04 已把 mean/std 存入 `return_stats.json`，05 却从 `log_returns.csv` 重算。结果经验证一致（DRY 轻微违背），好处是自包含。属设计取舍，可不改；若改，直接读 JSON 更省事且消除二次计算误差风险。

**[M-2] 样本/总体标准差（ddof）说明——实际无不一致**
- 位置：`04_returns_analysis.py:36`（pandas `.std()`，ddof=1 样本）、`05:30`（pandas `.std()`，ddof=1 样本）、`06_monte_carlo.py:65` 与 `06c:39`（numpy `.std()`，ddof=0 总体）
- 说明：提示词担心的"04 用样本 std、06 用总体 std 不一致"经核对 **不构成模型层面的不一致**：04/05 的 ddof=1 作用于 *输入日对数收益率*（用于估计 GBM 参数），而 06/06c 的 ddof=0 作用于 *输出价格/收益率分布* 的描述统计，二者是不同对象。GBM 参数链路（04→05）全程一致使用样本 std。影响：仅 06/06c 的描述性 std 在 ddof 上与 04 风格不同，对 10000 样本而言差异可忽略（约 1/N）。建议：如追求风格统一，可在 06/06c 描述统计处显式 `ddof=1`，但非必须。

**[M-3] 未来交易日轴未排除市场假日**
- 位置：`05:70`、`06:54` 的 `pd.bdate_range(...)`
- 说明：`bdate_range` 仅按工作日生成，未剔除美股节假日，6 个月窗口可能比真实交易日略多几天。对概率分布与 VaR 的量级无实质影响，属预测场景可接受的近似。建议：如需更严谨可接入交易日历（如 `pandas_market_calendars`），可选。

**[M-4] 06 注释中硬编码示例日期/数值**
- 位置：`06_monte_carlo.py:52`（注释"最后交易日 2026-06-08"）、`06b:29-31`（注释"208.64 / 237.64 / 127.55 / -38.9%"）
- 说明：这些是写死在注释里的示例值，数据更新后注释会与实际不符（代码本身用变量、无误）。建议：注释改为不含具体数字的描述，避免误导。

**[M-5] 01/02 相对路径与工作目录耦合（与 I-1 同源，单列以便排查）**
- 位置：`01_data_fetch.py:7`（`os.path.join("artifacts","data",...)`）、`02_data_clean.py:8,47`（`"artifacts/data/..."`）
- 说明：同样依赖 cwd=项目根。01 用 `os.makedirs(exist_ok=True)` 自建目录尚可，但 02 直接写 `artifacts/data/clean_nvda.csv` 且未建目录，依赖 01 先行创建。流水线顺序执行下无问题，单独运行 02 在空环境会失败。建议同 I-1 统一为 `__file__` 基准并补 `mkdir`。

## 四、数据契约一致性核对表

| 环节 | 读取 | 产出 | 与下游对接 | 结果 |
|---|---|---|---|---|
| 01 | （yfinance / GBM 回退） | `artifacts/data/raw_nvda.csv` | → 02 读 raw | √ |
| 02 | `raw_nvda.csv` | `artifacts/data/clean_nvda.csv`（仅 Price/升序/无时区） | → 03/04/05/06 读 clean | √ |
| 03 | `clean_nvda.csv` | `artifacts/figures/01_price_trend.png` | → 07 拼图 | √ |
| 04 | `clean_nvda.csv` | `log_returns.csv` + `return_stats.json` + `return_summary.csv` + `02_returns.png` | → 05 读 log_returns；07 拼图 | √ |
| 05 | `log_returns.csv`（μ/σ）+ `clean_nvda.csv`（S0/last_date） | `gbm_params.json` + `03_gbm_paths.png` | → 06 读 params；07 拼图 | √ |
| 06 | `gbm_params.json` + `clean_nvda.csv`（last_date） | `mc_results.npz` + `04_mc_dist.png` | → 06b/06c 读 npz；07 拼图 | √ |
| 06b | `mc_results.npz` | `05_var.png` | → 07 拼图 | √ |
| 06c | `mc_results.npz` | `06_return_dist.png` | → 07 拼图 | √ |
| 07 | 6 张 PNG（01~06） | `summary_dashboard.png` | 终点 | √ |

**结论：9/9 链路全部对得上（√）。** 注：05 额外读取 `clean_nvda.csv` 取 S0/最后交易日，06 额外读取 `clean_nvda.csv` 取最后交易日构造日期轴——均为合理补充读取，不破坏契约。

## 五、数值正确性核对

| 公式 | 期望 | 实际位置/实现 | 结果 |
|---|---|---|---|
| 对数收益率 | `ln(Price/Price.shift(1))` 后 `dropna` | `04:29` `np.log(df['Price']/df['Price'].shift(1))` + `04:32` `dropna()` | √ |
| GBM 年化 μ | `mu_daily*252` | `05:34` `mu_daily*steps_per_year(=252)` | √ |
| GBM 年化 σ | `sigma_daily*sqrt(252)` | `05:35` `sigma_daily*np.sqrt(252)` | √ |
| GBM 离散步进 | `S(t+1)=S(t)*exp((μ_d-0.5σ_d²)+σ_d·Z)`，用日参数、126 步 | `05:63-66` 与 `06:42-46` 完全一致，drift=`mu_daily-0.5*sigma_daily**2`，未混用年化参数 | √ |
| 蒙特卡洛规模 | 10000 条、126 天 | `06:41` `n_sims=10000`，`06:43` Z shape `(horizon_days=126, 10000)` | √ |
| VaR | 5% 分位 p5 | `06:68` `np.percentile(final_prices,5)`；06b 读 `d['p5']` | √ |
| 6 月收益率 | `final/S0 - 1` | `06c:34` `(final_prices/S0-1)*100` | √ |
| 盈利/亏损概率 | `P(returns>0)` / `P(returns<0)` | `06c:44-45` `(returns<0).mean()` / `(returns>0).mean()` | √ |
| 可复现 seed | 42 | `style.py:34` + `05:24` + `06:29` | √ |

**结论：全部公式 √，无数值错误。**

## 六、改进建议汇总

1. **（重要）统一 import 与文件路径机制**：全部脚本改用 `ROOT = Path(__file__).resolve().parents[1]` 基准（参考 05/06），消除对工作目录的依赖，使任意脚本可独立运行。
2. **（次要）05 直接读 `return_stats.json`** 获取 μ/σ，避免重复从 `log_returns.csv` 重算。
3. **（次要）统一描述统计的 ddof**：如需风格一致，06/06c 的 `np.std` 显式加 `ddof=1`（对结论无实质影响）。
4. **（次要）注释去硬编码**：06/06b 注释中的具体日期与价位改为非数字描述，避免数据更新后失真。
5. **（次要）02 补 `os.makedirs(exist_ok=True)`** 并改绝对路径，使其可脱离 01 单独运行。
6. **（可选）交易日历**：未来日期轴接入美股交易日历以剔除节假日，提升严谨度。

---
*本报告为只读审查产出，未修改任何业务代码。*
