# Scene Art: Gemini Prompt Pack and Pipeline

Final art for the hi-fi studio scene (Release 3). The placeholder in
`themes/cjb-mcm/assets/scene/scene.svg` fixes the composition; the steps below turn it into
illustrated art, split it into parallax layers, and hand it to the site.

## Workflow

| Step | Who | Output |
|---|---|---|
| 1. Generate the full day scene from the layout guide | CJ, Gemini | `day.png` |
| 2. Generate the empty room ("clean plate") from `day.png` | CJ, Gemini edit | `day-plate.png` |
| 3. Paint the color-keyed mask over `day.png` | CJ, Photopea/Photoshop | `mask.png` |
| 4. Split into layers | `tools/art/split_layers.py` | `themes/cjb-mcm/assets/scene/art/day/` |
| 5. Integrate: swap layers into the scene, re-measure hotspots, drum pads and guitar strings (`guitar` in `scene.json`), hero still, OG image | Claude | site changes |
| 6. Later: night version from the final `day.png` (same mask) | CJ, Gemini edit | `night.png`, `night-plate.png` |

Put source files in `design/art/source/` (git-ignored; they are large). Keep every image
**16:9** and at the highest resolution Gemini offers; the script crops/scales to 3840x2160.

Reference files in `design/art/`:
- `layout-guide.png` is the composition to upload to Gemini.
- `layout-guide-labeled.png` is the same with layer names and boxes.
- `mask-template.png` shows what a finished mask looks like (key colors on black).

## Style guide

- **Look:** mid-century modern editorial illustration, flat shapes with soft painterly shading
  and fine paper grain; think 1960s travel poster meets modern flat illustration. Not
  photorealistic, not 3D render, not cartoonish.
- **Light:** warm golden hour. Low sun through the window at the center; long soft shadows
  falling toward the viewer and slightly left; warm glow from the arc lamp over the desk.
- **Camera:** straight-on, eye level, slight wide angle, whole room visible, no tilt.
- **Palette (keep close):**

| Name | Hex | Use |
|---|---|---|
| Paper | `#FAF3E3` | highlights |
| Cream | `#F4E8CC` | wall, drum heads |
| Sand | `#EAD5AC` | upper wall |
| Walnut | `#5B3A29` | floor, frames, desk |
| Teak | `#A0643C` | credenza, shelf, window frame |
| Mustard | `#E1A730` | rug, lamp shade, cymbals |
| Burnt orange | `#D2632B` | drum shells, chair |
| Olive | `#7A7F3A` | plants, hills |
| Teal | `#2F7F7A` | screen, vase, dog bed |
| Ink | `#2A211C` | darkest accents |

## Composition (match the layout guide)

Left to right:
- **Bookshelf** (far left): tall teak shelf of colorful books, a small potted plant on top.
- **Guitar** on the wall above the credenza: acoustic, sunburst finish, hanging vertically from a wall hook, six clearly visible strings (it's playable on the site).
- **Credenza**: low teak credenza on tapered legs; **record player** on top (vinyl on the platter), a small teal vase.
- **Window** (center, upper half): large four-pane window, setting sun and rolling olive hills outside.
- **Drum kit** (center floor) on a round mustard rug: bass drum facing the viewer, rack tom,
  floor tom, snare, hi-hat, crash and ride cymbals. Burnt-orange shells, cream heads.
- **Framed prints** (upper right wall): three mid-century abstract prints (sun over hills, moon over sea, mountains).
- **Desk** (right): walnut desk on hairpin legs, a slim modern monitor showing abstract code lines,
  a small framed family photo, a burnt-orange Eames-style shell chair, a brass arc floor lamp.
- **Dog** (front left floor): a medium tan dog curled up asleep in a round teal dog bed.
- **Foreground**: a large potted snake plant at the bottom-left corner.

Keep clear space around each object (they become separate layers), and keep the floor, wall and
window unobstructed between objects.

## Step 1: Day scene (upload `layout-guide.png`)

> Using the attached image as the exact layout reference (same objects, same positions, same sizes,
> same camera), create a finished illustration of a sunlit mid-century modern music studio and home
> office. Style: mid-century modern editorial illustration, flat shapes with soft painterly shading and
> fine paper grain, like a 1960s travel poster, warm golden-hour light from the low sun in the
> window, long soft shadows, cozy and calm. Palette: cream and sand walls, walnut and teak wood,
> mustard, burnt orange, olive and teal accents.
> Objects, left to right: a tall teak bookshelf with colorful books and a small plant on top; an
> acoustic sunburst guitar hanging on the wall; a low teak credenza on tapered legs with a record player
> and a small teal vase; a large four-pane window with the setting sun over rolling olive hills; a
> drum kit with burnt-orange shells and cream heads (bass drum facing us, rack tom, floor tom, snare,
> hi-hat, crash and ride cymbals) on a round mustard rug; three framed abstract mid-century prints; a
> walnut desk on hairpin legs with a slim modern monitor showing abstract lines of code, a small framed
> family photo, a burnt-orange shell chair and a brass arc floor lamp; a tan dog curled up asleep in a
> round teal dog bed; a large potted snake plant in the bottom-left corner.
> 16:9, no people, no text or logos, nothing cut off at the edges.

Iterating:
- Fix one thing per turn ("keep everything identical, but make the drum kit ...").
- Common AI mistakes to check: extra or floating cymbal stands, a drum count that doesn't match,
  guitar strings or frets that don't line up, warped hairpin legs, the dog's anatomy, garbled text
  on the screen. Keep the screen abstract.
- If the layout drifts, re-attach `layout-guide.png` and say "match this layout exactly".

## Step 2: Clean plate (edit the final `day.png`)

> Edit this image: remove the bookshelf, guitar, credenza, record player, vase, drum kit and rug,
> framed prints, desk, monitor, photo frame, chair, floor lamp, dog and dog bed, and the potted plant.
> Leave only the empty room: walls, window with the sunset view, wooden floor and baseboard. Keep the
> lighting, sun patch on the floor, colors, grain and camera exactly the same. Fill the areas behind
> the removed objects naturally.

Check that the window, wall and floor line up with `day.png` (toggle between them). Small
differences are fine; the layers cover them.

## Step 3: Mask (Photopea or Photoshop)

1. Open `day.png`. Add a new layer filled with **black** above it, set to ~50% opacity so you can see the art.
2. With a **hard brush or pencil, anti-aliasing off**, paint over each object in its key color.
   Cover the whole object, including legs, stands and cords, and its contact shadow if you want the
   shadow to move with it. Paint **back to front** (the order below) so front objects win where they overlap.
3. Set the mask layer to 100% opacity, hide `day.png`, export the mask layer as `mask.png`.

| Layer | Key color | Includes |
|---|---|---|
| `shelf` | `#FF0000` | bookshelf, books, plant on top |
| `guitar` | `#FFFF00` | guitar and wall hook |
| `credenza` | `#00FF00` | credenza, vase |
| `record-player` | `#0000FF` | record player |
| `prints` | `#FF00FF` | all three framed prints |
| `drums` | `#00FFFF` | whole kit, stands, rug |
| `desk` | `#FF8000` | desk, monitor, chair, arc lamp |
| `family-photo` | `#8000FF` | photo frame on the desk |
| `dog` | `#00FF80` | dog and bed |
| `foreground` | `#FF0080` | potted plant, bottom left |

## Step 4: Split

```bash
python3 tools/art/split_layers.py \
  --master design/art/source/day.png \
  --plate design/art/source/day-plate.png \
  --mask design/art/source/mask.png \
  --out themes/cjb-mcm/assets/scene/art/day
```

It prints each layer's size and position, warns about missing layers or wrongly colored mask areas,
and writes `layers.json` (layer boxes in scene units), which is used to re-measure the hotspots.
Options: `--feather 1.5` (edge softness in px) and `--tolerance 60` (mask color matching).

## Step 6 (later): Night version

Generate from the **final** `day.png` so the geometry matches and the same `mask.png` works:

> Edit this image: the same room at night. Keep every object, position and the camera exactly the
> same. Outside the window: deep blue night sky, a crescent moon and a few stars, dark hills. Inside:
> the brass arc lamp is on and casts a warm pool of light over the desk; the monitor glows teal; a
> second warm glow from the record player area; the rest of the room in soft blue shadow. Same
> mid-century illustration style and grain.

Then make `night-plate.png` with the Step 2 prompt applied to `night.png`, and split into
`themes/cjb-mcm/assets/scene/art/night` with the same mask. The site will switch to night based on the
visitor's local time (stretch goal in the design doc).
