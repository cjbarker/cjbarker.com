#!/usr/bin/env python3
"""Build the color-keyed layer mask automatically, instead of painting it by hand.

Two modes (picked automatically):

Label mode (when --labels is a key-colored silhouette map of the finished art, e.g. from Gemini):
  Each layer is its silhouette from the label map, aligned to the master, cleaned of specks, with
  JPEG seams between touching objects closed. Recommended for photographic art,
  where Gemini repaints the floor and light in the empty room so a pixel difference is unreliable.
  --extras also adds strongly differing spots near a layer that the label map missed, and
  --add layer:x,y,w,h does the same only inside one box (scene units, 1600x900), for an object the
  label map left out, e.g. --add shelf:100,120,110,105 for a plant on top of the bookshelf.

Difference mode (default, with the placeholder layout as the label map):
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

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageMath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_layers import HEIGHT, KEYS, SCENE_H, SCENE_W, WIDTH, fit, key_alpha  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DEFAULT_LABELS = REPO / "design/art/mask-template.png"
WORK = (WIDTH // 2, HEIGHT // 2)  # difference matte resolution
MID = (WIDTH // 4, HEIGHT // 4)  # hole-filling resolution
EDGE_BAND = 3  # label mode: edge trim width in WORK px (6 px at full size)
REFINE_OUT_PX = 5  # label mode, full-res pass: how far outside the silhouette edge object pixels are picked up
REFINE_PX = 10  # label mode, full-res pass: how far from the silhouette edge pixels are decided by the photo/plate difference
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


def fill_layer_holes(layer: Image.Image, zone_mid: Image.Image | None = None) -> Image.Image:
    """Fill holes in a WORK-resolution layer. Holes are found at quarter resolution within the
    layer's bounding box, and only hole interiors are added back, so outlines keep their edges."""
    mid = binary(layer.resize(MID, Image.BILINEAR), 64)
    box = mid.getbbox()
    if not box:
        return layer
    holes = Image.new("L", MID, 0)
    part = mid.crop(box)
    holes.paste(ImageChops.subtract(fill_holes(part), part), box[:2])
    if zone_mid is not None:
        holes = ImageChops.multiply(holes, zone_mid)
    # Grow holes slightly: the coarser scale shrinks them, which would leave a thin unfilled ring.
    # Holes are enclosed by object pixels, so growing into those is harmless.
    holes = binary(holes.resize(WORK, Image.BILINEAR), 64).filter(ImageFilter.MaxFilter(7))
    return ImageChops.lighter(layer, holes)


def shift_image(img: Image.Image, dx: int, dy: int) -> Image.Image:
    """Translate by (dx, dy), filling the uncovered edge with black (ImageChops.offset wraps)."""
    out = Image.new(img.mode, img.size, 0)
    out.paste(img, (dx, dy))
    return out


def difference_layers(master, plate, labels, threshold: int, margin: float) -> dict:
    matte = object_matte(master, plate, threshold)
    zones = label_zones(labels, margin)
    layers = {}
    for name in KEYS:
        layer = ImageChops.multiply(matte, zones[name].resize(WORK, Image.NEAREST))
        layers[name] = fill_layer_holes(layer, zones[name].resize(MID, Image.NEAREST))
    return layers


def label_shift(master, plate, labels, search: int = 16, step: int = 4) -> tuple:
    """Full-size (dx, dy) that best lines the label map's silhouettes up with the objects, scored by
    overlap with the master/plate difference. (Edge-map alignment is unreliable between a flat
    silhouette map and a photo.)"""
    matte = object_matte(master, plate, 40)
    sil = binary(labels.resize(WORK, Image.BILINEAR).convert("L"), 30)
    sx = WORK[0] / WIDTH
    best = (-1.0, 0, 0)
    for dx in range(-search, search + 1, step):
        for dy in range(-search, search + 1, step):
            moved = shift_image(sil, round(dx * sx), round(dy * sx))
            inter = ImageChops.multiply(moved, matte).histogram()[255]
            union = ImageChops.lighter(moved, matte).histogram()[255] or 1
            # Prefer no shift unless another offset is clearly better.
            score = inter / union + (0.005 if dx == dy == 0 else 0)
            best = max(best, (score, dx, dy))
    return best[1], best[2]


def chroma_alpha(img: Image.Image, color: tuple, tol: float = 0.22, min_level: int = 70) -> Image.Image:
    """255 where img has the key's hue: each channel divided by the brightest channel within tol of
    the key's, and bright enough not to be background. Unlike a plain colour distance this also
    matches thin anti-aliased lines, which Gemini draws as darker versions of the key colour."""
    r, g, b = (c.convert("F") for c in img.split())
    kmax = max(color) or 1
    kr, kg, kb = (c / kmax for c in color)
    return ImageMath.eval(
        "convert((m > lv) * (abs(r / m - kr) < t) * (abs(g / m - kg) < t) * (abs(b / m - kb) < t) * 255, 'L')",
        m=ImageMath.eval("max(max(r, g), max(b, 1))", r=r, g=g, b=b),
        r=r, g=g, b=b, kr=kr, kg=kg, kb=kb, t=tol, lv=float(min_level),
    )


def connected_to_body(sil: Image.Image, body_px: int = 5, max_steps: int = 600) -> Image.Image:
    """Keep the parts of sil connected to its solid body: thin lines that hang off the object
    (cables) stay, specks and stray anti-aliased fringes elsewhere in the label map go.
    Morphological reconstruction: grow the opened (solid) silhouette step by step inside sil."""
    box = sil.getbbox()
    if not box:
        return sil
    part = sil.crop(box)
    k = body_px | 1
    grown = part.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))
    if not grown.getbbox():
        return sil
    for step in range(max_steps):
        nxt = ImageChops.multiply(grown.filter(ImageFilter.MaxFilter(3)), part)
        if step % 10 == 9 and not ImageChops.difference(nxt, grown).getbbox():
            break
        grown = nxt
    out = Image.new("L", sil.size, 0)
    out.paste(grown, box[:2])
    return out


def silhouette_layers(master, plate, labels, threshold: int, margin: float, extras: bool) -> dict:
    dx, dy = label_shift(master, plate, labels)
    if dx or dy:
        print(f"  label map shifted {dx:+d},{dy:+d} px to line up with the master")
        labels = shift_image(labels, dx, dy)
    # Gemini's silhouettes run a few px wider than the objects, so each cutout would carry a rim of
    # wall. Near the edge (EDGE_BAND), keep only pixels that actually differ from the empty room.
    edge_matte = object_matte(master, plate, 20)
    layers = {}
    for name, color in KEYS.items():
        # Match the key at full resolution, then halve keeping any pixel at least a quarter covered,
        # so 2-3 px traced lines (cables) survive. (Halving first blends them into the background.)
        sil = chroma_alpha(labels, color)
        sil = binary(sil.resize(WORK, Image.BOX), 63)
        # Bridge small breaks in faint traced lines; the full-res pass re-decides edge pixels anyway.
        sil = sil.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
        sil = connected_to_body(sil)
        # No hole filling: Gemini's silhouettes are already solid, and filling would also fill open
        # shapes such as the wall between hairpin or chair legs.
        core = sil.filter(ImageFilter.MinFilter(2 * EDGE_BAND + 1))
        band = ImageChops.subtract(sil, core)
        layers[name] = ImageChops.lighter(core, ImageChops.multiply(band, edge_matte))

    # Close seams: JPEG blends where two objects meet match neither key, which would leave hairlines
    # of empty room between them. Give enclosed gaps to an adjacent layer, front-most first.
    union = Image.new("L", WORK, 0)
    for layer in layers.values():
        union = ImageChops.lighter(union, layer)
    gaps = ImageChops.subtract(union.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9)), union)
    for name in reversed(list(KEYS)):
        grow = ImageChops.multiply(layers[name].filter(ImageFilter.MaxFilter(9)), gaps)
        layers[name] = ImageChops.lighter(layers[name], grow)
        gaps = ImageChops.subtract(gaps, grow)
        union = ImageChops.lighter(union, grow)

    if extras:
        # Objects the label map missed: strong master/plate differences near a layer, not yet claimed.
        matte = object_matte(master, plate, threshold).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
        free = ImageChops.subtract(matte, union.filter(ImageFilter.MaxFilter(5)))
        zones = label_zones(labels, margin)
        for name in reversed(list(KEYS)):
            extra = ImageChops.multiply(free, zones[name].resize(WORK, Image.NEAREST))
            if extra.getbbox():
                layers[name] = ImageChops.lighter(layers[name], extra)
                free = ImageChops.subtract(free, extra)
    return layers


def refine_full(layers: dict, master: Image.Image, plate: Image.Image, threshold: int) -> dict:
    """Label mode, final pass at full resolution. Each layer keeps its silhouette's solid inside
    (eroded by REFINE_PX), and in the band from REFINE_PX inside its edge to REFINE_OUT_PX outside,
    takes exactly the pixels that differ from the empty room. Thin parts (hairpin and chair legs, lamp
    pole) are thinner than the eroded core, so they come entirely from the photo/plate difference,
    with full-resolution edges instead of the label map's coarse, approximate outline."""
    r, g, b = ImageChops.difference(master, plate).split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), b).filter(ImageFilter.GaussianBlur(0.8))
    strong = diff.point(lambda v: 255 if v > threshold else 0)
    out = {}
    pad = REFINE_PX + 4
    for name, layer in layers.items():
        sil = binary(layer.resize((WIDTH, HEIGHT), Image.BILINEAR))
        box = sil.getbbox()
        if not box:
            out[name] = sil
            continue
        box = (max(0, box[0] - pad), max(0, box[1] - pad), min(WIDTH, box[2] + pad), min(HEIGHT, box[3] + pad))
        s_crop, d_crop = sil.crop(box), strong.crop(box)
        # Look only a little outside the silhouette: further out, the difference picks up the object's
        # cast shadow on the wall (absent from the empty room), e.g. a wide slab beside a traced cable.
        grow = s_crop.filter(ImageFilter.MaxFilter(2 * REFINE_OUT_PX + 1))
        core = s_crop
        for _ in range(REFINE_PX // 4):
            core = core.filter(ImageFilter.MinFilter(9))
        edge = ImageChops.multiply(ImageChops.subtract(grow, core), d_crop)
        # Drop isolated specks of difference (film grain, JPEG noise) in the edge zone, but keep thin
        # lines such as cables: a pixel stays if enough of its 7x7 neighbourhood also differs
        # (a 2-3 px line fills ~30-40% of it; a grain speck well under 10%). An erode/dilate
        # opening would erase anything under 3 px wide.
        density = edge.filter(ImageFilter.BoxBlur(3))
        edge = ImageChops.multiply(edge, density.point(lambda v: 255 if v > 30 else 0))
        a = ImageChops.lighter(core, edge)
        full = Image.new("L", (WIDTH, HEIGHT), 0)
        full.paste(a, box[:2])
        out[name] = full
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--master", required=True, type=Path)
    ap.add_argument("--plate", required=True, type=Path)
    ap.add_argument("--labels", type=Path, default=DEFAULT_LABELS, help="key-colored label map (default: placeholder layout)")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--preview", type=Path, help="optional JPEG/PNG preview of the layers over the master")
    ap.add_argument("--threshold", type=int, help="color difference that counts as an object, 0-255 (default 28; 60 for --extras)")
    ap.add_argument("--mode", choices=["auto", "diff", "labels"], default="auto", help="auto = labels when --labels is given, else diff")
    ap.add_argument("--edge-threshold", type=int, default=28, help="label mode: color difference from the empty room that counts as object near silhouette edges (default 28)")
    ap.add_argument("--extras", action="store_true", help="label mode: also add strong differences near a layer that the label map missed")
    ap.add_argument("--add", action="append", default=[], metavar="LAYER:X,Y,W,H", help="add strong differences inside this box (scene units) to LAYER; repeatable")
    ap.add_argument("--margin", type=float, default=0.04, help="how far a layer may extend beyond its label region, as a fraction of image width (default 0.04)")
    args = ap.parse_args()

    master = fit(Image.open(args.master).convert("RGB"), Image.LANCZOS)
    plate = fit(Image.open(args.plate).convert("RGB"), Image.LANCZOS)
    labels = fit(Image.open(args.labels).convert("RGB"), Image.NEAREST)

    mode = args.mode
    if mode == "auto":
        mode = "diff" if args.labels.resolve() == DEFAULT_LABELS.resolve() else "labels"
    print(f"  mode: {mode}")
    if mode == "labels":
        layers = silhouette_layers(master, plate, labels, args.threshold or 60, args.margin, args.extras)
        layers = refine_full(layers, master, plate, args.edge_threshold)
    else:
        layers = difference_layers(master, plate, labels, args.threshold or 28, args.margin)

    if args.add:
        strong = object_matte(master, plate, args.threshold or 60)
        sx, sy = WORK[0] / SCENE_W, WORK[1] / SCENE_H
        for spec in args.add:
            name, _, box = spec.partition(":")
            if name not in KEYS:
                ap.error(f"--add: unknown layer {name!r}")
            x, y, w, h = (float(v) for v in box.split(","))
            region = Image.new("L", WORK, 0)
            ImageDraw.Draw(region).rectangle([x * sx, y * sy, (x + w) * sx, (y + h) * sy], fill=255)
            extra = ImageChops.multiply(strong, region)
            if layers[name].size != WORK:  # label mode layers are full resolution
                extra = binary(extra.resize(layers[name].size, Image.BILINEAR))
            layers[name] = ImageChops.lighter(layers[name], extra)
            for other in KEYS:  # the added pixels belong to this layer only
                if other != name:
                    layers[other] = ImageChops.subtract(layers[other], extra)
            print(f"  added {extra.histogram()[255]} px of differences in {box} to {name}")

    mask = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    preview = master.copy() if args.preview else None
    total = WIDTH * HEIGHT
    problems = 0
    for name, color in KEYS.items():
        layer = layers[name]
        full = layer if layer.size == (WIDTH, HEIGHT) else binary(layer.resize((WIDTH, HEIGHT), Image.BILINEAR))
        coverage = full.histogram()[255] / total
        seed_area = key_alpha(labels, color, 60).histogram()[255] / total
        flag = ""
        if seed_area and coverage < seed_area * 0.25:
            flag = "  <- much smaller than expected; object missing or threshold too high?"
            problems += 1
        elif seed_area and coverage > seed_area * 3:
            flag = "  <- much larger than expected" + ("; plate differs a lot here, try a higher --threshold" if mode == "diff" else "")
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
