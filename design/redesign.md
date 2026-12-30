# cjbarker.com Redesign — Design Doc

Status: **Draft — awaiting confirmation**
Date: 2026-10-29
Branch: `redesign`
Inspiration: [felixrieseberg.com](https://felixrieseberg.com) (interactive room scene + static fallback)

## 1. Goal

Make a memorable personal site that shows creative and technical craft, while a hiring manager or client can still skim roles and expertise in ~10 seconds. The interactive scene is the hook; content must stay skimmable in both modes.

## 2. Concept

A **golden-hour mid-century modern studio / rehearsal room**. Each object in the room is a doorway to a section of the site.

| Object | Opens | Notes |
|---|---|---|
| Mid-century desk with modern computer display | **Tech** (`/tech/`) | |
| Drum kit on rug | **Music** (`/music/`) | Playable drum hits when sound is on |
| Wall of framed prints / camera on tripod | **Photography** (`/photography/`) | Prints show real photos |
| Bookshelf / notebook on credenza | **Blog** (`/blog/`) | List and posts open in panel |
| Framed family photo or LEGO figure on desk | **About** (`/about/`) | |
| Record player on credenza | Extra: SoundCloud / "now playing" | Optional |

**Art direction:** golden-hour light; walnut and teak, mustard, burnt orange, olive and teal; Eames-style chair, tulip lamp, credenza; flat shapes with subtle grain. Day/night by local time is part of Release 3 (see 4.6).

**Update (2026-10-30):** the final scene art is **photorealistic**: a real-looking mid-century home studio photographed straight-on in golden-hour light, with CJ's own drum kit and dog from reference photos. The flat placeholder stays as the layout guide. Since photo layers show seams sooner than flat art, parallax depth gets toned down at integration.

## 3. Two Modes

- **Hi-fi:** interactive 2.5D illustrated scene.
- **Static:** fast, accessible, SEO-friendly site in the same design language.
- **AUTO (default)** picks static when any of these is true:
  - `prefers-reduced-motion`
  - viewport under ~900px or touch-primary
  - `Save-Data` or slow connection
  - no JS or a crawler

  Otherwise it picks hi-fi.
- A visible toggle (HI-FI / STATIC / AUTO) stores a manual choice in `localStorage`.

## 4. Architecture

### 4.1 Platform
- **Keep Hugo** as the content and build engine. Markdown content and URLs stay as they are.
- New theme at `themes/cjb-mcm/`. Switching back to `cjb` is one line in `config.toml` during development. The old theme is removed at the end.
- Evergreen browsers only. Remove jQuery, skel.js, IE shims and Sass libs.

### 4.2 Scene runtime
- **Plain TypeScript** bundled by Hugo Pipes `js.Build` (esbuild). No framework, no Node toolchain.
- Parallax, hover and active states, and camera zoom/pan use CSS transforms and the Web Animations API. GSAP is added only if needed.
- Audio uses the Web Audio API. Off by default with an opt-in toggle. Samples load only after sound is turned on.

### 4.3 Content in the panel
- A custom Hugo output format emits a **fragment** for each page (for example `/music/panel.html`).
- Clicking an object zooms the camera to it, fetches the fragment, slides in the panel, and calls `history.pushState` to set `/music/`.
- A hard load of `/music/` serves the full static page. In hi-fi mode, that page boots the scene already zoomed to the drum kit with the panel open.
- Blog: the bookshelf opens the post list in the panel, and a post replaces the panel content. A "pop out to full page" link goes to the static page.
- Back and forward follow history state; Escape closes the panel.

### 4.4 Scene composition and art spec
- One 16:9 master canvas at 3840×2160, shown with `object-fit: cover`. Focal points stay out of the edge crop zones.
- Each object is a separate transparent layer with a fixed ID: `room-bg`, `shelf`, `guitar`, `credenza`, `record-player`, `prints`, `drums`, `desk`, `family-photo`, `dog`, `foreground`.
- Hotspot polygons and camera targets for each object live in `data/scene.json`.
- Each object has a default state and a hover/active state.

### 4.5 Art pipeline
1. **Phase A:** placeholder geometric SVG art that follows the spec, so the build is never blocked on art.
2. **Phase B (Gemini):** generate the **whole room as one image** from `design/art/layout-guide.png` (consistent light, perspective and grain), then a Gemini edit of it with every object removed (the "clean plate"). A color-keyed mask is built automatically by `tools/art/auto_mask.py` (objects = where the master differs from the plate; layer = nearest object region in the layout, or in an optional Gemini label map) and `tools/art/split_layers.py` cuts one transparent layer per object plus the plate. `tools/art/make_layers.sh day|night` runs both; no hand-painted mask needed. This replaces the earlier plan of generating each object separately.
3. **Night version:** a Gemini edit of the final day master, so the same mask splits it; `tools/art/check_alignment.py` (run by `make_layers.sh night`) stops if night doesn't line up with day.
4. Prompts, palette, mask key colors and commands: `design/art-prompts.md`.

Scene contents added 2026-10-30: a dog asleep in its bed (`dog` layer, decorative) and a guitar on the wall (`guitar` layer). The guitar is a second playable instrument: clicking it enters a guitar mode (camera zoom, six strings, chord bar G/C/D/Em, keys G C D E and 1–6) where dragging across the body strums; it doesn't open a section, so the URL stays `/`.

### 4.6 Day and night
- Two versions of the scene art: `art/day/` and `art/night/`, split with the same mask so every layer,
  hotspot, drum pad and guitar string lines up in both.
- The visitor's **local time** picks the version: night from 19:00 to 06:00 by default, day otherwise.
  The page rechecks once a minute and crossfades if the hour boundary passes while it's open.
- Applies to the hi-fi scene and the static home hero (a small inline script swaps the hero to night;
  no JavaScript = day). Both versions' layers load lazily so only the active one costs bandwidth.

## 5. Static Mode Design

- Same mid-century language: palette, grain texture, illustrated hero (still image from the scene).
- **Typography:** Jost (headings) plus Source Serif 4 (body; switched from Fraunces, whose quirky J and f read poorly in paragraphs), self-hosted as latin-subset WOFF2.
- **Home page:** hero still with the mode toggle, then the intro ("Husband, father, technologist, drummer"), then four section cards (Tech, Music, Photography, Writing) with teasers, then the 3 latest posts, then the footer with social links.
- Section pages keep their current URLs and content.

## 6. Accessibility (baseline, non-negotiable)

- Every hotspot is a real `<button>` with an accessible label. Tab order goes through the objects.
- Visible focus rings drawn on the art.
- The panel traps focus while open. Escape closes it and returns focus to the object.
- A "Skip to content / switch to static" link is the first focusable element.
- Reduced-motion preference is respected in both modes.

## 7. Performance Budgets

| Mode | Budget |
|---|---|
| Hi-fi | ≤ 400 KB JS+CSS; ~1.2 MB art (AVIF/WebP, responsive); LCP < 2.5s on a mid-range laptop; INP < 200ms; audio lazy-loaded |
| Static | ≤ 100 KB excluding images; Lighthouse ≥ 95 |

Checked with Lighthouse from a local script.

## 8. Housekeeping (in scope)

- **Analytics:** replace the dead Universal Analytics ID (`UA-121284024-1`) with **Umami Cloud** (free tier).
- Fix `params.description` ("The last theme you'll ever need. Maybe."). CJ supplies the new copy.
- Per-page Open Graph and Twitter cards, with a default OG image cropped from the scene art.
- RSS link and sitemap (Hugo built-ins).
- Review social links (Twitter/X, GitLab may be stale). CJ confirms during the build.

## 9. Out of Scope

- Hosting changes (GCS bucket and `deploy.sh` stay as they are).
- Content rewrites and IA restructuring.
- Real-time 3D (possible future upgrade from 2.5D).
- Commissioned illustration (possible future replacement for AI art).

## 10. Rollout

Work happens on the `redesign` branch.

1. **Release 1 — Static redesign:** new `cjb-mcm` theme in static mode only, typography, home page, Umami, metadata and housekeeping. Ship.
2. **Release 2 — Hi-fi scene with placeholder art:** scene runtime, hotspots, panel fragments, history routing, AUTO/toggle, accessibility, audio. **Decision (2026-10-30):** goes live for everyone via AUTO as soon as it ships, placeholder art included. Drum audio uses CC0 one-shots from Karoryfer "Big Rusty Drums" (`static/audio/drums/`), replaceable with CJ's own recordings under the same file names; the kit synthesizes hits if the files are absent.
3. **Release 3 — Final art:** AI art pipeline replaces the placeholders with day and night versions switched by local time, the static hero still is updated, and the OG image is cut.
4. **Stretch:** a retro OS window on the computer screen for Tech. (Record-player "now playing" shipped: a docked SoundCloud-driven mini-player in hi-fi mode.)

## 11. Open Inputs Needed from CJ

- New site description copy.
- Confirmed list of social links.
- Umami Cloud account and website ID.
