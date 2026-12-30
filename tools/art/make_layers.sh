#!/usr/bin/env bash
# Turn Gemini art into scene layers in one step: mask -> full-size PNG layers in
# design/art/source/layers/<scene>/ (git-ignored) -> WebP for the site in
# themes/cjb-mcm/assets/scene/art/<scene>/.
#
#   tools/art/make_layers.sh day      # needs design/art/source/day.png and day-plate.png
#   tools/art/make_layers.sh night    # needs night.png and night-plate.png, reuses day-mask.png
#
# Night must line up with day (it shares the mask, hotspots, drum pads and guitar strings), so it is
# checked against day.png first and stops if it's offset; pass --force to split anyway.
#
# Builds design/art/source/<scene>-mask.png automatically (plus <scene>-mask-preview.jpg to check),
# unless that mask already exists (e.g. you touched it up by hand); pass --remask to rebuild it.
# Night always reuses the day mask so day and night layers line up exactly.
# Uses design/art/source/<scene>-labels.png as the label map when it exists (label mode).
# Extra options (e.g. --threshold 35, --add shelf:100,120,110,105) are passed to auto_mask.py.
set -euo pipefail

cd "$(dirname "$0")/../.."
SRC=design/art/source
TOOLS=tools/art

scene=${1:?usage: make_layers.sh day|night [--remask] [--force] [auto_mask options]}
shift
remask=0
force=0
while [[ ${1:-} == --remask || ${1:-} == --force ]]; do
  [[ $1 == --remask ]] && remask=1
  [[ $1 == --force ]] && force=1
  shift
done

master=$SRC/$scene.png
plate=$SRC/$scene-plate.png
for f in "$master" "$plate"; do
  [[ -f $f ]] || { echo "missing $f" >&2; exit 2; }
done

if [[ $scene == night ]]; then
  mask=$SRC/day-mask.png
  [[ -f $mask ]] || { echo "missing $mask: run 'make_layers.sh day' first" >&2; exit 2; }
  echo "== checking night lines up with day"
  for f in "$master" "$plate"; do
    if ! python3 -I $TOOLS/check_alignment.py "$SRC/day.png" "$f"; then
      [[ $force == 1 ]] || { echo "stopping (pass --force to split anyway)" >&2; exit 1; }
    fi
  done
else
  mask=$SRC/$scene-mask.png
  if [[ $remask == 1 || ! -f $mask ]]; then
    echo "== building mask"
    labels=()
    if [[ -f $SRC/$scene-labels.png ]]; then
      labels=(--labels "$SRC/$scene-labels.png")
      echo "   using label map $SRC/$scene-labels.png"
    fi
    python3 -I $TOOLS/auto_mask.py --master "$master" --plate "$plate" "${labels[@]}" \
      --out "$mask" --preview "$SRC/$scene-mask-preview.jpg" "$@" ||
      echo "   (warnings above: check $SRC/$scene-mask-preview.jpg)"
  else
    echo "== reusing $mask (pass --remask to rebuild)"
  fi
fi

echo "== splitting layers"
# Optional per-project split settings, one option per line (e.g. --dark desk:1080,600,420,195).
split_opts=()
if [[ -f $TOOLS/split-options.txt ]]; then
  while read -r line; do [[ -n $line && $line != \#* ]] && split_opts+=($line); done < "$TOOLS/split-options.txt"
fi
python3 -I $TOOLS/split_layers.py --master "$master" --plate "$plate" --mask "$mask" \
  --out "$SRC/layers/$scene" "${split_opts[@]}"

echo "== exporting WebP for the site"
python3 -I $TOOLS/export_webp.py --src "$SRC/layers/$scene" --master "$master" \
  --out "themes/cjb-mcm/assets/scene/art/$scene"
