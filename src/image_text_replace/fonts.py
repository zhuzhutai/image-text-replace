from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .types import Box, FontMatch

_COMMON_FONT_NAMES = (
    # 微软雅黑 (不同字重)
    "msyhl.ttc",   # 微软雅黑 Light
    "msyh.ttc",    # 微软雅黑 Regular
    "msyhbd.ttc",  # 微软雅黑 Bold
    # 等线 (不同字重)
    "Dengl.ttf",   # 等线 Light
    "Deng.ttf",    # 等线 Regular
    "Dengb.ttf",   # 等线 Bold
    # 微软正黑 (不同字重)
    "msjhl.ttc",   # 微软正黑 Light
    "msjh.ttc",    # 微软正黑 Regular
    "msjhbd.ttc",  # 微软正黑 Bold
    # 思源黑体/宋体 (可变字体)
    "NotoSansSC-VF.ttf",   # 思源黑体
    "NotoSerifSC-VF.ttf",  # 思源宋体
    "Source Han Serif SC Heavy (TrueType).ttf",  # 思源宋体 Heavy
    # 经典中文字体
    "simhei.ttf",   # 黑体
    "simsun.ttc",   # 宋体
    "simsunb.ttf",  # 宋体 Bold
    "simfang.ttf",  # 仿宋
    "simkai.ttf",   # 楷体
    # 英文字体 (备选)
    "arial.ttf",
    "arialbd.ttf",
    "tahoma.ttf",
    "calibri.ttf",
    "calibrib.ttf",
    "DejaVuSans.ttf",
    "DejaVuSans-Bold.ttf",
)


def discover_fonts(extra: Iterable[str] = ()) -> list[str]:
    roots = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".fonts",
    ]
    candidates: list[str] = []
    for root in roots:
        if not root.exists():
            continue
        for name in _COMMON_FONT_NAMES:
            candidates.extend(str(path) for path in root.rglob(name) if path.is_file())
    for path in extra:
        if Path(path).exists():
            candidates.append(str(Path(path)))
    return list(dict.fromkeys(candidates))


def _luma(rgb: tuple[int, int, int]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def estimate_style(image: Image.Image, box: Box) -> tuple[Box, tuple[int, int, int], list[list[bool]]]:
    """Find tight dark/light foreground pixels inside an OCR rectangle."""

    rgb = image.convert("RGB")
    border: list[tuple[int, int, int]] = []
    for y in range(max(0, box.top - 2), min(rgb.height, box.bottom + 3)):
        for x in range(max(0, box.left - 2), min(rgb.width, box.right + 3)):
            if box.left <= x <= box.right and box.top <= y <= box.bottom:
                continue
            border.append(rgb.getpixel((x, y)))
    background = tuple(
        sorted(channel)[len(channel) // 2]
        for channel in zip(*border or [(255, 255, 255)])
    )
    background_luma = _luma(background)

    dark_mask: list[list[bool]] = []
    light_mask: list[list[bool]] = []
    dark_count = 0
    light_count = 0
    for y in range(box.top, box.bottom + 1):
        dark_row: list[bool] = []
        light_row: list[bool] = []
        for x in range(box.left, box.right + 1):
            pixel = rgb.getpixel((x, y))
            delta = _luma(pixel) - background_luma
            dark = delta < -22
            light = delta > 22
            dark_row.append(dark)
            light_row.append(light)
            if dark:
                dark_count += 1
            if light:
                light_count += 1
        dark_mask.append(dark_row)
        light_mask.append(light_row)

    # Prefer the polarity that produces a compact text region.
    raw_mask = light_mask if light_count > dark_count else dark_mask

    points = [
        (x, y)
        for y, row in enumerate(raw_mask, start=box.top)
        for x, present in enumerate(row, start=box.left)
        if present
    ]
    if not points:
        return box, (0, 0, 0), raw_mask

    tight = Box(
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    )
    foreground_pixels = [
        rgb.getpixel((x, y))
        for x, y in points
    ]

    # 改进：排除边缘抗锯齿像素，只取"核心"像素来计算颜色
    # 核心像素 = 不与背景相邻的前景像素
    core_pixels = []
    h, w = len(raw_mask), len(raw_mask[0]) if raw_mask else 0
    for y_idx, row in enumerate(raw_mask):
        for x_idx, is_foreground in enumerate(row):
            if not is_foreground:
                continue
            # 检查四邻域是否都是前景（核心像素）
            is_core = True
            for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                ny, nx = y_idx + dy, x_idx + dx
                if ny < 0 or ny >= h or nx < 0 or nx >= w or not raw_mask[ny][nx]:
                    is_core = False
                    break
            if is_core:
                abs_y = box.top + y_idx
                abs_x = box.left + x_idx
                core_pixels.append(rgb.getpixel((abs_x, abs_y)))

    # 优先使用核心像素，如果太少则回退到全部前景像素
    source_pixels = core_pixels if len(core_pixels) >= 5 else foreground_pixels
    if not source_pixels:
        return tight, (0, 0, 0), raw_mask

    # 改进2: 使用众数（最常见的颜色）代替中位数
    # 先量化颜色到 8 级（每通道），然后找最常见的量化颜色对应的原始颜色
    from collections import Counter
    def _quantize(pixel, levels=8):
        step = 256 // levels
        return tuple((c // step) * step + step // 2 for c in pixel)

    quantized = [_quantize(p) for p in source_pixels]
    most_common_quant = Counter(quantized).most_common(1)[0][0]

    # 找所有匹配该量化颜色的原始像素，取它们的中位数
    matching = [p for p, q in zip(source_pixels, quantized) if q == most_common_quant]
    if len(matching) < 3:
        # 回退到简单中位数
        foreground = tuple(
            max(0, min(255, round(sorted(channel)[len(channel) // 2])))
            for channel in zip(*source_pixels)
        )
    else:
        foreground = tuple(
            max(0, min(255, round(sorted(channel)[len(channel) // 2])))
            for channel in zip(*matching)
        )

    return tight, foreground, raw_mask


def _render_mask(text: str, font_path: str, size: int, target: Box) -> list[list[bool]]:
    font = ImageFont.truetype(font_path, size)
    probe = Image.new("L", (target.width + size * 2, target.height + size * 2), 0)
    draw = ImageDraw.Draw(probe)
    bbox = draw.textbbox((0, 0), text, font=font)
    draw.text((-bbox[0] + size, -bbox[1] + size), text, font=font, fill=255)
    crop = probe.crop((size, size, size + target.width, size + target.height))
    return [
        [crop.getpixel((x, y)) > 20 for x in range(target.width)]
        for y in range(target.height)
    ]


def _mask_iou(source: list[list[bool]], candidate: list[list[bool]]) -> float:
    intersection = sum(a and b for rows_a, rows_b in zip(source, candidate) for a, b in zip(rows_a, rows_b))
    union = sum(a or b for rows_a, rows_b in zip(source, candidate) for a, b in zip(rows_a, rows_b))
    return intersection / union if union else 0.0


def _stroke_density(mask: list[list[bool]]) -> float:
    """计算笔画密度：前景像素占总像素的比例。"""
    if not mask or not mask[0]:
        return 0.0
    total = len(mask) * len(mask[0])
    filled = sum(sum(row) for row in mask)
    return filled / total if total else 0.0


def _stroke_width_estimate(mask: list[list[bool]]) -> float:
    """估算平均笔画宽度：使用水平方向的连续像素长度。"""
    if not mask:
        return 0.0
    widths = []
    for row in mask:
        run = 0
        for pixel in row:
            if pixel:
                run += 1
            else:
                if run > 0:
                    widths.append(run)
                run = 0
        if run > 0:
            widths.append(run)
    return sum(widths) / len(widths) if widths else 0.0


def _edge_similarity(source: list[list[bool]], candidate: list[list[bool]]) -> float:
    """比较边缘相似度：只看轮廓像素的匹配程度。"""
    def _get_edges(mask: list[list[bool]]) -> set:
        edges = set()
        h, w = len(mask), len(mask[0]) if mask else 0
        for y in range(h):
            for x in range(w):
                if not mask[y][x]:
                    continue
                # 检查是否是边缘像素（相邻有空白）
                is_edge = False
                for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    ny, nx = y + dy, x + dx
                    if ny < 0 or ny >= h or nx < 0 or nx >= w or not mask[ny][nx]:
                        is_edge = True
                        break
                if is_edge:
                    edges.add((y, x))
        return edges

    src_edges = _get_edges(source)
    cand_edges = _get_edges(candidate)
    if not src_edges or not cand_edges:
        return 0.0
    intersection = len(src_edges & cand_edges)
    union = len(src_edges | cand_edges)
    return intersection / union if union else 0.0


def _combined_score(
    source_mask: list[list[bool]],
    candidate_mask: list[list[bool]],
) -> float:
    """综合评分：结合 IoU、边缘相似度、笔画密度差异。"""
    iou = _mask_iou(source_mask, candidate_mask)
    edge = _edge_similarity(source_mask, candidate_mask)
    src_density = _stroke_density(source_mask)
    cand_density = _stroke_density(candidate_mask)
    # 密度差异越小越好 (1 - 差异)
    density_score = max(0.0, 1.0 - abs(src_density - cand_density) * 3)
    # 加权组合：IoU 占 50%，边缘占 30%，密度占 20%
    return iou * 0.5 + edge * 0.3 + density_score * 0.2


def match_font(
    image: Image.Image,
    old_text: str,
    box: Box,
    extra_fonts: Iterable[str] = (),
) -> FontMatch:
    tight_box, foreground, full_source_mask = estimate_style(image, box)
    x_offset = tight_box.left - box.left
    y_offset = tight_box.top - box.top
    source_mask = [
        row[x_offset : x_offset + tight_box.width]
        for row in full_source_mask[y_offset : y_offset + tight_box.height]
    ]
    if not any(any(row) for row in source_mask):
        raise ValueError("Could not identify foreground pixels in the detected text region.")

    candidate_sizes = range(max(8, int(tight_box.height * 0.7)), max(10, int(tight_box.height * 1.8)) + 1)
    best: FontMatch | None = None
    for path in discover_fonts(extra_fonts):
        for size in candidate_sizes:
            try:
                candidate = _render_mask(old_text, path, size, tight_box)
            except (OSError, ValueError):
                continue
            # 使用综合评分而非简单的 IoU
            score = _combined_score(source_mask, candidate)
            if best is None or score > best.score:
                best = FontMatch(path, size, score, foreground)
    if best is None:
        raise RuntimeError("No usable system font was found. Pass --font PATH explicitly.")
    return best


def render_replacement(
    image: Image.Image,
    text: str,
    target_box: Box,
    font_match: FontMatch,
) -> None:
    draw = ImageDraw.Draw(image)
    size = font_match.size
    font = ImageFont.truetype(font_match.path, size)
    bbox = draw.textbbox((0, 0), text, font=font)
    rendered_width = bbox[2] - bbox[0]
    rendered_height = bbox[3] - bbox[1]
    # Keep longer replacement strings inside the original text footprint.
    while size > 6 and (rendered_width > target_box.width or rendered_height > target_box.height):
        size -= 1
        font = ImageFont.truetype(font_match.path, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        rendered_width = bbox[2] - bbox[0]
        rendered_height = bbox[3] - bbox[1]
    x = round(target_box.left + (target_box.width - rendered_width) / 2 - bbox[0])
    y = round(target_box.top + (target_box.height - rendered_height) / 2 - bbox[1])
    draw.text((x, y), text, font=font, fill=font_match.foreground)
