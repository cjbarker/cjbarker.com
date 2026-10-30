#!/usr/bin/env python3
"""Split a finished scene illustration into parallax layers using a color-keyed mask.

Inputs (any size; they are center-cropped to 16:9 and scaled to 3840x2160):
  --master  the finished full scene (e.g. from Gemini)
  --plate   the same scene with every object removed (empty room, same lighting)
  --mask    black background with each object painted in its key color (see KEYS
            and design/art/mask-template.png); paint with a hard, non-antialiased brush

Outputs into --out:
  room-bg.png        the plate (opaque)
  <layer>.png        each object cut from the master, cropped to its bounding box
  layers.json        each layer's box in pixels and in scene units (1600x900)

Example:
  python3 tools/art/split_layers.py --master day.png --plate day-plate.png \\
      --mask mask.png --out themes/cjb-mcm/assets/scene/art/day
"""

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

WIDTH, HEIGHT = 3840, 2160
SCENE_W, SCENE_H = 1600, 900

# Mask key colors, back to front. Must match design/art-prompts.md and mask-template.png.
KEYS = {
    "shelf": (255, 0, 0),
    "guitar": (255, 255, 0),
    "credenza": (0, 255, 0),
    "record-player": (0, 0, 255),
    "prints": (255, 0, 255),
    "drums": (0, 255, 255),
    "desk": (255, 128, 0),
    "family-photo": (128, 0, 255),
    "dog": (0, 255, 128),
    "foreground": (255, 0, 128),
}


def fit(img: Image.Image, resample: int) -> Image.Image:
    """Center-crop to 16:9 and scale to the master canvas size."""
    w, h = img.size
    target = WIDTH / HEIGHT
    if abs(w / h - target) > 0.01:
        if w / h > target:
            nw = round(h * target)
            img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = round(w / target)
            img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        print(f"  note: cropped {w}x{h} to 16:9", file=sys.stderr)
    return img if img.size == (WIDTH, HEIGHT) else img.resize((WIDTH, HEIGHT), resample)


def key_alpha(mask: Image.Image, color: tuple, tolerance: int) -> Image.Image:
    """255 where the mask is within `tolerance` of `color` on every channel, else 0."""
    diff = ImageChops.difference(mask, Image.new("RGB", mask.size, color))
    r, g, b = diff.split()
    worst = ImageChops.lighter(ImageChops.lighter(r, g), b)
    return worst.point(lambda v: 255 if v <= tolerance else 0)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--plate", required=True, type=Path)
    ap.add_argument("--mask", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--tolerance", type=int, default=60, help="per-channel color tolerance for mask keys (default 60)")
    ap.add_argument("--feather", type=float, default=1.5, help="edge softening radius in px (default 1.5, 0 = hard)")
    args = ap.parse_args()

    master = fit(Image.open(args.master).convert("RGB"), Image.LANCZOS)
    plate = fit(Image.open(args.plate).convert("RGB"), Image.LANCZOS)
    mask = fit(Image.open(args.mask).convert("RGB"), Image.NEAREST)

    args.out.mkdir(parents=True, exist_ok=True)
    plate.save(args.out / "room-bg.png", optimize=True)

    sx, sy = SCENE_W / WIDTH, SCENE_H / HEIGHT
    report = {"canvas": [WIDTH, HEIGHT], "scene": [SCENE_W, SCENE_H], "layers": {}}
    claimed = Image.new("L", mask.size, 0)
    problems = 0

    for name, color in KEYS.items():
        hard = key_alpha(mask, color, args.tolerance)
        claimed = ImageChops.lighter(claimed, hard)
        box = hard.getbbox()
        if not box:
            print(f"  warning: no pixels for '{name}' (key {color}); layer skipped", file=sys.stderr)
            problems += 1
            continue
        alpha = hard.filter(ImageFilter.GaussianBlur(args.feather)) if args.feather > 0 else hard
        pad = int(args.feather * 3) + 1
        box = (max(0, box[0] - pad), max(0, box[1] - pad), min(WIDTH, box[2] + pad), min(HEIGHT, box[3] + pad))
        layer = master.convert("RGBA")
        layer.putalpha(alpha)
        layer.crop(box).save(args.out / f"{name}.png", optimize=True)
        x0, y0, x1, y1 = box
        report["layers"][name] = {
            "box_px": [x0, y0, x1 - x0, y1 - y0],
            "rect": [round(x0 * sx), round(y0 * sy), round((x1 - x0) * sx), round((y1 - y0) * sy)],
        }
        print(f"  {name:14} {x1 - x0:>5}x{y1 - y0:<5} at {x0},{y0}")

    # Painted pixels that match no key usually mean a wrong brush color. Ignore anti-aliased
    # fringes (within a few px of a matched layer); flag anything else.
    painted = mask.convert("L").point(lambda v: 255 if v > 24 else 0)
    near = claimed.filter(ImageFilter.MaxFilter(7))
    stray = ImageChops.subtract(painted, near).point(lambda v: 255 if v else 0)
    stray_px = stray.histogram()[255]
    if stray_px > WIDTH * HEIGHT * 0.001:
        print(f"  warning: {stray_px} painted mask pixels match no key color (check brush colors / anti-aliasing)", file=sys.stderr)
        problems += 1

    (args.out / "layers.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"wrote {len(report['layers'])} layers + room-bg to {args.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
