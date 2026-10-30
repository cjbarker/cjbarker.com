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

- Scene art: `themes/cjb-mcm/assets/scene/scene.svg` (one `<g id>` per object layer).
- Clickable objects, camera framing and drum pads: `themes/cjb-mcm/data/scene.json` (coordinates in the SVG's 1600x900 units).
- Section content opens in a side panel from Hugo's `panel` output format (e.g. `/music/panel.html`).
- Drum sounds: `static/audio/drums/{kick,snare,tom,floortom,hihat,crash,ride}.mp3` (CC0, see `LICENSE.txt` there). Replace any file with your own recording of the same name; if the folder is removed the kit synthesizes hits instead. Keys: A hi-hat, S snare, D tom, F floor tom, J kick, K crash, L ride.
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
hugo
./deploy.sh
```
