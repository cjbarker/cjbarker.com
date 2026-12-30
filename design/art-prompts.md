# Scene Art: Gemini Prompt Pack and Pipeline

Final art for the hi-fi studio scene (Release 3). The placeholder in
`themes/cjb-mcm/assets/scene/scene.svg` fixes the composition; the steps below turn it into a
photorealistic image of a real room, split it into parallax layers, and hand it to the site.

## Workflow

| Step | Who | Output |
|---|---|---|
| 1. Generate the full day scene from the layout guide (+ photos of your drum kit and dog) | CJ, Gemini | `day.png` |
| 2. Generate the empty room ("clean plate") from `day.png` | CJ, Gemini edit | `day-plate.png` |
| 3. Build the mask and split into layers: `tools/art/make_layers.sh day` | script | `themes/cjb-mcm/assets/scene/art/day/` |
| 4. Check `day-mask-preview.jpg`; adjust only if something is off | CJ (or Claude) | |
| 5. Night: edit the final `day.png` into night, make its empty room, then `tools/art/make_layers.sh night` | CJ, Gemini edit + script | `themes/cjb-mcm/assets/scene/art/night/` |
| 6. Integrate: swap day and night layers into the scene, switch by the visitor's local time, re-measure hotspots, drum pads and guitar strings (`guitar` in `scene.json`), hero still, OG image | Claude | site changes |

Day and night share **one** mask and one set of hotspots, drum pads and guitar strings, so the night
image must line up with the day image. Make it as an edit of the final `day.png`, never as a fresh
generation. `make_layers.sh night` checks this and stops if night is offset.

Put source files in `design/art/source/` (git-ignored; they are large). Keep every image
**16:9** and at the highest resolution Gemini offers; the script crops/scales to 3840x2160.

Reference files in `design/art/`:
- `layout-guide.png` is the composition to upload to Gemini.
- `layout-guide-labeled.png` is the same with layer names and boxes.
- `mask-template.png` is the default label map the mask script uses to tell objects apart (key colors on black).

## Style guide

- **Look:** a real photograph of a real, lived-in home music studio and office, like an
  architectural interior photo for a design magazine (Dwell, Architectural Digest). Mid-century modern
  furniture, real materials and textures: wood grain, worn rug pile, brushed brass, cymbal
  lathing, drum-head texture, dog fur. Not an illustration, not a 3D/CGI render, no HDR or
  over-processed look, no fisheye.
- **Camera:** full-frame camera, 24mm lens, straight-on and level at about chest height, one-point
  perspective facing the back wall, whole room visible, verticals straight. **f/8 or smaller, everything
  sharp front to back**: no background blur, because blurry edges cut out badly into layers.
- **Light:** natural late-afternoon golden-hour sun through the window; soft warm light with
  realistic soft shadows; the arc lamp on, giving a gentle warm glow over the desk. Balanced exposure:
  the window is bright but not blown out, the corners not too dark.
- **Colors:** natural and true-to-life, warm white balance; keep close to the palette below
  through the actual materials (teak, walnut, mustard wool rug, burnt-orange shell chair, olive plants,
  teal accents).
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

`layout-guide.png` is a flat diagram. Gemini should copy only where things are and how big they
are, never its cartoon look. Every prompt below says so.

Left to right:
- **Bookshelf** (far left): tall teak shelf of colorful books, a small potted plant on top.
- **Guitar** on the wall above the credenza: acoustic, sunburst finish, hanging vertically from a wall hook, six clearly visible strings (it's playable on the site).
- **Credenza**: low teak credenza on tapered legs; **record player** on top (vinyl on the platter), a small teal vase.
- **Window** (center, upper half): large four-pane window, setting sun and rolling olive hills outside.
- **Drum kit** (center floor) on a round mustard rug, bass drum facing the viewer. Matches your real
  kit from `ref-drums.jpg`; without a photo: rack tom, floor tom, snare, hi-hat, crash and ride
  cymbals, burnt-orange shells, cream heads.
- **Framed prints** (upper right wall): three mid-century abstract prints (sun over hills, moon over sea, mountains).
- **Desk** (right): walnut desk on hairpin legs, a slim modern monitor showing abstract code lines,
  a small framed family photo, a burnt-orange Eames-style shell chair, a brass arc floor lamp.
- **Dog** (front left floor): your dog from `ref-dog.jpg` (otherwise a medium tan dog), curled up
  asleep in a round teal dog bed.
- **Foreground**: a large potted snake plant at the bottom-left corner.

Keep clear space around each object (they become separate layers), and keep the floor, wall and
window unobstructed between objects.

## Reference photos (drum kit and dog)

Gemini can match your real drum kit and your dog from photos. Save them in `design/art/source/`
(git-ignored):

- **`ref-drums.jpg`**: the whole kit, straight-on from the front (the audience view), evenly lit,
  with every drum and cymbal visible and nobody playing. Your kit's finish, drum count and cymbal setup
  carry into the art, and the playable pads get re-mapped to match at integration.
- **`ref-dog.jpg`**: the dog side-on or three-quarter, in good light, showing coat colors, markings,
  ears and tail. Any pose works; the art always shows the dog curled up asleep. A second photo of
  the face (`ref-dog-2.jpg`) helps with markings.

Use **Option A** first. If Gemini blends the references badly or drifts from the layout, use **Option B**.

## Step 1: Day scene

### Option A: everything in one prompt (attach 3 images, in this order)

1. `layout-guide.png`
2. `ref-drums.jpg`
3. `ref-dog.jpg` (add `ref-dog-2.jpg` as a 4th image if you have it)

> I've attached reference images. Image 1 is a flat layout diagram: use it only for where each object
> goes and how big it is (same objects, positions, sizes and straight-on camera), and do not copy its
> cartoon style. Image 2 is my real drum kit: show this exact kit, with the same configuration (number
> and placement of drums and cymbals, hardware) and the same shell finish and colors. Image 3 is my
> dog: show this dog, with the same breed, size, coat colors, markings, ears and tail, curled up asleep
> in a round teal dog bed. Keep the dog and drum kit in the positions and sizes from image 1, lit by
> this room's light. Don't copy the photos' backgrounds or camera angles.
> Create a photorealistic photograph of a real, lived-in mid-century modern home music studio and
> office, shot like an architectural interior photo for a design magazine. Full-frame camera, 24mm
> lens, straight-on and level at chest height, one-point perspective facing the back wall, verticals
> straight, f/8, everything sharp from front to back with no background blur. Natural late-afternoon
> golden-hour sunlight through the window, soft realistic shadows, the arc lamp switched on with a
> gentle warm glow, balanced exposure with the window bright but not blown out. Warm, natural colors;
> cream walls, real wood grain, brushed brass.
> Objects, left to right: a tall teak bookshelf filled with real books and a small plant on top; an
> acoustic sunburst guitar hanging on the wall from a hook, six strings clearly visible; a low teak
> credenza on tapered legs with a turntable playing a record and a small teal ceramic vase; a large
> four-pane window looking out on the setting sun over rolling green hills; the drum kit from image 2
> on a round mustard wool rug, bass drum facing the camera; three framed mid-century abstract art
> prints on the wall; a walnut desk on hairpin legs with a slim modern monitor showing a blurred
> code editor, a small framed photo turned slightly away, a burnt-orange Eames-style shell chair and a
> brass arc floor lamp; the dog from image 3 asleep in its bed; a large snake plant in a terracotta pot
> in the bottom-left corner.
> 16:9, no people, no readable text or logos except any logo on the kit's bass drum head, nothing cut
> off at the edges. Not an illustration, not a 3D render, no HDR look.

### Option B: base scene first, then the kit and the dog as edits

More reliable when Gemini struggles with several references at once: each edit changes one object
and leaves the rest alone.

**B1.** Attach only `layout-guide.png`:

> The attached image is a flat layout diagram: use it only for where each object goes and how big it
> is (same objects, positions, sizes and straight-on camera), and do not copy its cartoon style.
> Create a photorealistic photograph of a real, lived-in mid-century modern home music studio and
> office, shot like an architectural interior photo for a design magazine. Full-frame camera, 24mm
> lens, straight-on and level at chest height, one-point perspective facing the back wall, verticals
> straight, f/8, everything sharp from front to back with no background blur. Natural late-afternoon
> golden-hour sunlight through the window, soft realistic shadows, the arc lamp switched on with a
> gentle warm glow, balanced exposure with the window bright but not blown out. Warm, natural colors;
> cream walls, real wood grain, brushed brass.
> Objects, left to right: a tall teak bookshelf filled with real books and a small plant on top; an
> acoustic sunburst guitar hanging on the wall from a hook, six strings clearly visible; a low teak
> credenza on tapered legs with a turntable playing a record and a small teal ceramic vase; a large
> four-pane window looking out on the setting sun over rolling green hills; a drum kit with
> burnt-orange shells and white coated heads (bass drum facing the camera, rack tom, floor tom, snare,
> hi-hat, crash and ride cymbals) on a round mustard wool rug; three framed mid-century abstract art
> prints on the wall; a walnut desk on hairpin legs with a slim modern monitor showing a blurred code
> editor, a small framed photo turned slightly away, a burnt-orange Eames-style shell chair and a
> brass arc floor lamp; a tan dog curled up asleep in a round teal dog bed; a large snake plant in a
> terracotta pot in the bottom-left corner.
> 16:9, no people, no readable text or logos, nothing cut off at the edges. Not an illustration, not
> a 3D render, no HDR look.

**B2.** Attach the B1 result, then `ref-drums.jpg`:

> Edit the first image. Replace only the drum kit with a kit that matches my real drum kit in the
> second image: same configuration (number and placement of drums and cymbals, hardware) and the
> same shell finish and colors. Keep it on the mustard rug, in the same position and about the same
> size, facing the camera, photorealistic and lit by the same golden-hour light with matching shadows
> on the rug. Change nothing else in the image.

**B3.** Attach the B2 result, then `ref-dog.jpg` (and `ref-dog-2.jpg`):

> Edit the first image. Replace only the sleeping dog with my dog from the other attached photo(s):
> same breed, size, coat colors, markings, ears and tail. Keep the dog curled up asleep in the round
> teal dog bed, in the same position and size, photorealistic and lit by the same golden-hour light
> with matching shadows. Change nothing else in the image.

### Iterating (either option)
- Fix one thing per turn ("keep everything identical, but make the hi-hat ...").
- Check the kit against your photo: drum and cymbal count, which side the hi-hat and floor tom are on,
  stands that float or merge. Check the dog's markings and anatomy.
- Other common AI mistakes: guitar strings or frets that don't line up, warped hairpin legs,
  garbled text on the monitor (keep it blurred), a "plastic" CGI sheen, blurred background.
- If it drifts toward illustration, add "Photograph, not illustration." If it gets too glossy, add
  "natural light, slight film grain, documentary interior photo".
- If the layout drifts, re-attach `layout-guide.png` and say "match this layout exactly".
- A kit bigger than the placeholder (extra toms or cymbals) is fine as long as it stays on the rug;
  if the mask preview later cuts off an outer cymbal, rerun with `--margin 0.06`.

## Step 2: Clean plate (edit the final `day.png`)

> Edit this image: remove the bookshelf, the plant on top of it, the guitar, credenza, turntable,
> vase, drum kit, drum stool and rug, the three framed prints, desk, monitor, keyboard, mouse, router
> and cables, photo frame, chair, floor lamp, dog and dog bed, and the snake plant. Leave only the
> empty room: walls, window with the sunset view, wooden floor and baseboard. Do not redraw anything
> that stays: keep the baseboard exactly as it is (same color, height, profile and position, a thin
> white baseboard, not wood or a taller molding), and keep the walls, window, window frame, sunset
> view and floorboards unchanged. Keep all of the lighting exactly as in the original: the sunlight
> and sun patch on the floor, the warm lamp glow on the wall and floor where the lamp was (even
> though the lamp is removed), the monitor's glow on the wall, and every shadow and highlight on the
> walls and floor.
> Keep the colors, film grain, perspective and camera exactly the same. Only fill in the areas that
> were hidden behind removed objects, continuing the wall, baseboard and wood grain seamlessly.
> Photorealistic.

Check by flipping between it and `day.png`: the window, baseboard and floor line must not move, the
baseboard must look the same (Gemini sometimes turns a white baseboard into a wooden one), and the
wall and floor colors should match wherever there was no object. If the baseboard changed anyway,
fix it with `tools/art/patch_band.py` (see "Baseboard redrawn in the empty room" below).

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

### Baseboard (or other long horizontal feature) redrawn in the empty room

Gemini sometimes redraws the baseboard when it empties the room, for example a thin white one comes back
as a tall wooden one. Where legs and stands meet the floor, the cutouts then show the scene's baseboard
next to the plate's. Rebuild that strip of the plate from the scene (it repeats the nearest clear
stretch behind objects), then rerun the split:

```bash
python3 tools/art/patch_band.py --master design/art/source/day.png \
  --plate design/art/source/day-plate.png --mask design/art/source/day-mask.png \
  --band 714,745 --out design/art/source/day-plate.png
tools/art/make_layers.sh day
```

`--band` is the strip's top and bottom in scene units (1600x900); widen it until it covers both
versions of the baseboard. Run it again after re-copying a plate from Downloads.

### Thin dark parts (hairpin and chair legs)

Very thin objects can't be cut out cleanly with a hard edge: their cutout carries a sliver of wall or
of the desk's shadow, which shows as a dark halo when the layers shift. `tools/art/split-options.txt`
lists boxes (scene units) where `split_layers.py` instead soft-mattes dark, unsaturated pixels against
the local background, so legs keep their exact shape and the shadow stays on the wall. A box marked
`:all` also covers coloured pixels, for a floor strip where only dark legs stand. `make_layers.sh`
applies the file to both scenes. Add a line if another object needs it, for example a lamp pole.

### Gemini label map (recommended for photographic art)

Photos need it: Gemini repaints the floorboards and the light when it makes the empty room, so the
day/plate difference alone picks up patches of floor and wall. With a label map, `auto_mask.py`
switches to label mode: each layer is its Gemini silhouette, aligned automatically, with edges
trimmed against the empty room so cutouts don't carry a rim of wall. `make_layers.sh day` uses
`design/art/source/day-labels.png` automatically when it exists.

If the label map leaves an object out, add it with a box in scene units (1600x900), e.g. the plant on
top of the bookshelf: `tools/art/make_layers.sh day --remask --add shelf:100,120,110,105`.

Have Gemini trace the actual art:

> Edit this image: replace every object with a flat, solid color silhouette of exactly its shape, on a
> pure black background (#000000), no shading, no outlines, no texture, sharp edges. Use exactly these
> colors: bookshelf (with its plant) #FF0000; guitar #FFFF00; credenza and vase #00FF00; record player
> #0000FF; the three framed prints #FF00FF; drum kit with stands and the rug #00FFFF; desk, monitor,
> chair and floor lamp #FF8000; family photo frame #8000FF; dog and dog bed #00FF80; potted plant
> bottom-left #FF0080. Walls, window and floor become black.

Save it as `design/art/source/day-labels.png`, then rebuild: `tools/art/make_layers.sh day --remask`.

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

## Step 5: Night scene

The site shows the night version from evening to early morning in the visitor's local time
(see Step 6).

**5a. Night image.** Attach your **final** `day.png` (after any kit and dog edits):

> Edit this image: the same room at night. Change only the light and the view outside the window;
> do not redraw anything else. Keep every object, its shape, position and size, and the camera
> exactly the same. Keep the architecture unchanged: the same thin white baseboard (same color,
> height, profile and position, not wood), the same walls, window and window frame, and the same
> floorboards. Outside the window: deep blue night sky, a moon and a few stars, dark hills. Inside:
> the brass arc lamp is on and casts a warm pool of light on the wall and floor around the desk; the
> monitor glows; a soft warm glow near the record player; the rest of the room in soft, dim shadow.
> Keep it a realistic photograph with the same lens, perspective and sharpness; natural night
> exposure, not too dark.

Save it as `design/art/source/night.png`.

**Already have a night image?** Save it as `night.png` and check that it lines up:

```bash
python3 tools/art/check_alignment.py design/art/source/day.png design/art/source/night.png
```

If it reports an offset, or it was generated separately rather than as an edit of the final day
image, redo it with the 5a prompt. A night image that doesn't line up would put the drum pads, guitar
strings and clickable areas in the wrong places at night.

**5b. Night empty room.** Attach `night.png`:

> Edit this image: remove the bookshelf, the plant on top of it, the guitar, credenza, turntable,
> vase, drum kit, drum stool and rug, the three framed prints, desk, monitor, keyboard, mouse, router
> and cables, photo frame, chair, floor lamp, dog and dog bed, and the snake plant. Leave only the
> empty room at night: walls, window with the night sky and moon, wooden floor and baseboard. Do not
> redraw anything that stays: keep the baseboard exactly as it is (same color, height, profile and
> position, a thin white baseboard, not wood or a taller molding), and keep the walls, window, window
> frame, night sky and floorboards unchanged. Keep all of the night lighting exactly as in the
> original: the warm lamp glow on the wall and floor where the lamp was (even though the lamp is
> removed), the monitor's and record player's glow on the wall, and every shadow on the walls and
> floor. Keep the colors, film grain, perspective and camera exactly the same. Only fill in the areas
> that were hidden behind removed objects, continuing the wall, baseboard and wood grain seamlessly.
> Photorealistic.

Check it the same way as the day empty room: the baseboard, window and floor line must match
`night.png`, and so must the glow on the wall.

Save it as `design/art/source/night-plate.png`.

**5c. Split.**

```bash
tools/art/make_layers.sh night
```

It checks both night images against `day.png`, then splits with `day-mask.png` (no new mask), so
night layers line up exactly with day. Run Step 3 (day) first.

## Step 6: Integration (Claude)

- Day and night layers go into the scene; the site picks one from the visitor's local time
  (night from 7 pm to 6 am by default) and crossfades if the hour changes while the page is open.
- Hotspots, drum pads and guitar strings are re-measured from `layers.json`, and the pads re-mapped to
  your kit's actual drums and cymbals.
- The static home hero and the link-preview (OG) image are made from the flattened day image;
  the static hero also switches to night.
- Parallax is toned down for photo layers, and image sizes are optimized.
