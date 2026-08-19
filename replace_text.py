"""Convenience launcher that works before the package is installed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from image_text_replace.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
