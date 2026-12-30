// Scene artwork: the photo layers (day and night versions, from tools/art/make_layers.sh) or,
// when there are none, the placeholder SVG. Either way the stage gets one element per layer,
// positioned in scene units, so hover glow and parallax work the same.

type Rect = [number, number, number, number];

export interface ArtLayer {
  name: string;
  rect: Rect;
  lo: string; // half-size WebP, loaded first
  hi: string; // full-size WebP, loaded when the camera zooms in
}

/** Photo layers per scene name ("day", "night"), back to front. */
export type ArtSet = Record<string, ArtLayer[]>;

export interface Artwork {
  el: Element;
  layer(name: string): Element | null;
  /** Swap to full-size images (photos only); safe to call repeatedly. */
  upgrade(): void;
  /** Resolves once the images have decoded (or failed). */
  ready(): Promise<void>;
}

/** "night" from 19:00 to 06:00 local time, else "day". ?day / ?night in the URL override. */
export function sceneForNow(): "day" | "night" {
  const q = new URLSearchParams(location.search);
  if (q.has("night")) return "night";
  if (q.has("day")) return "day";
  const h = new Date().getHours();
  return h >= 19 || h < 6 ? "night" : "day";
}

function place(el: HTMLElement, [x, y, w, h]: Rect): void {
  Object.assign(el.style, { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` });
}

export function photoArt(layers: ArtLayer[], depth: Map<string, number>, full = false): Artwork {
  const el = document.createElement("div");
  el.className = "scene-art";
  el.setAttribute("aria-hidden", "true");
  const imgs = new Map<string, HTMLImageElement>();
  let upgraded = full;
  for (const l of layers) {
    const img = new Image();
    img.className = "scene-art__layer";
    img.alt = "";
    img.decoding = "async";
    img.draggable = false;
    img.src = full ? l.hi : l.lo;
    img.dataset.layer = l.name;
    place(img, l.rect);
    img.style.setProperty("--depth", String(depth.get(l.name) ?? 0));
    el.append(img);
    imgs.set(l.name, img);
  }
  return {
    el,
    layer: (name) => imgs.get(name) ?? null,
    upgrade() {
      if (upgraded) return;
      upgraded = true;
      for (const l of layers) {
        const hi = new Image();
        hi.src = l.hi;
        // Swap only once decoded, so the layer never flashes empty.
        hi.decode()
          .then(() => {
            const img = imgs.get(l.name);
            if (img) img.src = l.hi;
          })
          .catch(() => {});
      }
    },
    ready: () => Promise.all([...imgs.values()].map((i) => i.decode().catch(() => {}))).then(() => {}),
  };
}

export function svgArt(svg: SVGSVGElement, width: number, height: number, depth: Map<string, number>): Artwork {
  svg.removeAttribute("class");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("width", String(width));
  svg.setAttribute("height", String(height));
  for (const [id, d] of depth) {
    svg.querySelector<SVGGElement>(`#${id}`)?.style.setProperty("--depth", String(d));
  }
  return {
    el: svg,
    layer: (name) => svg.querySelector(`#${name}`),
    upgrade() {},
    ready: () => Promise.resolve(),
  };
}
