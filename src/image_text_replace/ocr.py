from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from PIL import Image

from .types import Box, OcrMatch


class OcrUnavailableError(RuntimeError):
    """Raised when automatic OCR was requested but no OCR backend is installed."""


def _normalise_text(value: str) -> str:
    return "".join(value.split()).casefold()


def _box_from_polygon(polygon: Any, image: Image.Image) -> Box:
    points = [(float(point[0]), float(point[1])) for point in polygon]
    return Box(
        max(0, int(min(point[0] for point in points))),
        max(0, int(min(point[1] for point in points))),
        min(image.width - 1, int(max(point[0] for point in points))),
        min(image.height - 1, int(max(point[1] for point in points))),
    )


def _refine_substring_box(box: Box, detected_text: str, target: str) -> Box:
    """Approximate a substring box when OCR returned a whole line."""

    full = _normalise_text(detected_text)
    wanted = _normalise_text(target)
    start = full.find(wanted)
    if start < 0 or not full or full == wanted:
        return box
    end = start + len(wanted)
    left = box.left + round(box.width * start / len(full))
    right = box.left + round(box.width * end / len(full)) - 1
    return Box(left, box.top, max(left, right), box.bottom)


def detect_matches(image: Image.Image, target: str) -> list[OcrMatch]:
    """Detect target text using the optional RapidOCR backend."""

    try:
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as exc:
        raise OcrUnavailableError(
            "Automatic OCR requires the optional dependency. Install it with "
            "`uv sync --extra ocr` or use --region x,y,w,h."
        ) from exc

    engine = RapidOCR()
    result, _ = engine(np.asarray(image.convert("RGB")))
    if not result:
        return []

    target_normalised = _normalise_text(target)
    matches: list[OcrMatch] = []
    for item in result:
        if len(item) < 3:
            continue
        polygon, text, confidence = item[0], str(item[1]), float(item[2])
        if target_normalised not in _normalise_text(text):
            continue
        matches.append(
            OcrMatch(
                text=text,
                box=_refine_substring_box(_box_from_polygon(polygon, image), text, target),
                confidence=confidence,
            )
        )
    return matches


def choose_match(matches: Iterable[OcrMatch], occurrence: int) -> OcrMatch:
    matches_list = list(matches)
    if not matches_list:
        raise ValueError("The original text was not found by OCR.")
    if occurrence < 1 or occurrence > len(matches_list):
        raise ValueError(
            f"Occurrence {occurrence} is unavailable; OCR found {len(matches_list)} match(es)."
        )
    return matches_list[occurrence - 1]
