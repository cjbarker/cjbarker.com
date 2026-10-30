# Scene Art: Gemini Prompt Pack and Pipeline

Final art for the hi-fi studio scene (Release 3). The placeholder in
`themes/cjb-mcm/assets/scene/scene.svg` fixes the composition; the steps below turn it into
illustrated art, split it into parallax layers, and hand it to the site.

## Workflow

| Step | Who | Output |
|---|---|---|
| 1. Generate the full day scene from the layout guide | CJ, Gemini | `day.png` |
| 2. Generate the empty room ("clean plate") from `day.png` | CJ, Gemini edit | `day-plate.png` |
| 3. Build the mask and split into layers: `tools/art/make_layers.sh day` | script | `themes/cjb-mcm/assets/scene/art/day/` |
| 4. Check `day-mask-preview.jpg`; adjust only if something is off | CJ (or Claude) | |
| 5. Integrate: swap layers into the scene, re-measure hotspots, drum pads and guitar strings (`guitar` in `scene.json`), hero still, OG image | Claude | site changes |
| 6. Later: night version from the final `day.png`: `tools/art/make_layers.sh night` | CJ, Gemini edit + script | `themes/cjb-mcm/assets/scene/art/night/` |

Put source files in `design/art/source/` (git-ignored; they are large). Keep every image
**16:9** and at the highest resolution Gemini offers; the script crops/scales to 3840x2160.

Reference files in `design/art/`:
- `layout-guide.png` is the composition to upload to Gemini.
- `layout-guide-labeled.png` is the same with layer names and boxes.
- `mask-template.png` is the default label map the mask script uses to tell objects apart (key colors on black).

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

## Step 3: Build the mask and layers (scripted)

Save `day.png` and `day-plate.png` in `design/art/source/`, then run:

```bash
tools/art/make_layers.sh day
```

It does two things:
1. **`auto_mask.py`** finds the objects by comparing `day.png` with the empty room (wherever they
   differ is an object, including its contact shadow), cleans up speckles, fills holes inside
   objects, and decides which layer each object belongs to using the layout. Gemini keeps objects
   near their spots in `layout-guide.png`, and each layer may only claim pixels near its spot. It
   writes `day-mask.png` plus **`day-mask-preview.jpg`** (each layer tinted over the art).
2. **`split_layers.py`** cuts `day.png` into one transparent PNG per layer, uses the plate as
   `room-bg`, and writes `layers.json` (layer boxes in scene units, used to re-measure the hotspots).

Both print a per-layer report and flag layers that look much smaller or larger than expected.

## Step 4: Check the preview

Open `design/art/source/day-mask-preview.jpg`. Every object should be fully tinted in one color,
the walls, window and floor untinted. If something is off:

| Symptom | Fix |
|---|---|
| Patches of wall/floor/window tinted | The plate's colors drifted from `day.png`. Raise the threshold: `tools/art/make_layers.sh day --remask --threshold 40` |
| Parts of an object missing (often where it matches the wall color) | Lower it: `--threshold 20`. Or use a Gemini label map (below). |
| Part of one object tinted as its neighbor | Gemini moved it far from the layout. Use a Gemini label map (below), or widen the zones: `--margin 0.06`. |
| A small stray bit | Usually invisible once layered. Ignore it, or touch up `day-mask.png` by hand in any editor (key colors below) and rerun without `--remask`. |

### Optional: Gemini label map

For a tighter fit than the placeholder layout, have Gemini trace the actual art:

> Edit this image: replace every object with a flat, solid color silhouette of exactly its shape, on a
> pure black background (#000000), no shading, no outlines, no texture, sharp edges. Use exactly these
> colors: bookshelf (with its plant) #FF0000; guitar #FFFF00; credenza and vase #00FF00; record player
> #0000FF; the three framed prints #FF00FF; drum kit with stands and the rug #00FFFF; desk, monitor,
> chair and floor lamp #FF8000; family photo frame #8000FF; dog and dog bed #00FF80; potted plant
> bottom-left #FF0080. Walls, window and floor become black.

Save it as `design/art/source/day-labels.png`, then:

```bash
python3 tools/art/auto_mask.py --master design/art/source/day.png \
  --plate design/art/source/day-plate.png --labels design/art/source/day-labels.png \
  --out design/art/source/day-mask.png --preview design/art/source/day-mask-preview.jpg
tools/art/make_layers.sh day     # reuses the new mask
```

The script still takes edges from the day/plate difference; the label map only decides which
object is which, so rough edges in Gemini's silhouettes are fine.

### Key colors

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

## Step 6 (later): Night version

Generate from the **final** `day.png` so the geometry matches and the same `mask.png` works:

> Edit this image: the same room at night. Keep every object, position and the camera exactly the
> same. Outside the window: deep blue night sky, a crescent moon and a few stars, dark hills. Inside:
> the brass arc lamp is on and casts a warm pool of light over the desk; the monitor glows teal; a
> second warm glow from the record player area; the rest of the room in soft blue shadow. Same
> mid-century illustration style and grain.

Then make `night-plate.png` with the Step 2 prompt applied to `night.png`, and run
`tools/art/make_layers.sh night`. It reuses `day-mask.png`, so day and night layers line up exactly. The site will switch to night based on the
visitor's local time (stretch goal in the design doc).
