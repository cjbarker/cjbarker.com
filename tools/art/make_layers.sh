#!/usr/bin/env bash
# Turn Gemini art into scene layers in one step.
#
#   tools/art/make_layers.sh day      # needs design/art/source/day.png and day-plate.png
#   tools/art/make_layers.sh night    # needs night.png and night-plate.png, reuses day-mask.png
#
# Builds design/art/source/<scene>-mask.png automatically (plus <scene>-mask-preview.jpg to check),
# unless that mask already exists (e.g. you touched it up by hand); pass --remask to rebuild it.
# Night always reuses the day mask so day and night layers line up exactly.
# Extra options (e.g. --threshold 35) are passed to auto_mask.py.
set -euo pipefail

cd "$(dirname "$0")/../.."
SRC=design/art/source
TOOLS=tools/art

scene=${1:?usage: make_layers.sh day|night [--remask] [auto_mask options]}
shift
remask=0
if [[ ${1:-} == --remask ]]; then remask=1; shift; fi

master=$SRC/$scene.png
plate=$SRC/$scene-plate.png
for f in "$master" "$plate"; do
  [[ -f $f ]] || { echo "missing $f" >&2; exit 2; }
done

if [[ $scene == night ]]; then
  mask=$SRC/day-mask.png
  [[ -f $mask ]] || { echo "missing $mask: run 'make_layers.sh day' first" >&2; exit 2; }
else
  mask=$SRC/$scene-mask.png
  if [[ $remask == 1 || ! -f $mask ]]; then
    echo "== building mask"
    python3 -I $TOOLS/auto_mask.py --master "$master" --plate "$plate" \
      --out "$mask" --preview "$SRC/$scene-mask-preview.jpg" "$@" ||
      echo "   (warnings above: check $SRC/$scene-mask-preview.jpg)"
  else
    echo "== reusing $mask (pass --remask to rebuild)"
  fi
fi

echo "== splitting layers"
python3 -I $TOOLS/split_layers.py --master "$master" --plate "$plate" --mask "$mask" \
  --out "themes/cjb-mcm/assets/scene/art/$scene"
