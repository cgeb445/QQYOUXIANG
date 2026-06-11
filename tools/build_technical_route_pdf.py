from __future__ import annotations

import html
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image as RLImage,
    KeepTogether,
    ListFlowable,
    ListItem,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE_MD = ROOT / "技术路线分析汇报总结.md"
OUTPUT_DIR = ROOT / "output" / "pdf"
ASSET_DIR = OUTPUT_DIR / "assets"
PREVIEW_DIR = OUTPUT_DIR / "preview"
PDF_PATH = OUTPUT_DIR / "NVDA多Agent技术路线分析汇报.pdf"
ROUTE_IMAGE_PATH = ASSET_DIR / "NVDA多Agent技术路线图.png"
LANDSCAPE_A4 = landscape(A4)

FONT_DIR = Path("C:/Windows/Fonts")
FONT_REG = FONT_DIR / "msyh.ttc"
FONT_BOLD = FONT_DIR / "msyhbd.ttc"
FONT_HEI = FONT_DIR / "simhei.ttf"


def register_fonts() -> tuple[str, str]:
    regular = "MSYH"
    bold = "MSYHB"
    if FONT_REG.exists():
        pdfmetrics.registerFont(TTFont(regular, str(FONT_REG)))
    else:
        pdfmetrics.registerFont(TTFont(regular, str(FONT_HEI)))
    if FONT_BOLD.exists():
        pdfmetrics.registerFont(TTFont(bold, str(FONT_BOLD)))
    else:
        pdfmetrics.registerFont(TTFont(bold, str(FONT_HEI)))
    return regular, bold


FONT_NAME, FONT_NAME_BOLD = register_fonts()


def sanitize_text(text: str) -> str:
    return (
        text.replace("\u2011", "-")
        .replace("\u2010", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2212", "-")
    )


def rich(text: str) -> str:
    text = sanitize_text(text)
    text = html.escape(text)
    text = re.sub(
        r"\*\*(.+?)\*\*",
        rf'<font name="{FONT_NAME_BOLD}" color="#17385F">\1</font>',
        text,
    )
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" color="#334155">\1</font>', text)
    return text


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(rich(text), style)


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    styles = {
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName=FONT_NAME_BOLD,
            fontSize=25,
            leading=33,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#102A43"),
            wordWrap="CJK",
            spaceAfter=8,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["Normal"],
            fontName=FONT_NAME,
            fontSize=13,
            leading=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#2B5C8A"),
            wordWrap="CJK",
            spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "Heading1CN",
            parent=base["Heading1"],
            fontName=FONT_NAME_BOLD,
            fontSize=15,
            leading=22,
            textColor=colors.HexColor("#102A43"),
            wordWrap="CJK",
            spaceBefore=9,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "Heading2CN",
            parent=base["Heading2"],
            fontName=FONT_NAME_BOLD,
            fontSize=11.5,
            leading=17,
            textColor=colors.HexColor("#1E5A8A"),
            wordWrap="CJK",
            spaceBefore=6,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "BodyCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=9.6,
            leading=15.8,
            alignment=TA_JUSTIFY,
            textColor=colors.HexColor("#1F2933"),
            wordWrap="CJK",
            spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "SmallCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=8.2,
            leading=12.5,
            textColor=colors.HexColor("#52606D"),
            wordWrap="CJK",
        ),
        "caption": ParagraphStyle(
            "CaptionCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=8.2,
            leading=12,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#66788A"),
            wordWrap="CJK",
            spaceBefore=3,
            spaceAfter=8,
        ),
        "callout": ParagraphStyle(
            "CalloutCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=9.2,
            leading=14.5,
            textColor=colors.HexColor("#354052"),
            wordWrap="CJK",
            leftIndent=4,
            rightIndent=4,
            spaceBefore=4,
            spaceAfter=4,
        ),
        "table_header": ParagraphStyle(
            "TableHeaderCN",
            parent=base["BodyText"],
            fontName=FONT_NAME_BOLD,
            fontSize=8.2,
            leading=11,
            alignment=TA_CENTER,
            textColor=colors.white,
            wordWrap="CJK",
        ),
        "table_cell": ParagraphStyle(
            "TableCellCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=7.7,
            leading=10.5,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#243B53"),
            wordWrap="CJK",
        ),
        "table_cell_center": ParagraphStyle(
            "TableCellCenterCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=7.7,
            leading=10.5,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#243B53"),
            wordWrap="CJK",
        ),
    }
    return styles


STYLES = build_styles()


def draw_page_background(canvas, doc):
    canvas.saveState()
    canvas.setPageSize(A4)
    width, height = A4
    if doc.page == 1:
        canvas.setFillColor(colors.HexColor("#F7FAF5"))
        canvas.rect(0, 0, width, height, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#E8F3DF"))
        canvas.circle(width - 22 * mm, height - 18 * mm, 55 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#EEF3FA"))
        canvas.circle(15 * mm, 18 * mm, 45 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#76B900"))
        canvas.rect(0, height - 7 * mm, width, 7 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#102A43"))
        canvas.rect(0, height - 7 * mm, 60 * mm, 7 * mm, stroke=0, fill=1)
    else:
        canvas.setFillColor(colors.HexColor("#FBFCFD"))
        canvas.rect(0, 0, width, height, stroke=0, fill=1)
        canvas.setStrokeColor(colors.HexColor("#D9E2EC"))
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, height - 15 * mm, width - 18 * mm, height - 15 * mm)
        canvas.setFillColor(colors.HexColor("#52606D"))
        canvas.setFont(FONT_NAME, 7.5)
        canvas.drawString(18 * mm, 10 * mm, "NVDA 多 Agent 技术路线分析汇报")
        canvas.drawRightString(width - 18 * mm, 10 * mm, f"{doc.page}")
    canvas.restoreState()


def draw_landscape_background(canvas, doc):
    canvas.saveState()
    canvas.setPageSize(LANDSCAPE_A4)
    width, height = LANDSCAPE_A4
    canvas.setFillColor(colors.HexColor("#FBFCFD"))
    canvas.rect(0, 0, width, height, stroke=0, fill=1)
    canvas.setStrokeColor(colors.HexColor("#D9E2EC"))
    canvas.setLineWidth(0.5)
    canvas.line(14 * mm, height - 12 * mm, width - 14 * mm, height - 12 * mm)
    canvas.setFillColor(colors.HexColor("#52606D"))
    canvas.setFont(FONT_NAME, 7.5)
    canvas.drawString(14 * mm, 8 * mm, "NVDA 多 Agent 技术路线分析汇报")
    canvas.drawRightString(width - 14 * mm, 8 * mm, f"{doc.page}")
    canvas.restoreState()


def add_section_title(story, title: str, number: str | None = None):
    prefix = f"{number}  " if number else ""
    story.append(p(prefix + title, STYLES["h1"]))


def add_h2(story, title: str):
    story.append(p(title, STYLES["h2"]))


def callout(text: str):
    body = [[p(text, STYLES["callout"])]]
    t = Table(body, colWidths=[166 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF7E6")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#F0B429")),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return t


def make_table(
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    center_cols: set[int] | None = None,
    font_size_delta: float = 0,
) -> Table:
    center_cols = center_cols or set()
    data = [[Paragraph(rich(h), STYLES["table_header"]) for h in headers]]
    for row in rows:
        rendered = []
        for i, cell in enumerate(row):
            style = STYLES["table_cell_center"] if i in center_cols else STYLES["table_cell"]
            if font_size_delta:
                style = ParagraphStyle(
                    f"{style.name}{font_size_delta}",
                    parent=style,
                    fontSize=style.fontSize + font_size_delta,
                    leading=style.leading + font_size_delta,
                )
            rendered.append(Paragraph(rich(str(cell)), style))
        data.append(rendered)

    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17385F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#BCCCDC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for row_idx in range(1, len(data)):
        if row_idx % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#F5F8FB")))
    t.setStyle(TableStyle(style_cmds))
    return t


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> int:
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        current = ""
        for char in raw:
            candidate = current + char
            if text_width(draw, candidate, font) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = char
        if current:
            lines.append(current)
    return lines


def load_pil_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        FONT_BOLD if bold else FONT_REG,
        FONT_HEI,
        FONT_DIR / "Dengb.ttf" if bold else FONT_DIR / "Deng.ttf",
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def plaque_points(x1: int, y1: int, x2: int, y2: int, notch: int) -> list[tuple[int, int]]:
    return [
        (x1 + notch, y1),
        (x2 - notch, y1),
        (x2 - notch // 2, y1 + notch // 2),
        (x2, y1 + notch),
        (x2, y2 - notch),
        (x2 - notch // 2, y2 - notch // 2),
        (x2 - notch, y2),
        (x1 + notch, y2),
        (x1 + notch // 2, y2 - notch // 2),
        (x1, y2 - notch),
        (x1, y1 + notch),
        (x1 + notch // 2, y1 + notch // 2),
    ]


def draw_plaque(
    base: Image.Image,
    box: tuple[int, int, int, int],
    text: str,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int],
    font_size: int = 36,
    dark: bool = True,
):
    x1, y1, x2, y2 = box
    notch = max(18, min(34, (y2 - y1) // 3))
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.polygon(plaque_points(x1 + 8, y1 + 9, x2 + 8, y2 + 9, notch), fill=(0, 0, 0, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    base.alpha_composite(shadow)

    draw = ImageDraw.Draw(base)
    points = plaque_points(x1, y1, x2, y2, notch)
    draw.polygon(points, fill=fill, outline=outline)
    draw.line(points + [points[0]], fill=outline, width=4, joint="curve")
    inset = 13
    inner = plaque_points(x1 + inset, y1 + inset, x2 - inset, y2 - inset, max(10, notch - 8))
    draw.line(inner + [inner[0]], fill=(92, 126, 165) if dark else (150, 125, 94), width=2)
    draw.line(
        plaque_points(x1 + 3, y1 + 3, x2 - 3, y2 - 3, max(12, notch - 4))
        + [plaque_points(x1 + 3, y1 + 3, x2 - 3, y2 - 3, max(12, notch - 4))[0]],
        fill=(18, 39, 65) if dark else (83, 66, 48),
        width=2,
    )

    font = load_pil_font(font_size, bold=True)
    lines = wrap_text(draw, text, font, x2 - x1 - 46)
    line_h = font_size + 9
    total_h = line_h * len(lines)
    y = y1 + (y2 - y1 - total_h) // 2 - 1
    for line in lines:
        w = text_width(draw, line, font)
        x = x1 + (x2 - x1 - w) // 2
        draw.text((x + 2, y + 2), line, font=font, fill=(0, 0, 0, 115))
        draw.text((x, y), line, font=font, fill=(246, 239, 220) if dark else (255, 246, 220))
        y += line_h


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: tuple[int, int, int] = (96, 116, 148),
    width: int = 6,
):
    x1, y1 = start
    x2, y2 = end
    draw.line((x1, y1, x2, y2), fill=color, width=width)
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 20
    left = (
        x2 - size * math.cos(angle - math.pi / 6),
        y2 - size * math.sin(angle - math.pi / 6),
    )
    right = (
        x2 - size * math.cos(angle + math.pi / 6),
        y2 - size * math.sin(angle + math.pi / 6),
    )
    draw.polygon([end, left, right], fill=color)


def draw_elbow_arrow(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[int, int]],
    color: tuple[int, int, int] = (96, 116, 148),
    width: int = 6,
):
    for a, b in zip(points, points[1:-1]):
        draw.line((a[0], a[1], b[0], b[1]), fill=color, width=width)
    draw_arrow(draw, points[-2], points[-1], color=color, width=width)


def make_parchment_background(width: int, height: int) -> Image.Image:
    rng = np.random.default_rng(42)
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    base = np.array([242, 224, 190], dtype=np.float32)
    for y in range(height):
        shade = 1.0 - 0.08 * abs(y - height / 2) / (height / 2)
        arr[y, :, :] = np.clip(base * shade, 0, 255)
    noise = rng.normal(0, 7, (height, width, 1))
    arr = np.clip(arr.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB").filter(ImageFilter.GaussianBlur(0.45)).convert("RGBA")
    overlay = Image.new("RGBA", (width, height), (255, 244, 215, 45))
    img.alpha_composite(overlay)
    draw = ImageDraw.Draw(img)
    for _ in range(160):
        x = int(rng.integers(0, width))
        y = int(rng.integers(0, height))
        r = int(rng.integers(2, 8))
        c = int(rng.integers(110, 180))
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(c, 110, 70, int(rng.integers(10, 24))))
    vignette = Image.new("L", (width, height), 0)
    vd = ImageDraw.Draw(vignette)
    vd.ellipse((-width // 5, -height // 4, width + width // 5, height + height // 3), fill=180)
    vignette = Image.eval(vignette.filter(ImageFilter.GaussianBlur(120)), lambda a: 185 - a)
    shade = Image.new("RGBA", (width, height), (92, 63, 34, 0))
    shade.putalpha(vignette)
    img.alpha_composite(shade)
    return img


def generate_route_map() -> Path:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 2400, 1500
    img = make_parchment_background(w, h)
    draw = ImageDraw.Draw(img)

    blue = (22, 54, 91)
    blue2 = (26, 61, 101)
    outline = (113, 136, 167)
    brown = (86, 66, 49)
    brown_outline = (150, 125, 94)
    arrow = (96, 116, 148)

    draw_plaque(img, (935, 80, 1465, 215), "任务\nNVDA 股价预测", blue, outline, 46)

    route_boxes = {
        "r1": (170, 370, 490, 500),
        "r2": (820, 370, 1140, 500),
        "r3": (1470, 370, 1790, 500),
    }
    draw_elbow_arrow(draw, [(1200, 215), (1200, 290), (330, 290), (330, 365)], arrow)
    draw_elbow_arrow(draw, [(1200, 215), (1200, 300), (980, 300), (980, 365)], arrow)
    draw_elbow_arrow(draw, [(1200, 215), (1200, 300), (1630, 300), (1630, 365)], arrow)

    draw_plaque(img, route_boxes["r1"], "路线一\n数据准备", blue, outline, 35)
    draw_plaque(img, route_boxes["r2"], "路线二\n建模模拟", blue, outline, 35)
    draw_plaque(img, route_boxes["r3"], "路线三\n审查交付", blue, outline, 35)

    columns = [
        {
            "x": 330,
            "route": route_boxes["r1"],
            "agents": [
                ((145, 650, 515, 770), "数据获取agent"),
                ((145, 850, 515, 970), "数据清洗agent"),
                ((110, 1050, 550, 1170), "基础股价可视化agent"),
            ],
            "out": ((130, 1270, 530, 1390), "输出\nraw / clean / 走势"),
        },
        {
            "x": 980,
            "route": route_boxes["r2"],
            "agents": [
                ((760, 650, 1200, 770), "收益率分析agent"),
                ((790, 850, 1170, 970), "GBM建模agent"),
                ((720, 1050, 1240, 1170), "蒙特卡洛风险分析agent"),
            ],
            "out": ((755, 1270, 1205, 1390), "输出\n参数 / 路径 / VaR"),
        },
        {
            "x": 1630,
            "route": route_boxes["r3"],
            "agents": [
                ((1400, 650, 1860, 770), "可视化汇总agent"),
                ((1430, 850, 1830, 970), "代码检查agent"),
                ((1375, 1050, 1885, 1170), "报告写作agent+skills"),
            ],
            "out": ((1390, 1270, 1870, 1390), "输出\nmd / docx / pdf / html"),
        },
    ]

    for col in columns:
        rx1, ry1, rx2, ry2 = col["route"]
        first = col["agents"][0][0]
        draw_arrow(draw, ((rx1 + rx2) // 2, ry2 + 6), ((first[0] + first[2]) // 2, first[1] - 12), arrow)
        for box, label in col["agents"]:
            draw_plaque(img, box, label, blue2, outline, 33)
        for idx in range(len(col["agents"]) - 1):
            prev_box = col["agents"][idx][0]
            next_box = col["agents"][idx + 1][0]
            draw_arrow(
                draw,
                ((prev_box[0] + prev_box[2]) // 2, prev_box[3] + 6),
                ((next_box[0] + next_box[2]) // 2, next_box[1] - 12),
                arrow,
            )
        last_box = col["agents"][-1][0]
        out_box, out_label = col["out"]
        draw_arrow(draw, ((last_box[0] + last_box[2]) // 2, last_box[3] + 6), ((out_box[0] + out_box[2]) // 2, out_box[1] - 12), arrow)
        draw_plaque(img, out_box, out_label, blue, outline, 32)

    skill_box = (1990, 750, 2265, 945)
    draw_plaque(img, skill_box, "LangGPT\n提示词优化", brown, brown_outline, 41, dark=False)
    draw_arrow(draw, (1990, 845), (1885, 1105), arrow)
    draw_arrow(draw, (1990, 845), (1860, 710), arrow)

    footer_font = load_pil_font(34, bold=True)
    small_font = load_pil_font(26)
    footer = "项目级skill：蒙特卡洛模拟"
    sub = "换标的复用：改 config/params.py + profile.py，一键复跑"
    panel = (660, 1400, 1740, 1472)
    draw.rounded_rectangle(panel, radius=20, fill=(255, 248, 225, 210), outline=(186, 137, 69), width=2)
    fw = text_width(draw, footer, footer_font)
    sw = text_width(draw, sub, small_font)
    draw.text((1200 - fw // 2, 1410), footer, font=footer_font, fill=(52, 64, 84))
    draw.text((1200 - sw // 2, 1445), sub, font=small_font, fill=(84, 99, 120))

    img = img.convert("RGB")
    img.save(ROUTE_IMAGE_PATH, quality=95)
    return ROUTE_IMAGE_PATH


def load_metrics() -> dict[str, float]:
    data_dir = ROOT / "artifacts" / "data"
    params_path = data_dir / "gbm_params.json"
    stats_path = data_dir / "return_stats.json"
    import json

    params = json.loads(params_path.read_text(encoding="utf-8")) if params_path.exists() else {}
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}
    npz_path = data_dir / "mc_results.npz"
    result: dict[str, float] = {}
    result.update({f"params_{k}": float(v) for k, v in params.items() if isinstance(v, (int, float))})
    result.update({f"stats_{k}": float(v) for k, v in stats.items() if isinstance(v, (int, float))})
    if npz_path.exists():
        npz = np.load(npz_path)
        final = npz["final_prices"]
        s0 = float(npz["S0"])
        result.update(
            {
                "S0": s0,
                "mean": float(npz["mean"]),
                "median": float(npz["median"]),
                "std": float(npz["std"]),
                "p5": float(npz["p5"]),
                "p25": float(npz["p25"]),
                "p75": float(npz["p75"]),
                "p95": float(npz["p95"]),
                "skewness": float(npz["skewness"]),
                "prob_loss": float(np.mean(final < s0) * 100),
                "prob_12": float(np.mean(final > s0 * 1.2) * 100),
                "prob_15": float(np.mean(final > s0 * 1.5) * 100),
                "prob_below_08": float(np.mean(final < s0 * 0.8) * 100),
            }
        )
    return result


def metric_cards(metrics: dict[str, float]) -> Table:
    s0 = metrics.get("S0", metrics.get("params_S0", 0))
    cards = [
        ("现价", f"${s0:,.2f}", "估值日 2026-06-08"),
        ("终值中位数", f"${metrics.get('median', 0):,.1f}", f"{(metrics.get('median', 0) / s0 - 1) * 100:+.1f}%" if s0 else ""),
        ("5%-95% 区间", f"${metrics.get('p5', 0):,.0f}-${metrics.get('p95', 0):,.0f}", "尾部跨度宽"),
        ("亏损概率", f"{metrics.get('prob_loss', 0):.1f}%", "正漂移不等于低风险"),
        ("5% VaR", f"{(metrics.get('p5', 0) / s0 - 1) * 100:+.1f}%" if s0 else "", "左尾风险"),
    ]
    row = []
    for label, value, note in cards:
        row.append(
            Paragraph(
                f'<font name="{FONT_NAME}" color="#52606D" size="7.5">{html.escape(label)}</font><br/>'
                f'<font name="{FONT_NAME_BOLD}" color="#102A43" size="14">{html.escape(value)}</font><br/>'
                f'<font name="{FONT_NAME}" color="#627D98" size="7.2">{html.escape(note)}</font>',
                STYLES["table_cell_center"],
            )
        )
    t = Table([row], colWidths=[33.2 * mm] * 5)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F7FB")),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2EC")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2EC")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def bullet_list(items: list[str]) -> ListFlowable:
    return ListFlowable(
        [ListItem(p(item, STYLES["body"]), bulletColor=colors.HexColor("#76B900")) for item in items],
        bulletType="bullet",
        leftIndent=14,
        bulletFontName=FONT_NAME,
        bulletFontSize=8,
    )


def scaled_image(path: Path, max_width: float, max_height: float) -> RLImage:
    img = Image.open(path)
    w, h = img.size
    scale = min(max_width / w, max_height / h)
    return RLImage(str(path), width=w * scale, height=h * scale)


def agent_rows() -> list[list[str]]:
    return [
        ["00", "总控编排agent", "orchestrator", "Read/Bash/Glob", "串行调度 01-09，校验数据契约，守人工审核门"],
        ["01", "数据获取agent", "data-fetch", "Read/Write/Bash", "下载 NVDA 近 2 年收盘价，失败时回退 GBM 风格模拟数据"],
        ["02", "数据清洗agent", "data-clean", "Read/Write/Bash", "执行 10 条清洗规程，输出仅 Price、升序、无时区的数据表"],
        ["03", "基础股价可视化agent", "price-viz", "Read/Write/Bash", "绘制历史收盘价走势，标注估值日最新价"],
        ["04", "收益率分析agent", "returns-analysis", "Read/Write/Bash", "计算对数收益率，拟合分布并输出年化统计"],
        ["05", "GBM建模agent", "gbm-modeling", "Read/Write/Bash", "估计 μ/σ，生成 5 条示例路径和参数文件"],
        ["06", "蒙特卡洛风险分析agent", "monte-carlo", "Read/Write/Bash", "模拟 10,000 条路径，输出扇形图、VaR 和收益率分布"],
        ["07", "可视化汇总agent", "viz-summary", "Read/Write/Bash", "把 6 张关键图拼装为 3×2 总览仪表盘"],
        ["08", "代码检查agent", "code-review", "Read/Bash/Glob/Grep", "只读审查 src/*.py，核对契约、公式和数值逻辑"],
        ["09", "报告写作agent+skills", "report-writer", "Read/Write/Bash + skills", "使用排版 skills 生成 md/docx/pdf/html 四格式报告"],
    ]


def tech_rows() -> list[list[str]]:
    return [
        ["yfinance", "真实行情下载", "01", "获取 NVDA 近 2 年日频收盘价，失败时有回退逻辑"],
        ["Pandas", "数据处理", "01-07", "清洗、索引排序、收益率计算、CSV 落盘"],
        ["NumPy", "向量化模拟", "04-06", "生成 10000×126 路径矩阵，计算分位数和终值分布"],
        ["matplotlib", "图表与公式", "03-09", "走势、分布、VaR、扇形图、总览仪表盘与公式 PNG"],
        ["scipy.stats", "统计拟合", "04/06", "偏度、峰度、正态分布拟合曲线"],
        ["Claude Code Subagents", "职责拆分", "00-09", "10 个 agent 以文件契约串联，降低上下游耦合"],
        ["Claude Code Skills", "能力封装", "09 + 项目级", "报告写作叠加排版 skills；流水线封装为蒙特卡洛模拟 skill"],
        ["LangGPT", "提示词结构化", "全部 agent", "Role/Profile/Skills/Rules/Workflow/OutputFormat 六段式重写"],
        ["数据契约", "工程治理", "全流程", "固定输入输出文件，调度前校验，缺失即停止"],
    ]


def source_code_rows() -> list[list[str]]:
    return [
        ["config/params.py", "集中管理 ticker、公司名、日期窗口、模拟规模、随机种子和路径"],
        ["config/style.py", "统一中文字体、NVIDIA 绿与深蓝配色、图表尺寸与 dpi"],
        ["01_data_fetch.py", "行情下载与失败回退"],
        ["02_data_clean.py", "数据清洗与清洗报告"],
        ["03_price_viz.py", "历史股价折线图"],
        ["04_returns_analysis.py", "收益率、统计摘要与分布图"],
        ["05_gbm_modeling.py", "GBM 参数估计与示例路径"],
        ["06_monte_carlo.py", "主模拟与扇形图"],
        ["06b_var_analysis.py", "5% VaR 左尾风险图"],
        ["06c_return_dist.py", "6 个月收益率分布图"],
        ["07_viz_summary.py", "6 图总览仪表盘"],
        ["09_report_writer.py", "出版级报告生成引擎"],
    ]


def build_story(route_img: Path, metrics: dict[str, float]) -> list:
    story = []
    story.append(Spacer(1, 28 * mm))
    story.append(p("英伟达（NVDA）股价预测多 Agent 系统", STYLES["cover_title"]))
    story.append(p("技术路线分析汇报总结", STYLES["cover_subtitle"]))
    story.append(Spacer(1, 6 * mm))
    story.append(metric_cards(metrics))
    story.append(Spacer(1, 11 * mm))
    meta = (
        "项目：基于几何布朗运动（GBM）+ 蒙特卡洛模拟的 NVDA 未来 6 个月股价概率预测<br/>"
        "架构：10 个职责单一的 Claude Code subagent 串行编排，第 9 环叠加排版 skills<br/>"
        "估值日：2026-06-08　|　预测期：6 个月（126 交易日）　|　模拟规模：10,000 条路径<br/>"
        "汇报日期：2026-06-10"
    )
    meta_box = Table([[Paragraph(meta, STYLES["callout"])]], colWidths=[166 * mm])
    meta_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFFFFF")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#BCCCDC")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(meta_box)
    story.append(Spacer(1, 18 * mm))
    story.append(
        p(
            "说明：本 PDF 根据《技术路线分析汇报总结.md》整理排版；投资结论均为模型在给定假设下的概率分布，不构成任何买卖建议。",
            STYLES["caption"],
        )
    )
    story.append(PageBreak())

    add_section_title(story, "执行摘要", "一")
    story.append(
        p(
            "本项目把“数据获取 - 清洗 - 可视化 - 收益率分析 - GBM 参数估计 - 蒙特卡洛模拟 - 风险分布 - 汇总仪表盘 - 出版级报告”拆解为 10 个职责单一的 agent，由总控编排agent按固定顺序串行调度，并通过数据契约把每一步的输入输出锁定下来。",
            STYLES["body"],
        )
    )
    story.append(
        p(
            "工程上，00-08 负责数据、模型、图表和代码审查；09 报告写作agent+skills负责把所有产物汇编为 md/docx/pdf/html 四格式报告。整条流水线进一步封装为项目级 skill“蒙特卡洛模拟”，换标的时只需调整参数与公司画像即可复跑。",
            STYLES["body"],
        )
    )
    story.append(metric_cards(metrics))
    story.append(Spacer(1, 4 * mm))
    story.append(
        callout(
            "核心判断：模型给出的是概率分布而不是目标价。中位数上行与 41.3% 的亏损概率同时存在，说明 NVDA 的正漂移叙事仍被高波动和肥尾风险显著稀释。"
        )
    )
    add_h2(story, "关键结论")
    story.append(
        bullet_list(
            [
                "中枢情形：终值中位数约 **$225（+7.9%）**，均值约 **$238（+13.9%）**，均值被右尾上涨路径抬高。",
                "不确定性：5%-95% 区间约 **$128-$388**，跨度接近 $260，源于 48.3% 的年化波动。",
                "盈亏接近五五开：尽管漂移为正，6 个月内亏损概率仍约 **41.3%**。",
                "下行风险：5% VaR 对应约 **-38.9%** 回撤；涨破 1.2× 概率约 37.9%，1.5× 约 16.4%。",
                "最大局限：GBM 假设恒定波动、连续路径和对数正态收益；真实 NVDA 日收益存在肥尾和负偏，模型可能低估左尾。",
            ]
        )
    )
    story.append(NextPageTemplate("landscape"))
    story.append(PageBreak())
    add_section_title(story, "多 Agent 技术路线图", "二")
    story.append(scaled_image(route_img, 254 * mm, 158 * mm))
    story.append(p("图 1  多 Agent 技术路线图：数据准备、建模模拟、审查交付三条路线串行衔接。", STYLES["caption"]))
    story.append(NextPageTemplate("portrait"))
    story.append(PageBreak())

    add_section_title(story, "Agent + Skills 一览", "三")
    story.append(
        p(
            "本项目的关键治理点是“职责单一 + 文件契约 + 审核门”。除 09 报告写作agent+skills外，其余 agent 均只完成各自业务边界内的产物，避免跨环节改写。",
            STYLES["body"],
        )
    )
    story.append(
        make_table(
            ["#", "中文标注", "英文代号", "工具/能力", "核心职责"],
            agent_rows(),
            [10 * mm, 30 * mm, 25 * mm, 31 * mm, 70 * mm],
            center_cols={0, 2},
            font_size_delta=-0.2,
        )
    )
    story.append(Spacer(1, 4 * mm))
    story.append(
        p(
            "唯一直接叠加 skills 的是 09 报告写作agent+skills；此外，整条 01-09 流水线被封装为项目级 skill“蒙特卡洛模拟”，用于换标的复用。",
            STYLES["small"],
        )
    )
    story.append(PageBreak())

    add_section_title(story, "工具与技术栈", "四")
    story.append(
        p(
            "技术栈分为三类：数据科学库负责数值计算与图表，工程工具负责排版与版本治理，AI 编排方法负责 agent 职责拆分、提示词结构化和数据契约约束。",
            STYLES["body"],
        )
    )
    story.append(
        make_table(
            ["工具/方法", "定位", "环节", "用途"],
            tech_rows(),
            [31 * mm, 27 * mm, 22 * mm, 86 * mm],
            center_cols={2},
            font_size_delta=-0.1,
        )
    )
    add_h2(story, "技术方法论")
    story.append(
        bullet_list(
            [
                "**GBM**：以 `S(t+1)=S(t)*exp[(mu_d-0.5*sigma_d^2)+sigma_d*Z]` 离散步进，保证价格非负并保持数值稳定。",
                "**蒙特卡洛模拟**：一次性向量化生成 10,000 条 × 126 天路径，统计终值分布、分位数、VaR 与盈亏概率。",
                "**风险量化**：通过 5% VaR 左尾、6 个月收益率分布、盈亏概率和敏感性压力测试刻画风险。",
                "**四镜头批判框架**：尾部风险、基本面估值、概率与周期、认知偏差审计共同约束结论表述。",
            ]
        )
    )
    story.append(PageBreak())

    add_section_title(story, "关键图表总览", "五")
    summary_img = ROOT / "artifacts" / "figures" / "summary_dashboard.png"
    if summary_img.exists():
        story.append(scaled_image(summary_img, 166 * mm, 134 * mm))
        story.append(p("图 2  NVDA 蒙特卡洛-GBM 预测总览：价格走势、收益率、路径、VaR 与收益分布。", STYLES["caption"]))
    else:
        story.append(callout("未找到 artifacts/figures/summary_dashboard.png，因此本页仅保留文字摘要。"))
    story.append(
        p(
            "图表链路由 03-07 逐环生成：基础走势用于建立价格背景，收益率分布用于估计 μ/σ，GBM 示例路径展示随机过程形态，蒙特卡洛图表进一步呈现不确定性带、左尾风险和盈亏概率。",
            STYLES["body"],
        )
    )
    story.append(PageBreak())

    add_section_title(story, "各 Agent 优化要点与产出", "六")
    detail_rows = [
        ["总控编排agent", "零容忍跳步；调度前校验上游产物；每环完成后等待审核。", "调度日志与逐环审核汇报"],
        ["数据获取agent", "真实行情优先，失败回退 GBM 风格模拟；打印数据来源与 tail 预览。", "raw.csv、01_data_fetch.py"],
        ["数据清洗agent", "锁定 10 条清洗规程；仅留 Price，去缺失/异常/重复/时区。", "clean.csv、清洗报告、02_data_clean.py"],
        ["基础股价可视化agent", "深蓝加粗折线，美元纵轴，标注最新价 $208.64。", "01_price_trend.png、03_price_viz.py"],
        ["收益率分析agent", "计算对数收益率，拟合正态分布，输出偏度/峰度/年化统计。", "log_returns.csv、return_stats.json、02_returns.png"],
        ["GBM建模agent", "固定 252 年化、126 交易日、随机因子 Z~N(0,1) 说明。", "gbm_params.json、03_gbm_paths.png"],
        ["蒙特卡洛风险分析agent", "10,000 条路径；扇形图、5% VaR、收益率分布三图拆分复用。", "mc_results.npz、04/05/06_*.png"],
        ["可视化汇总agent", "只读已渲染图，3×2 拼装，不重算业务数据。", "summary_dashboard.png"],
        ["代码检查agent", "只读审查；核对契约、年化系数、VaR 分位数、对数收益率公式。", "code_review.md，结论 DONE_WITH_CONCERNS"],
        ["报告写作agent+skills", "结构化金融叙述；排版 skills 生成多格式报告，强化风险提示。", "NVDA_report.md/docx/pdf/html"],
    ]
    story.append(
        make_table(
            ["Agent", "优化要点", "实际产出"],
            detail_rows,
            [38 * mm, 76 * mm, 52 * mm],
            font_size_delta=-0.1,
        )
    )
    story.append(PageBreak())

    add_section_title(story, "结论与风险提示", "七")
    story.append(
        p(
            f"在给定参数下，NVDA 6 个月模拟终值中位数约 ${metrics.get('median', 0):,.1f}，均值约 ${metrics.get('mean', 0):,.1f}，5%-95% 区间约 ${metrics.get('p5', 0):,.1f}-${metrics.get('p95', 0):,.1f}。由于分布右偏，均值不能被直接理解为“典型目标价”；中位数更接近普通路径，左尾风险则必须单独审视。",
            STYLES["body"],
        )
    )
    story.append(
        p(
            "漂移 μ 的正向估计主要来自近两年强势行情，这会带来锚定风险；波动率 σ 在 GBM 中被设为常数，但真实市场在财报、政策、估值切换和行业拥挤交易中可能快速上升。因此，模型的主要价值不是给出确定价格，而是把“上行空间、亏损概率、左尾幅度”同时放在一张概率地图上。",
            STYLES["body"],
        )
    )
    story.append(
        callout(
            "风险提示：本报告基于历史参数和简化模型，仅用于统计建模与学习展示，不构成任何个性化投资建议、买入或卖出指令。真实市场可能出现跳跃、流动性冲击和参数 regime shift，实际损失可能超过模型 5% 分位所示范围。"
        )
    )
    add_h2(story, "源码附录说明")
    story.append(
        p(
            "源 Markdown 第六部分包含完整 Python 源码。为保持 PDF 工整，本版仅列出文件清单与职责；完整代码仍保留在原始 Markdown 与项目 `src/` 目录中。",
            STYLES["body"],
        )
    )
    story.append(
        make_table(
            ["文件", "职责"],
            source_code_rows(),
            [48 * mm, 118 * mm],
            font_size_delta=-0.2,
        )
    )

    return story


def build_pdf() -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    route_img = generate_route_map()
    metrics = load_metrics()
    doc = BaseDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title="NVDA多Agent技术路线分析汇报",
        author="Codex",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    l_width, l_height = LANDSCAPE_A4
    landscape_frame = Frame(14 * mm, 12 * mm, l_width - 28 * mm, l_height - 24 * mm, id="landscape")
    doc.addPageTemplates(
        [
            PageTemplate(id="portrait", frames=[frame], onPage=draw_page_background),
            PageTemplate(id="landscape", frames=[landscape_frame], onPage=draw_landscape_background),
        ]
    )
    story = build_story(route_img, metrics)
    doc.build(story)
    return PDF_PATH


def render_preview(pdf_path: Path) -> list[Path]:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    import fitz

    out_paths: list[Path] = []
    doc = fitz.open(str(pdf_path))
    for idx, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False)
        out = PREVIEW_DIR / f"NVDA多Agent技术路线分析汇报_page_{idx:02d}.png"
        pix.save(str(out))
        out_paths.append(out)
    return out_paths


def main():
    pdf_path = build_pdf()
    previews = render_preview(pdf_path)
    print(f"PDF: {pdf_path}")
    print(f"Route image: {ROUTE_IMAGE_PATH}")
    print(f"Preview pages: {len(previews)}")
    for pth in previews[:3]:
        print(f"Preview: {pth}")


if __name__ == "__main__":
    main()
