from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .background import restore_background
from .fonts import match_font, render_replacement
from .ocr import choose_match, detect_matches
from .types import Box, ReplaceResult


@dataclass(slots=True)
class ReplaceOptions:
    """Controls automatic detection and rendering."""

    region: Box | None = None
    occurrence: int = 1
    padding: int = 3
    font_path: str | None = None
    background: str = "row-median"


def default_output_path(input_path: str | Path) -> Path:
    source = Path(input_path)
    return source.with_name(f"{source.stem}_replaced.png")


def replace_text(
    input_path: str | Path,
    old_text: str,
    new_text: str,
    output_path: str | Path | None = None,
    options: ReplaceOptions | None = None,
) -> ReplaceResult:
    """Replace one raster-image text occurrence while preserving the layout."""

    if not old_text.strip():
        raise ValueError("old_text cannot be empty or whitespace")
    if not new_text.strip():
        raise ValueError("new_text cannot be empty or whitespace")
    options = options or ReplaceOptions()

    source = Path(input_path)
    destination = Path(output_path) if output_path else default_output_path(source)
    source_image = Image.open(source)
    image = source_image.convert("RGBA" if "A" in source_image.getbands() else "RGB")

    confidence: float | None = None
    if options.region is None:
        match = choose_match(detect_matches(image, old_text), options.occurrence)
        detected_box = match.box
        confidence = match.confidence
    else:
        if (
            options.region.right < 0
            or options.region.bottom < 0
            or options.region.left >= image.width
            or options.region.top >= image.height
        ):
            raise ValueError("The selected region is outside the image bounds.")
        detected_box = options.region.clamp(image.width, image.height)

    if detected_box.right < detected_box.left or detected_box.bottom < detected_box.top:
        raise ValueError("The selected region is outside the image bounds.")

    # Tighten the OCR region to visible glyph pixels before erasing/drawing.
    from .fonts import estimate_style

    tight_box, _, _ = estimate_style(image, detected_box)
    if tight_box.width == 0 or tight_box.height == 0:
        raise ValueError("Could not determine the visible text bounds in the selected region.")

    font_match = match_font(
        image,
        old_text,
        detected_box,
        extra_fonts=[options.font_path] if options.font_path else (),
    )
    background_method = restore_background(image, tight_box, options.padding)
    render_replacement(image, new_text, tight_box, font_match)

    destination.parent.mkdir(parents=True, exist_ok=True)
    # PNG is the default so that no additional JPEG compression is introduced.
    image.save(destination, format="PNG")
    return ReplaceResult(
        input_path=str(source),
        output_path=str(destination),
        old_text=old_text,
        new_text=new_text,
        box=tight_box,
        ocr_confidence=confidence,
        font_path=font_match.path,
        font_size=font_match.size,
        font_score=font_match.score,
        background_method=background_method,
    )
