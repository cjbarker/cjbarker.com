#!/usr/bin/env python3
"""Rebuild a horizontal band of the empty-room plate from the finished scene.

Gemini sometimes redraws long horizontal features when it empties the room, e.g. a thin white
baseboard comes back as a taller wooden one. Wherever an object meets that feature (desk legs,
drum stands), the cutout then shows the scene's version next to the plate's. This copies the band
from the scene where no object covers it and, behind objects, blends smoothly between the nearest
clear columns on either side. That suits features that are uniform along their length (baseboards,
picture rails). Columns with dark specks (thin cables the mask missed) count as covered. The band's
top and bottom edges are feathered into the plate.

Example (the baseboard, scene units 1600x900):
  python3 tools/art/patch_band.py --master design/art/source/day.png \\
      --plate design/art/source/day-plate.png --mask design/art/source/day-mask.png \\
      --band 714,745 --out design/art/source/day-plate.png
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_layers import HEIGHT, SCENE_H, WIDTH, fit  # noqa: E402

FEATHER = 8  # px blended at the band's top and bottom
MARGIN = 12  # px kept clear around objects, so their edges and contact shadows aren't copied


def column(img: Image.Image, x: int) -> Image.Image:
    return img.crop((x, 0, x + 1, img.height))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--plate", required=True, type=Path)
    ap.add_argument("--mask", required=True, type=Path, help="key-colored layer mask (black = no object)")
    ap.add_argument("--band", required=True, help="Y0,Y1 in scene units (900 tall)")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    master = fit(Image.open(args.master).convert("RGB"), Image.LANCZOS)
    plate = fit(Image.open(args.plate).convert("RGB"), Image.LANCZOS)
    mask = fit(Image.open(args.mask).convert("L"), Image.NEAREST)
    y0, y1 = (round(float(v) * HEIGHT / SCENE_H) for v in args.band.split(","))
    if not 0 <= y0 < y1 <= HEIGHT:
        ap.error("--band must be inside the image, top first")
    h = y1 - y0

    objects = mask.point(lambda v: 255 if v > 24 else 0).filter(ImageFilter.MaxFilter(2 * MARGIN + 1))
    covered = objects.crop((0, y0, WIDTH, y1))
    band_src = master.crop((0, y0, WIDTH, y1))
    # Each column's darkest pixel, ignoring the band's last few rows (the shadow line on the floor).
    body = band_src.convert("L").crop((0, 0, WIDTH, max(1, h - 4)))
    mins = [column(body, x).getextrema()[0] for x in range(WIDTH)]
    free = [x for x in range(WIDTH) if column(covered, x).getextrema()[1] == 0]
    if len(free) < 20:
        print("not enough of the band is free of objects to rebuild it", file=sys.stderr)
        return 1
    typical = sorted(mins[x] for x in free)[len(free) // 2]
    clear = [x for x in free if mins[x] >= 0.75 * typical]
    print(f"  {len(free)} columns free of objects; {len(free) - len(clear)} skipped for dark specks")

    band = band_src.copy()
    k = 0
    for x in range(WIDTH):
        while k < len(clear) and clear[k] < x:
            k += 1
        if k < len(clear) and clear[k] == x:
            continue
        left = clear[k - 1] if k > 0 else None
        right = clear[k] if k < len(clear) else None
        if left is None or right is None:
            src = column(band_src, right if left is None else left)
        else:
            src = Image.blend(column(band_src, left), column(band_src, right), (x - left) / (right - left))
        band.paste(src, (x, 0))

    alpha = Image.new("L", band.size, 255)
    for i in range(FEATHER):
        v = round(255 * (i + 1) / (FEATHER + 1))
        alpha.paste(v, (0, i, WIDTH, i + 1))
        alpha.paste(v, (0, h - 1 - i, WIDTH, h - i))
    out = plate.copy()
    out.paste(band, (0, y0), alpha)
    out.save(args.out)
    print(f"rebuilt rows {y0}-{y1} from {len(clear)} clear columns -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
