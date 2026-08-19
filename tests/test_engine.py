from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from image_text_replace import ReplaceOptions, replace_text
from image_text_replace.fonts import discover_fonts
from image_text_replace.types import Box


def test_manual_region_replaces_text_and_keeps_unrelated_pixels(tmp_path: Path) -> None:
    source_path = tmp_path / "source.png"
    output_path = tmp_path / "output.png"
    image = Image.new("RGB", (260, 100), (245, 250, 246))
    draw = ImageDraw.Draw(image)
    font_path = next(iter(discover_fonts()), None)
    assert font_path is not None
    font = ImageFont.truetype(font_path, 24)
    draw.text((80, 30), "OLD", font=font, fill=(0, 0, 0))
    image.save(source_path)

    result = replace_text(
        source_path,
        "OLD",
        "NEW",
        output_path,
        ReplaceOptions(region=Box(78, 25, 135, 58), padding=2, font_path=font_path),
    )

    assert result.output_path == str(output_path)
    assert output_path.exists()
    edited = Image.open(output_path).convert("RGB")
    original = Image.open(source_path).convert("RGB")
    assert edited.getpixel((10, 10)) == original.getpixel((10, 10))
    assert edited.getpixel((220, 80)) == original.getpixel((220, 80))
