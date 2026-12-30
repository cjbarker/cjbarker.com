#!/usr/bin/env python3
"""Check that two renders of the scene (e.g. day and night) line up.

Lighting differs between the images, so this compares their edge maps (walls, window frame,
furniture outlines) and searches for the shift that best aligns them. Day and night share one
mask, one set of hotspots and one set of drum pads/guitar strings, so they must match closely.

Exit code 0 = aligned (best shift within --tolerance px at full 3840x2160 size), 1 = offset.

Example:
  python3 tools/art/check_alignment.py design/art/source/day.png design/art/source/night.png
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_layers import WIDTH, fit  # noqa: E402

SCALE = 8  # compare at 1/8 size (480x270)
SEARCH = 6  # +/- px at 1/8 size = +/- 48 px full size


def edges(src) -> Image.Image:
    """Edge map at 1/SCALE size; src is a path or an already-fitted RGB image."""
    img = src if isinstance(src, Image.Image) else fit(Image.open(src).convert("RGB"), Image.LANCZOS)
    small = img.resize((img.width // SCALE, img.height // SCALE), Image.LANCZOS).convert("L")
    small = ImageOps.autocontrast(small, cutoff=2)  # night is darker; normalize before edges
    return small.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1))


def score(a: Image.Image, b: Image.Image, dx: int, dy: int) -> float:
    shifted = ImageChops.offset(b, dx, dy)
    m = SEARCH + 1  # ignore the wrapped border
    box = (m, m, a.width - m, a.height - m)
    return ImageStat.Stat(ImageChops.multiply(a.crop(box), shifted.crop(box))).mean[0]


def best_shift(reference, other) -> tuple:
    """Full-size (dx, dy) to apply to `other` so it lines up with `reference`."""
    a, b = edges(reference), edges(other)
    _, dx, dy = max((score(a, b, dx, dy), dx, dy) for dx in range(-SEARCH, SEARCH + 1) for dy in range(-SEARCH, SEARCH + 1))
    return dx * SCALE, dy * SCALE


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference", type=Path, help="e.g. day.png")
    ap.add_argument("other", type=Path, help="e.g. night.png")
    ap.add_argument("--tolerance", type=int, default=16, help="allowed offset in full-size px (default 16)")
    args = ap.parse_args()

    fx, fy = best_shift(args.reference, args.other)
    aligned = abs(fx) <= args.tolerance and abs(fy) <= args.tolerance
    if aligned:
        print(f"aligned: {args.other.name} matches {args.reference.name} (offset {fx:+d},{fy:+d} px)")
        return 0
    print(
        f"OFFSET: {args.other.name} is shifted about {-fx:+d},{-fy:+d} px from {args.reference.name} at {WIDTH}px wide.\n"
        f"  Regenerate it as an edit of the final {args.reference.name} (see design/art-prompts.md), so the\n"
        "  shared mask, hotspots and pads still fit.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
