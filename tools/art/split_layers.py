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

from PIL import Image, ImageChops, ImageFilter, ImageMath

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


DARK_FG = 40  # luma of the thin dark object (hairpin legs) for --dark matting
DARK_LO, DARK_HI = 0.45, 0.85  # matte ramp: below LO is background (incl. cast shadow), above HI solid
DARK_ROD_PX = 31  # features thinner than this (full-res px) count as rods; broader dark areas are background
DARK_MAX_REL_SAT = 0.85  # ...and not strongly coloured relative to brightness (dark red chair in shadow)
DARK_MAX_SAT = 85  # only fairly unsaturated pixels (max-min channel) are matted: dark legs and warm shaded wall, not the orange chair


def dark_matte(layer: Image.Image, plate: Image.Image, mask_alpha: Image.Image, rect: tuple, every: bool = False) -> Image.Image:
    """Re-matte thin dark rods (hairpin and chair legs) inside rect (full-res px). Each pixel is
    compared with the local background: a greyscale closing of the photo that erases features
    thinner than DARK_ROD_PX but keeps broad ones, like cast shadows under the desktop. Alpha is
    how much darker than that background the pixel is; colour is un-mixed from the background.
    Pixels outside rect, or saturated ones (e.g. the orange chair), keep their mask alpha, unless
    `every` (for a strip where only dark objects stand, like the floor under the legs)."""
    pad = DARK_ROD_PX
    x0, y0, x1, y1 = rect
    big = (max(0, x0 - pad), max(0, y0 - pad), min(layer.width, x1 + pad), min(layer.height, y1 + pad))
    m_big = layer.convert("RGB").crop(big)

    def closing(img: Image.Image) -> Image.Image:
        k = DARK_ROD_PX | 1
        return img.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))

    inner = (x0 - big[0], y0 - big[1], x1 - big[0], y1 - big[1])
    m = m_big.crop(inner)
    bg = Image.merge("RGB", [closing(c) for c in m_big.split()]).crop(inner).filter(ImageFilter.GaussianBlur(1))
    ml = m.convert("L").convert("F")
    bl = bg.convert("L").convert("F")
    a_raw = ImageMath.eval("(b - m) / (b - fg + 0.001)", b=bl, m=ml, fg=float(DARK_FG))
    a = ImageMath.eval("min(max((a - lo) / (hi - lo), 0), 1)", a=a_raw, lo=DARK_LO, hi=DARK_HI)
    a = ImageMath.eval("a * (a > 0.15)", a=a)  # drop faint specks
    r, g, b = (ch.convert("F") for ch in m.split())
    sat = ImageMath.eval("max(max(r, g), b) - min(min(r, g), b)", r=r, g=g, b=b)
    rel = ImageMath.eval("s / (max(max(r, g), b) + 1)", s=sat, r=r, g=g, b=b)
    near = mask_alpha.crop(rect).filter(ImageFilter.MaxFilter(9)).convert("F")  # only near the object
    limit = 256.0 if every else float(DARK_MAX_SAT)
    # Strongly coloured pixels keep their mask, however dark: the shaded side of the red chair
    # (relative saturation ~0.95) versus the brown legs (<= ~0.7).
    rel_limit = 2.0 if every else DARK_MAX_REL_SAT
    # Objects brighter than the empty room (the white power strip, light cables) keep their mask too:
    # the local-background estimate can't separate them, it takes them for background.
    pl = plate.crop(rect).convert("L").convert("F")
    use = ImageMath.eval("(s < t) * (q < rt) * (n > 0) * (m < p + 12)", s=sat, t=limit, q=rel, rt=rel_limit, n=near, m=ml, p=pl)
    old = mask_alpha.crop(rect).convert("F")
    new_a = ImageMath.eval("u * a * 255 + (1 - u) * o", u=use, a=a, o=old)
    # Un-mix colour where partly transparent: fg = (m - (1 - a) * background) / a.
    out_ch = []
    for c_m, c_b in zip(m.split(), bg.split()):
        cm, cb = c_m.convert("F"), c_b.convert("F")
        un = ImageMath.eval("min(max((cm - (1 - a) * cb) / max(a, 0.3), 0), 255)", cm=cm, cb=cb, a=a)
        out_ch.append(ImageMath.eval("convert(u * un + (1 - u) * cm, 'L')", u=use, un=un, cm=cm))
    patch = Image.merge("RGB", out_ch).convert("RGBA")
    patch.putalpha(ImageMath.eval("convert(v, 'L')", v=new_a))
    out = layer.copy()
    out.paste(patch, (x0, y0))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--plate", required=True, type=Path)
    ap.add_argument("--mask", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--tolerance", type=int, default=60, help="per-channel color tolerance for mask keys (default 60)")
    ap.add_argument("--feather", type=float, default=1.5, help="edge softening radius in px (default 1.5, 0 = hard)")
    ap.add_argument("--dark", action="append", default=[], metavar="LAYER:X,Y,W,H[:all]", help="soft-matte thin dark unsaturated parts of LAYER inside this box (scene units), e.g. hairpin legs; ':all' also re-mattes saturated pixels (floor strips); repeatable")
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
        for spec in args.dark:
            lname, _, rb = spec.partition(":")
            if lname != name:
                continue
            rb, _, flag = rb.partition(":")
            x, y, w, h = (float(v) for v in rb.split(","))
            rect = (round(x / sx), round(y / sy), round((x + w) / sx), round((y + h) / sy))
            layer = dark_matte(layer, plate, alpha, rect, every=flag == "all")
            print(f"  {name}: soft-matted dark parts in {rb}")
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
