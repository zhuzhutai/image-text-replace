from __future__ import annotations

from statistics import median

from PIL import Image

from .types import Box


def restore_background(image: Image.Image, box: Box, padding: int = 3) -> str:
    """Erase text with a local row-wise background estimate.

    This deliberately changes only the expanded target rectangle. It works
    well for certificate cards, screenshots, paper, and smooth gradients. A
    future OpenCV backend can be selected for highly textured backgrounds.
    """

    pixels = image.load()
    expanded = box.expand(padding, image.width, image.height)
    for y in range(expanded.top, expanded.bottom + 1):
        samples = []
        left_end = max(expanded.left - 1, 0)
        right_start = min(expanded.right + 1, image.width - 1)
        for x in range(max(0, left_end - 18), left_end + 1):
            samples.append(pixels[x, y])
        for x in range(right_start, min(image.width, right_start + 19)):
            samples.append(pixels[x, y])
        if not samples:
            continue
        colour = tuple(int(median(channel)) for channel in zip(*samples))
        for x in range(expanded.left, expanded.right + 1):
            pixels[x, y] = colour
    return "row-median"
