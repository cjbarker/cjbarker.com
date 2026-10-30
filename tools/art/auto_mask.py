#!/usr/bin/env python3
"""Build the color-keyed layer mask automatically, instead of painting it by hand.

How it works:
  1. Objects = where the finished scene (--master) differs from the empty room (--plate).
     The difference is blurred, thresholded, cleaned of speckles, and holes inside objects
     (e.g. a cream drum head in front of a cream wall) are filled.
  2. Each object pixel is assigned to a layer using a label map: by default the placeholder
     layout (design/art/mask-template.png). A layer may only claim pixels within --margin of
     where the label map puts it; the front-most layer wins on overlaps. Differences outside
     every layer's zone (e.g. a re-painted window) stay part of the background.
     For a tighter fit, pass --labels with a key-colored version of the finished art
     (see design/art-prompts.md, "Optional: Gemini label map").

Outputs:
  --out          mask PNG in the key colors, ready for split_layers.py
  --preview      the master with each layer tinted and outlined, for a quick visual check

Example:
  python3 tools/art/auto_mask.py --master design/art/source/day.png \\
      --plate design/art/source/day-plate.png --out design/art/source/mask.png \\
      --preview design/art/source/mask-preview.jpg
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_layers import HEIGHT, KEYS, WIDTH, fit, key_alpha  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DEFAULT_LABELS = REPO / "design/art/mask-template.png"
WORK = (WIDTH // 2, HEIGHT // 2)  # difference matte resolution
MID = (WIDTH // 4, HEIGHT // 4)  # hole-filling resolution
GRID = (WIDTH // 8, HEIGHT // 8)  # label-zone resolution (480x270)


def binary(img: Image.Image, threshold: int = 127) -> Image.Image:
    return img.point(lambda v: 255 if v > threshold else 0)


def object_matte(master: Image.Image, plate: Image.Image, threshold: int) -> Image.Image:
    """Where master and plate differ, cleaned up; at WORK resolution."""
    a = master.resize(WORK, Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.5))
    b = plate.resize(WORK, Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.5))
    r, g, bl = ImageChops.difference(a, b).split()
    diff = binary(ImageChops.lighter(ImageChops.lighter(r, g), bl), threshold)
    diff = diff.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))  # drop speckles
    diff = diff.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))  # bridge small gaps
    return diff


def fill_holes(mask: Image.Image) -> Image.Image:
    """Fill regions of `mask` not connected to the image border (at mask resolution)."""
    work = Image.new("L", (mask.width + 2, mask.height + 2), 0)
    work.paste(mask, (1, 1))
    ImageDraw.floodfill(work, (0, 0), 128)  # mark outside background
    outside = work.crop((1, 1, mask.width + 1, mask.height + 1)).point(lambda v: 255 if v == 128 else 0)
    return ImageChops.invert(outside)


def label_zones(labels: Image.Image, margin: float) -> dict:
    """Per-layer zone masks at GRID resolution; each pixel belongs to at most one layer."""
    small = labels.resize(GRID, Image.NEAREST)
    seeds = {name: key_alpha(small, color, 60) for name, color in KEYS.items()}
    rings = max(1, round(margin * GRID[0]))
    zones = {name: Image.new("L", GRID, 0) for name in KEYS}
    taken = Image.new("L", GRID, 0)
    grown = dict(seeds)
    front_to_back = list(KEYS)[::-1]
    for ring in range(rings + 1):
        for name in front_to_back:
            if ring:
                grown[name] = grown[name].filter(ImageFilter.MaxFilter(3))
            new = ImageChops.subtract(grown[name], taken)
            zones[name] = ImageChops.lighter(zones[name], new)
            taken = ImageChops.lighter(taken, new)
    return zones


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--plate", required=True, type=Path)
    ap.add_argument("--labels", type=Path, default=DEFAULT_LABELS, help="key-colored label map (default: placeholder layout)")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--preview", type=Path, help="optional JPEG/PNG preview of the layers over the master")
    ap.add_argument("--threshold", type=int, default=28, help="color difference that counts as an object, 0-255 (default 28)")
    ap.add_argument("--margin", type=float, default=0.04, help="how far a layer may extend beyond its label region, as a fraction of image width (default 0.04)")
    args = ap.parse_args()

    master = fit(Image.open(args.master).convert("RGB"), Image.LANCZOS)
    plate = fit(Image.open(args.plate).convert("RGB"), Image.LANCZOS)
    labels = fit(Image.open(args.labels).convert("RGB"), Image.NEAREST)

    matte = object_matte(master, plate, args.threshold)
    zones = label_zones(labels, args.margin)

    mask = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    preview = master.copy() if args.preview else None
    total = WIDTH * HEIGHT
    problems = 0
    for name, color in KEYS.items():
        zone = zones[name]
        layer = ImageChops.multiply(matte, zone.resize(WORK, Image.NEAREST))
        # Fill holes per layer (so separate objects can't enclose each other). Holes are found at
        # quarter resolution within the layer's bounding box, and only hole interiors are added
        # back, so outlines keep the finer matte's edges.
        mid = binary(layer.resize(MID, Image.BILINEAR), 64)
        box = mid.getbbox()
        if box:
            holes = Image.new("L", MID, 0)
            part = mid.crop(box)
            holes.paste(ImageChops.subtract(fill_holes(part), part), box[:2])
            holes = ImageChops.multiply(holes, zone.resize(MID, Image.NEAREST))
            # Grow holes slightly: the coarser scale shrinks them, which would leave a thin unfilled
            # ring. Holes are enclosed by object pixels, so growing into those is harmless.
            holes = binary(holes.resize(WORK, Image.BILINEAR), 64).filter(ImageFilter.MaxFilter(7))
            layer = ImageChops.lighter(layer, holes)
        full = binary(layer.resize((WIDTH, HEIGHT), Image.BILINEAR))
        coverage = full.histogram()[255] / total
        seed_area = key_alpha(labels, color, 60).histogram()[255] / total
        flag = ""
        if seed_area and coverage < seed_area * 0.25:
            flag = "  <- much smaller than expected; object missing or threshold too high?"
            problems += 1
        elif seed_area and coverage > seed_area * 3:
            flag = "  <- much larger than expected; plate differs a lot here, try a higher --threshold"
            problems += 1
        print(f"  {name:14} {coverage:7.2%} of frame (layout: {seed_area:6.2%}){flag}")
        mask.paste(color, (0, 0), full)
        if preview is not None:
            preview.paste(Image.blend(preview, Image.new("RGB", preview.size, color), 0.45), (0, 0), full)
            edge = ImageChops.subtract(full, full.filter(ImageFilter.MinFilter(5)))
            preview.paste(color, (0, 0), edge)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    mask.save(args.out, optimize=True)
    print(f"wrote {args.out}")
    if preview is not None:
        preview.resize((WIDTH // 2, HEIGHT // 2), Image.LANCZOS).save(args.preview, quality=85)
        print(f"wrote {args.preview}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
