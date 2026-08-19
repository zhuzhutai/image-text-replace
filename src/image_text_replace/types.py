from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Box:
    """An axis-aligned image rectangle in pixel coordinates."""

    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return max(0, self.right - self.left + 1)

    @property
    def height(self) -> int:
        return max(0, self.bottom - self.top + 1)

    @property
    def center(self) -> tuple[float, float]:
        return ((self.left + self.right) / 2, (self.top + self.bottom) / 2)

    def expand(self, padding: int, width: int, height: int) -> Box:
        return Box(
            max(0, self.left - padding),
            max(0, self.top - padding),
            min(width - 1, self.right + padding),
            min(height - 1, self.bottom + padding),
        )

    def clamp(self, width: int, height: int) -> Box:
        return Box(
            max(0, min(width - 1, self.left)),
            max(0, min(height - 1, self.top)),
            max(0, min(width - 1, self.right)),
            max(0, min(height - 1, self.bottom)),
        )


@dataclass(frozen=True, slots=True)
class OcrMatch:
    text: str
    box: Box
    confidence: float


@dataclass(frozen=True, slots=True)
class FontMatch:
    path: str
    size: int
    score: float
    foreground: tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class ReplaceResult:
    input_path: str
    output_path: str
    old_text: str
    new_text: str
    box: Box
    ocr_confidence: float | None
    font_path: str
    font_size: int
    font_score: float
    background_method: str
