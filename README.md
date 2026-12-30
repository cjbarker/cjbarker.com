# cjbarker.com

Personal website built with [hugo](https://gohugo.io/getting-started/usage/) (extended, v0.123+) using the custom mid-century modern theme `cjb-mcm` for generating and serving https://cjbarker.com

The redesign plan lives in [design/redesign.md](design/redesign.md).

## Drafting Blog Article
```
hugo new blog/my-new-post.md
```
New posts are created as drafts; remove `draft = true` to publish.

## Home Page
The home page intro, tagline and section cards are edited in `content/_index.md`.

## Interactive studio (hi-fi mode)
Desktop visitors get an interactive studio scene by default (AUTO); phones, touch screens, reduced-motion and slow connections get the static site. Visitors can switch with the Hi-Fi / Static / Auto toggle in the header; append `?hifi` or `?static` to any URL to preview a mode without saving it.

- Scene art: photo layers in `themes/cjb-mcm/assets/scene/art/day/` and `night/` (WebP, half and full size, plus `scene.webp` for the static home hero and link-preview image). The site shows night from 7 pm to 6 am in the visitor's local time and crossfades when the hour passes; add `?day` or `?night` to a URL to force one. Rebuild them from the Gemini sources with `tools/art/make_layers.sh day` and `night` (see `design/art-prompts.md`). Without photo art the scene falls back to the placeholder `themes/cjb-mcm/assets/scene/scene.svg`.
- Clickable objects, camera framing, drum pads, guitar strings and layer order: `themes/cjb-mcm/data/scene.json` (coordinates in 1600x900 scene units, measured on the photo).
- Section content opens in a side panel from Hugo's `panel` output format (e.g. `/music/panel.html`).
- Drum sounds: `static/audio/drums/{kick,snare,tom,floortom,hihat,crash,ride}.mp3` (CC0, see `LICENSE.txt` there). Replace any file with your own recording of the same name; if the folder is removed the kit synthesizes hits instead. Keys: A hi-hat, S snare, D tom, F floor tom, J kick, K crash, L ride.
- Record player: click it to play CJ's SoundCloud playlist in a docked "now playing" mini-player (click it again to stop and close) (artwork, title, artist, play/pause, previous/next, seek) that keeps playing while you browse sections. The playlist is `records.playlist` in `scene.json`; SoundCloud's widget loads only on first click, and the player credits SoundCloud with a link to each track as their API terms require. The header's Sound off also pauses the music.
- Guitar: click it to enter guitar mode, then drag across the strings to strum (or keys G, C, D, E for chords and 1–6 for single strings). Sound is synthesized (Karplus-Strong plucked strings), so there are no audio files; string positions are `guitar` in `scene.json`.

## Analytics
[Umami Cloud](https://cloud.umami.is). Set `params.umami.websiteId` in `config.toml`. The script is only included in production builds (`hugo`), not `hugo server`.

## Testing
```bash
hugo server --bind 0.0.0.0 --port 8000 --buildFuture --logLevel debug
```
Access server locally with support of LiveReload request debug enabled: [http://localhost:8000/?debug=LR-verbose](http://localhost:8000/?debug=LR-verbose)


## Deployment
Build the static site via Hugo, which will create directory 'public' for copying contents to hosting endpoint.

```bash
./deploy.sh            # builds with hugo, then syncs public/ to gs://cjbarker.com
./deploy.sh --dry-run  # builds, then lists what would be uploaded or deleted, without changing the bucket
```

Requires the Google Cloud CLI (`gcloud storage`; gsutil is no longer used) and an active `gcloud auth login`.
