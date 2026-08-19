from __future__ import annotations

import argparse
from pathlib import Path

from .engine import ReplaceOptions, replace_text
from .types import Box


def _region(value: str) -> Box:
    try:
        left, top, width, height = (int(part.strip()) for part in value.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Region must be x,y,width,height") from exc
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError("Region width and height must be positive")
    return Box(left, top, left + width - 1, top + height - 1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="image-text-replace",
        description="Replace text in a raster image while matching local font and layout.",
    )
    parser.add_argument("--input", "-i", required=True, type=Path, help="Input image path")
    parser.add_argument("--find", "-f", required=True, help="Original text to locate")
    parser.add_argument("--replace", "-r", required=True, help="Replacement text")
    parser.add_argument("--output", "-o", type=Path, help="Output path; defaults to *_replaced.png")
    parser.add_argument(
        "--region",
        type=_region,
        help="Manual fallback region as x,y,width,height; skips OCR",
    )
    parser.add_argument(
        "--occurrence",
        type=int,
        default=1,
        help="Which matching OCR occurrence to replace, starting at 1",
    )
    parser.add_argument("--padding", type=int, default=3, help="Background restoration padding in pixels")
    parser.add_argument("--font", type=Path, help="Optional font file to include in font matching")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        result = replace_text(
            args.input,
            args.find,
            args.replace,
            args.output,
            ReplaceOptions(
                region=args.region,
                occurrence=args.occurrence,
                padding=args.padding,
                font_path=str(args.font) if args.font else None,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}")
        return 2

    print(f"Saved: {result.output_path}")
    print(f"Text: {result.old_text!r} -> {result.new_text!r}")
    print(f"Box: {result.box.left},{result.box.top},{result.box.width},{result.box.height}")
    print(f"Font: {Path(result.font_path).name} {result.font_size}px (score={result.font_score:.3f})")
    if result.ocr_confidence is not None:
        print(f"OCR confidence: {result.ocr_confidence:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
