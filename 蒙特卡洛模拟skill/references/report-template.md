# NVDA 报告出版级 HTML/CSS 模板

本文件给出 PDF 通道使用的 HTML 骨架与 CSS。生成脚本据此套用，保证布局一致、美观、专业。

## 设计基调

- 主色：深蓝 `#1a2a5e`（标题）、辅助蓝 `#2c5aa0`、网格线灰 `#d0d7e2`。
- 强调：NVIDIA 绿 `#76b900` 仅用于极少量点缀（信息条边、关键数字）。
- 背景：纯白；表头浅蓝 `#e8eef7`；偶数行 `#f6f8fc`；风险卡片 `#fff8e6` 配橙边 `#e0a800`。
- 字体：`"Microsoft YaHei","SimHei",sans-serif`；数字与公式可用 `Cambria,"Times New Roman"`。

## CSS（核心，生成脚本内联进 <style>）

```css
@page { size: A4; margin: 20mm 18mm 18mm 18mm;
  @bottom-center { content: counter(page) " / " counter(pages); font-size: 9pt; color:#888; } }
* { box-sizing: border-box; }
body { font-family:"Microsoft YaHei","SimHei",sans-serif; font-size:10.8pt;
  line-height:1.75; color:#1d1d1f; margin:0; }
/* 封面 */
.cover { text-align:center; padding-top:60mm; page-break-after:always; }
.cover h1 { font-size:26pt; color:#1a2a5e; margin:0 0 6mm; letter-spacing:1px; }
.cover .sub { font-size:14pt; color:#2c5aa0; margin-bottom:20mm; }
.cover .meta-bar { display:inline-block; border-top:2px solid #76b900;
  border-bottom:1px solid #d0d7e2; padding:6mm 10mm; font-size:11pt; color:#333; }
.cover .meta-bar b { color:#1a2a5e; }
/* 标题层级 */
h1.sec { font-size:17pt; color:#1a2a5e; border-bottom:2px solid #1a2a5e;
  padding-bottom:2mm; margin:10mm 0 4mm; page-break-after:avoid; }
h2.sub { font-size:13pt; color:#2c5aa0; border-left:4px solid #76b900;
  padding-left:3mm; margin:6mm 0 3mm; page-break-after:avoid; }
p { margin:2.5mm 0; text-align:justify; }
strong { color:#1a2a5e; }
/* 表格 */
table { border-collapse:collapse; width:100%; margin:4mm 0; font-size:9.8pt;
  page-break-inside:avoid; }
th,td { border:1px solid #c3cdde; padding:2mm 3mm; }
th { background:#e8eef7; color:#1a2a5e; font-weight:bold; text-align:center; }
tbody tr:nth-child(even){ background:#f6f8fc; }
td.num { text-align:center; font-variant-numeric:tabular-nums; }
/* 公式图 */
.eq { text-align:center; margin:4mm 0; }
.eq img { height:auto; }
/* 普通配图 */
figure { text-align:center; margin:5mm 0; page-break-inside:avoid; }
figure img { width:85%; max-width:160mm; border:1px solid #e4e8f0; }
figcaption { font-size:9pt; color:#777; font-style:italic; margin-top:1.5mm; }
/* 代码/参数块 */
pre { background:#f4f6fa; border-left:3px solid #2c5aa0; padding:3mm 4mm;
  font-family:Consolas,monospace; font-size:9.5pt; overflow-x:auto; }
/* 风险提示卡片 */
.callout { background:#fff8e6; border:1px solid #e0a800; border-left:5px solid #e0a800;
  padding:4mm 5mm; margin:5mm 0; border-radius:2px; font-size:10pt; }
.callout::before { content:"⚠ 风险提示"; display:block; font-weight:bold;
  color:#b8860b; margin-bottom:2mm; }
.footer-note { font-size:8.5pt; color:#999; border-top:1px solid #ddd;
  margin-top:8mm; padding-top:2mm; text-align:center; }
```

## HTML 骨架

```html
<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>/* 上面的 CSS */</style></head><body>
<section class="cover">
  <h1>英伟达（NVDA）股价预测报告</h1>
  <div class="sub">基于几何布朗运动（GBM）的蒙特卡洛模拟</div>
  <div class="meta-bar">
    估值日 <b>2026-06-08</b>　|　现价 <b>$208.64</b>　|　
    模拟 <b>10,000</b> 条 × 126 日　|　随机种子 <b>42</b>
  </div>
</section>
<!-- 正文：h1.sec / h2.sub / p / table / figure / .eq / .callout -->
</body></html>
```

## 公式渲染约定（matplotlib mathtext）

脚本用如下方式把 LaTeX 片段渲染成透明 PNG：

```python
import matplotlib.pyplot as plt
def render_eq(latex, path, fontsize=22):
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${latex}$", fontsize=fontsize)
    fig.savefig(path, dpi=220, transparent=True, bbox_inches='tight', pad_inches=0.08)
    plt.close(fig)
```

常用公式 LaTeX：

- GBM 微分式：`dS = \mu S\,dt + \sigma S\,dW`
- 对数正态步进：`S_{t+1} = S_t\,\exp\!\left[\left(\mu_d - \tfrac{1}{2}\sigma_d^2\right) + \sigma_d Z\right],\quad Z\sim N(0,1)`
- 年化换算：`\mu_{ann} = \mu_d \times 252,\qquad \sigma_{ann} = \sigma_d \sqrt{252}`
- 对数收益率：`r_t = \ln\!\left(\frac{P_t}{P_{t-1}}\right)`
- VaR：`\mathrm{VaR}_{5\%} = P_{5} - S_0`

## docx 排版要点（python-docx）

- 标题用内置 Heading 1/2 并设 eastAsia 字体为微软雅黑。
- 表格用 `Light Grid Accent 1` 样式，表头行加粗。
- 公式插入对应 PNG（与 PDF 同一批），段落居中。
- 风险提示段加底纹（浅黄）或加边框近似 callout 效果。
- 封面信息用一个单行表格或居中段落模拟。

## 预览校验脚本

```python
import fitz
doc = fitz.open("NVDA_report.pdf")
for i in [0,1,2]:           # 封面、方法论（含公式）、结果表
    doc[i].get_pixmap(dpi=120).save(f"_chk_{i}.png")
```

渲染后用 Read 查看 `_chk_*.png`，确认公式工整、表格不错位、无孤行，校验后删除临时图。
