#!/usr/bin/env python3
"""Export split scene layers (PNG) as the WebP files the site loads.

For each layer in --src (written by split_layers.py) this writes into --out:
  <layer>.webp      full resolution (3840x2160 canvas), loaded when the camera zooms in
  <layer>@1x.webp   half resolution, loaded first
  layers.json       layer boxes, copied from --src
and, with --master, the flattened scene for the static home hero and link-preview image:
  scene.webp        the full image at 3840x2160

Example:
  python3 tools/art/export_webp.py --src design/art/source/layers/day \\
      --master design/art/source/day.png --out themes/cjb-mcm/assets/scene/art/day
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_layers import fit  # noqa: E402


def save(img: Image.Image, path: Path, quality: int) -> int:
    opts = {"quality": quality, "method": 6}
    if img.mode == "RGBA":
        opts["alpha_quality"] = 90
    img.save(path, "WEBP", **opts)
    return path.stat().st_size


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=Path, help="folder with split_layers.py output")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--master", type=Path, help="flattened scene image, for the static hero")
    ap.add_argument("--quality", type=int, default=80, help="WebP quality for layers (default 80)")
    args = ap.parse_args()

    meta = json.loads((args.src / "layers.json").read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    for old in args.out.glob("*.png"):  # earlier exports wrote PNGs here
        old.unlink()

    totals = {"1x": 0, "2x": 0}
    for name in ["room-bg", *meta["layers"]]:
        img = Image.open(args.src / f"{name}.png")
        img = img.convert("RGBA" if name != "room-bg" else "RGB")
        totals["2x"] += save(img, args.out / f"{name}.webp", args.quality)
        half = img.resize((max(1, img.width // 2), max(1, img.height // 2)), Image.LANCZOS)
        totals["1x"] += save(half, args.out / f"{name}@1x.webp", args.quality)
    shutil.copyfile(args.src / "layers.json", args.out / "layers.json")

    if args.master:
        scene = fit(Image.open(args.master).convert("RGB"), Image.LANCZOS)
        size = save(scene, args.out / "scene.webp", 82)
        print(f"  scene.webp {size / 1024:.0f} KB")
    print(f"  layers: {totals['1x'] / 1024:.0f} KB at 1x, {totals['2x'] / 1024:.0f} KB at full size -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
