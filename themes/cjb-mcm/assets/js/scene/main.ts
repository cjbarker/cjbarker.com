// Hi-fi studio scene. Loaded only when mode-boot picks hi-fi.
// The illustration sits on a fixed 1600x900 "stage" scaled to cover the viewport; hotspots are
// positioned in the same units so they stay aligned while the camera zooms. Section content is
// shown in a side panel: on first load it is the page's own <main>, afterwards the Hugo
// "panel" output (e.g. /music/panel.html) fetched on navigation, with history kept in sync.
// Objects with `play` instead of `url` (the guitar) enter an instrument mode rather than a section.

// @ts-ignore -- provided by Hugo js.Build params
import * as params from "@params";
import { type ArtSet, type Artwork, photoArt, sceneForNow, svgArt } from "./art";
import { disableSound, enableSound, output, soundOn } from "./audio";
import { DrumKit } from "./drums";
import { CHORDS, Guitar } from "./guitar";
import { RecordPlayer } from "./records";
import { initLightbox } from "../lightbox";

type Rect = [number, number, number, number];

interface SceneObject {
  id: string;
  layer: string;
  label: string;
  hint: string;
  url?: string;
  play?: "guitar" | "records";
  external?: boolean;
  rect: Rect;
  focus?: Rect;
  depth: number;
}

interface Pad {
  id: string;
  label: string;
  key: string;
  rect: Rect;
}

interface SceneData {
  width: number;
  height: number;
  objects: SceneObject[];
  pads: Pad[];
  depthLayers: Record<string, number>;
  guitar: { nut: [number, number, number]; bridge: [number, number, number]; zone: Rect };
  records?: { playlist: string; profile: string; platter: [number, number, number, number] };
}

const MAX_ZOOM = 2.6; // relative to the cover scale
const HIRES_AT = 1.25; // device px per scene unit above which the full-size photo layers load
const SCENE_CHECK_MS = 60_000; // how often to check whether day/night should switch
const SVG_NS = "http://www.w3.org/2000/svg";
const root = document.documentElement;
const data = params.scene as SceneData;
const W = data.width;
const H = data.height;
const internal = data.objects.filter((o) => o.url && !o.external);

function toStatic(err?: unknown): void {
  if (err) console.error("Scene failed, falling back to static", err);
  root.classList.remove("scene-ready");
  root.setAttribute("data-mode", "static");
}

function place(el: HTMLElement, [x, y, w, h]: Rect): void {
  Object.assign(el.style, { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` });
}

async function loadSvg(url: string): Promise<SVGSVGElement> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`scene svg ${res.status}`);
  const doc = new DOMParser().parseFromString(await res.text(), "image/svg+xml");
  if (doc.documentElement.nodeName !== "svg") throw new Error("scene svg did not parse");
  return document.importNode(doc.documentElement, true) as unknown as SVGSVGElement;
}

function objectFor(path: string): SceneObject | null {
  let best: SceneObject | null = null;
  for (const o of internal) {
    if (path.startsWith(o.url!) && (!best || o.url!.length > best.url!.length)) best = o;
  }
  return best;
}

async function boot(): Promise<void> {
  // Parallax depth per layer: objects carry their own, plus walls/furniture in depthLayers.
  const depth = new Map<string, number>(Object.entries(data.depthLayers));
  for (const o of data.objects) depth.set(o.layer, o.depth);

  // Photo art when the site has it (day or night by local time), else the placeholder SVG.
  const art = (params.art ?? {}) as ArtSet;
  const photos = !!art.day?.length;
  let sceneName = photos && art[sceneForNow()]?.length ? sceneForNow() : "day";
  let artwork: Artwork;
  if (photos) {
    artwork = photoArt(art[sceneName], depth);
    // Wait for the images briefly so the room doesn't pop in layer by layer.
    await Promise.race([artwork.ready(), new Promise((r) => setTimeout(r, 2500))]);
  } else {
    artwork = svgArt(await loadSvg(params.svgUrl), W, H, depth);
  }
  // The boot script may have timed out and switched to static while we were loading.
  if (root.getAttribute("data-mode") !== "hifi") return;

  const header = document.querySelector<HTMLElement>(".site-header")!;
  const main = document.getElementById("main")!;
  const footer = document.querySelector<HTMLElement>(".site-footer");
  const homeTitle = document.querySelector(".site-header__name")?.textContent?.trim() || document.title;
  const drums = new DrumKit(params.samples, data.pads.map((p) => p.id));

  // ---- DOM -------------------------------------------------------------------------------
  const viewport = document.createElement("div");
  viewport.className = "scene-viewport";
  viewport.setAttribute("role", "region");
  viewport.setAttribute("aria-label", "Interactive studio. Choose an object to open a section.");

  const stage = document.createElement("div");
  stage.className = photos ? "scene-stage is-photo" : "scene-stage";
  stage.append(artwork.el);

  const hotspots = new Map<string, HTMLElement>();
  const spotLayer = document.createElement("div");
  spotLayer.className = "scene-hotspots";
  for (const o of data.objects) {
    let a: HTMLElement;
    if (o.play) {
      const b = document.createElement("button");
      b.type = "button";
      b.addEventListener("click", () => (o.play === "records" ? records?.activate() : playInstrument(o)));
      a = b;
    } else {
      const link = document.createElement("a");
      link.href = o.url!;
      if (o.external) {
        link.target = "_blank";
        link.rel = "noopener";
      }
      a = link;
    }
    a.className = "hotspot";
    a.dataset.object = o.id;
    a.style.setProperty("--depth", String(o.depth));
    a.setAttribute("aria-label", `${o.label} (${o.hint})${o.external ? ", opens in a new tab" : ""}`);
    const label = document.createElement("span");
    label.className = "hotspot__label";
    label.textContent = o.label;
    a.append(label);
    place(a, o.rect);
    // Look the layer up each time: the day/night switch replaces the artwork.
    const hot = (on: boolean) => artwork.layer(o.layer)?.classList.toggle("is-hot", on);
    a.addEventListener("pointerenter", () => hot(true));
    a.addEventListener("pointerleave", () => hot(false));
    a.addEventListener("focus", () => hot(true));
    a.addEventListener("blur", () => hot(false));
    hotspots.set(o.id, a);
    spotLayer.append(a);
  }

  const padLayer = document.createElement("div");
  padLayer.className = "scene-pads";
  padLayer.hidden = true;
  const pads = new Map<string, HTMLButtonElement>();
  for (const p of data.pads) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pad";
    b.dataset.pad = p.id;
    b.setAttribute("aria-label", `${p.label}, key ${p.key.toUpperCase()}`);
    const kbd = document.createElement("kbd");
    kbd.textContent = p.key.toUpperCase();
    b.append(kbd);
    place(b, p.rect);
    b.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      void hit(p.id);
    });
    b.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        void hit(p.id);
      }
    });
    pads.set(p.id, b);
    padLayer.append(b);
  }
  // Guitar: strings drawn over the art, an invisible strum zone over the body, and a chord bar.
  const guitar = new Guitar();
  const guitarLayer = document.createElement("div");
  guitarLayer.className = "scene-guitar";
  guitarLayer.hidden = true;
  const stringSvg = document.createElementNS(SVG_NS, "svg");
  stringSvg.setAttribute("class", "scene-strings");
  stringSvg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  stringSvg.setAttribute("width", String(W));
  stringSvg.setAttribute("height", String(H));
  stringSvg.setAttribute("aria-hidden", "true");
  const { nut, bridge, zone: zoneRect } = data.guitar;
  const strings = Array.from({ length: 6 }, (_, i) => {
    const t = i / 5; // 0 = low E (left as it hangs facing us)
    const line = document.createElementNS(SVG_NS, "line");
    line.setAttribute("x1", String(nut[0] + (nut[1] - nut[0]) * t));
    line.setAttribute("y1", String(nut[2]));
    line.setAttribute("x2", String(bridge[0] + (bridge[1] - bridge[0]) * t));
    line.setAttribute("y2", String(bridge[2]));
    line.style.setProperty("--gauge", String(1.5 - i * 0.18));
    stringSvg.append(line);
    return line;
  });
  const zone = document.createElement("div");
  zone.className = "strum-zone";
  zone.setAttribute("aria-hidden", "true");
  place(zone, zoneRect);
  guitarLayer.append(stringSvg, zone);
  stage.append(spotLayer, padLayer, guitarLayer);

  // Record player: docked mini-player; a sheen spins on the record while music plays.
  let records: RecordPlayer | null = null;
  if (data.records) {
    const [cx, cy, rx, ry] = data.records.platter;
    const spin = document.createElement("div");
    spin.className = "record-spin";
    spin.setAttribute("aria-hidden", "true");
    Object.assign(spin.style, { left: `${cx - rx}px`, top: `${cy - ry}px`, width: `${rx * 2}px`, height: `${ry * 2}px` });
    spin.style.setProperty("--squash", String(ry / rx));
    spin.style.setProperty("--depth", String(depth.get("record-player") ?? 0));
    spin.append(document.createElement("span"));
    stage.append(spin);
    records = new RecordPlayer({
      playlist: data.records.playlist,
      profile: data.records.profile,
      onOpenChange: (open) => {
        // The turntable's label says what the next click does.
        const spot = hotspots.get("record-player");
        const o = data.objects.find((x) => x.id === "record-player");
        if (!spot || !o) return;
        const label = open ? "Stop music" : o.label;
        spot.querySelector(".hotspot__label")!.textContent = label;
        spot.setAttribute("aria-label", `${label} (${o.hint})`);
      },
      onPlayingChange: (on) => {
        stage.classList.toggle("records-playing", on);
        if (on && !soundOn()) {
          // Music counts as sound: show the header toggle as on, so "Sound off" stops it.
          void enableSound().then(() => setSound(true));
        }
      },
    });
  }

  const bar = document.createElement("div");
  bar.className = "instrument-bar";
  bar.setAttribute("role", "group");
  bar.setAttribute("aria-label", "Guitar");
  bar.hidden = true;
  const barHint = document.createElement("p");
  barHint.className = "instrument-bar__hint";
  barHint.textContent = "Drag across the strings to strum · keys G C D E, 1–6";
  const chordButtons = new Map<string, HTMLButtonElement>();
  const chordGroup = document.createElement("div");
  chordGroup.className = "instrument-bar__chords";
  for (const name of Object.keys(CHORDS)) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = name;
    b.setAttribute("aria-label", `Strum ${name}`);
    b.addEventListener("click", () => void strumChord(name));
    chordButtons.set(name, b);
    chordGroup.append(b);
  }
  const back = document.createElement("button");
  back.type = "button";
  back.className = "instrument-bar__back";
  back.textContent = "Back to the studio";
  back.addEventListener("click", () => leaveInstrument());
  bar.append(barHint, chordGroup, back);

  const hint = document.createElement("p");
  hint.className = "scene-hint";
  hint.textContent = "Explore the studio: pick an object, or press Tab.";
  const copyright = document.createElement("p");
  copyright.className = "scene-copyright";
  copyright.textContent = `© ${new Date().getFullYear()} CJ Barker`;
  viewport.append(stage, hint, bar, copyright);

  const panel = document.createElement("aside");
  panel.className = "scene-panel";
  panel.setAttribute("aria-label", "Section");
  panel.hidden = true;
  const close = document.createElement("button");
  close.type = "button";
  close.className = "scene-panel__close";
  close.setAttribute("aria-label", "Close and return to the studio");
  close.textContent = "×";
  const body = document.createElement("div");
  body.className = "scene-panel__body";
  panel.append(close, body);

  const sound = document.createElement("button");
  sound.type = "button";
  sound.className = "sound-toggle";
  sound.setAttribute("aria-pressed", "false");
  sound.textContent = "Sound off";
  header.querySelector(".mode-toggle")?.before(sound);

  const skip = document.querySelector<HTMLAnchorElement>(".skip-link");
  if (skip) {
    skip.textContent = "Switch to the static site";
    skip.setAttribute("data-mode-set", "static");
  }

  header.after(viewport, panel);
  if (records) panel.after(records.dock);

  // ---- Camera ----------------------------------------------------------------------------
  let focused: SceneObject | null = null;
  let hires = false; // once the full-size layers are in use, keep using them

  const camera = () => {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const cover = Math.max(vw / W, vh / H);
    let k = cover;
    let x = (vw - W * k) / 2;
    let y = (vh - H * k) / 2;
    if (focused) {
      const [rx, ry, rw, rh] = focused.focus ?? focused.rect;
      const wide = vw >= 900;
      const top = header.offsetHeight;
      const right = wide && !panel.hidden ? panel.offsetWidth : 0;
      const sheet = !wide && !panel.hidden ? panel.offsetHeight : 0; // bottom sheet on narrow screens
      // Center the object above the sheet or the instrument bar; only the sheet hides the stage edge.
      const bottom = sheet || (bar.hidden ? 0 : bar.offsetHeight + 32);
      const aw = vw - right;
      const ah = vh - top - bottom;
      k = Math.max(cover, Math.min(cover * MAX_ZOOM, (0.8 * aw) / rw, (0.75 * ah) / rh));
      x = aw / 2 - (rx + rw / 2) * k;
      y = top + ah / 2 - (ry + rh / 2) * k;
      // Keep the stage covering the visible area; it may slide under the panel, which hides that part anyway.
      x = Math.min(0, Math.max(aw - W * k, x));
      y = Math.min(0, Math.max(vh - sheet - H * k, y));
    }
    stage.style.transform = `translate(${x}px, ${y}px) scale(${k})`;
    stage.style.setProperty("--k", String(k));
    if (k * window.devicePixelRatio > HIRES_AT) {
      hires = true;
      artwork.upgrade();
    }
  };

  const setFocus = (o: SceneObject | null) => {
    focused = o;
    for (const [id, a] of hotspots) a.classList.toggle("is-current", id === o?.id);
    padLayer.hidden = o?.id !== "drums";
    guitarLayer.hidden = bar.hidden = o?.play !== "guitar";
    if (o?.id === "drums") preloadDrums();
    viewport.classList.toggle("is-focused", !!o);
    stage.style.setProperty("--px", "0");
    stage.style.setProperty("--py", "0");
    camera();
  };

  // ---- Parallax --------------------------------------------------------------------------
  let frame = 0;
  viewport.addEventListener("pointermove", (e) => {
    if (focused || e.pointerType !== "mouse" || frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      stage.style.setProperty("--px", ((e.clientX / window.innerWidth) * 2 - 1).toFixed(3));
      stage.style.setProperty("--py", ((e.clientY / window.innerHeight) * 2 - 1).toFixed(3));
    });
  });

  // ---- Panel + routing -------------------------------------------------------------------
  let lastSpot: HTMLElement | null = null;
  let navToken = 0;

  const updateNav = (path: string) => {
    header.querySelectorAll<HTMLAnchorElement>(".nav a").forEach((a) => {
      const p = new URL(a.href).pathname;
      if (path.startsWith(p)) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
  };

  let panelPath = location.pathname; // the page currently shown in the panel

  /** The element a #hash points to inside the panel: by id, or by an old-style <a name>. */
  const anchorFor = (hash: string): HTMLElement | null => {
    const name = decodeURIComponent(hash.replace(/^#/, ""));
    if (!name) return null;
    const q = CSS.escape(name);
    return body.querySelector<HTMLElement>(`[id="${q}"], a[name="${q}"]`);
  };

  const scrollToHash = (hash: string): boolean => {
    const target = anchorFor(hash);
    if (target) target.scrollIntoView({ block: "start" });
    else if (!hash) body.scrollTop = 0;
    return !!target;
  };

  const openPanel = (content: Node, title: string, hash = "") => {
    body.replaceChildren(content);
    if (footer) body.append(footer);
    panel.hidden = false;
    hint.hidden = true;
    requestAnimationFrame(() => panel.classList.add("is-open"));
    document.title = title;
    body.scrollTop = 0;
    initLightbox(body);
    const found = scrollToHash(hash);
    const h1 = body.querySelector<HTMLElement>("h1");
    if (h1) {
      h1.tabIndex = -1;
      h1.focus({ preventScroll: found });
    }
  };

  const closePanel = () => {
    panel.classList.remove("is-open");
    panel.hidden = true;
    document.title = homeTitle;
    lastSpot?.focus({ preventScroll: true });
  };

  const go = async (path: string, push: boolean, hash = "") => {
    const token = ++navToken;
    // Same page already in the panel (in-page anchor, or Back/Forward between its anchors): just scroll.
    if (path !== "/" && path === panelPath && !panel.hidden) {
      if (push) history.pushState(null, "", path + hash);
      scrollToHash(hash);
      return;
    }
    if (path === "/") {
      panelPath = "/";
      if (push) history.pushState(null, "", "/");
      closePanel();
      setFocus(null);
      updateNav(path);
      return;
    }
    let html: string;
    try {
      const res = await fetch(`${path}panel.html`);
      if (!res.ok) throw new Error(String(res.status));
      html = await res.text();
    } catch {
      location.href = path + hash; // no panel version (e.g. tag pages): load the page normally
      return;
    }
    if (token !== navToken) return;
    const frag = new DOMParser().parseFromString(html, "text/html").querySelector<HTMLElement>(".panel-doc");
    if (!frag) {
      location.href = path + hash;
      return;
    }
    if (push) history.pushState(null, "", path + hash);
    panelPath = path;
    openPanel(document.importNode(frag, true), frag.dataset.title || homeTitle, hash);
    setFocus(objectFor(path) ?? focused);
    updateNav(path);
  };

  document.addEventListener("click", (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = (e.target as Element).closest?.("a[href]") as HTMLAnchorElement | null;
    if (!a || a.hasAttribute("data-mode-set") || a.hasAttribute("download")) return;
    if (a.target && a.target !== "_self") return;
    const url = new URL(a.href, location.href);
    if (url.origin !== location.origin || !url.pathname.endsWith("/")) return;
    e.preventDefault();
    if (a.classList.contains("hotspot")) lastSpot = a;
    void go(url.pathname, true, url.hash);
  });

  close.addEventListener("click", () => void go("/", true));
  // The browser fires hashchange (not popstate) for some anchor navigations, e.g. editing the URL.
  window.addEventListener("hashchange", () => {
    if (location.pathname === panelPath) scrollToHash(location.hash);
  });
  window.addEventListener("popstate", () => void go(location.pathname, false, location.hash));
  window.addEventListener("resize", camera);

  // ---- Sound + instruments ---------------------------------------------------------------
  const setSound = (on: boolean) => {
    sound.setAttribute("aria-pressed", String(on));
    sound.textContent = on ? "Sound on" : "Sound off";
  };

  function preloadDrums(): void {
    const audio = output();
    if (audio) drums.load(audio.ctx);
  }

  const ensureSound = async () => {
    if (soundOn()) return;
    await enableSound();
    setSound(true);
    if (focused?.id === "drums") preloadDrums();
  };

  sound.addEventListener("click", async () => {
    if (soundOn()) {
      disableSound();
      setSound(false);
      records?.pause();
    } else {
      await ensureSound();
    }
  });

  const flash = (el: Element | undefined, cls: string) => {
    if (!el) return;
    el.classList.remove(cls);
    void (el as HTMLElement).getBoundingClientRect(); // restart the animation
    el.classList.add(cls);
  };

  const hit = async (id: string) => {
    await ensureSound();
    drums.play(id);
    flash(pads.get(id), "is-hit");
  };

  /** Pluck a string; strums skip strings the chord mutes, single plucks (`force`) play them open. */
  const ring = (string: number, force = false) => {
    if (!force && guitar.isMuted(string)) return;
    guitar.pluck(string);
    flash(strings[string], "is-plucked");
  };

  async function strumChord(name: string): Promise<void> {
    await ensureSound();
    guitar.chord = name;
    for (const [n, b] of chordButtons) b.setAttribute("aria-pressed", String(n === name));
    guitar.strum().forEach((s, i) => setTimeout(() => flash(strings[s], "is-plucked"), i * 18));
  }
  for (const [n, b] of chordButtons) b.setAttribute("aria-pressed", String(n === guitar.chord));

  // Strum by dragging across the body: every string band the pointer crosses is plucked.
  let lastBand: number | null = null;
  const bandAt = (clientX: number) => {
    const r = zone.getBoundingClientRect();
    return Math.min(5, Math.max(0, Math.floor(((clientX - r.left) / r.width) * 6)));
  };
  zone.addEventListener("pointerdown", async (e) => {
    e.preventDefault();
    zone.setPointerCapture(e.pointerId);
    lastBand = bandAt(e.clientX);
    await ensureSound();
    if (lastBand !== null) ring(lastBand);
  });
  zone.addEventListener("pointermove", (e) => {
    if (lastBand === null) return;
    const band = bandAt(e.clientX);
    if (band === lastBand) return;
    const step = band > lastBand ? 1 : -1;
    for (let s = lastBand + step; ; s += step) {
      ring(s);
      if (s === band) break;
    }
    lastBand = band;
  });
  const endStrum = () => {
    lastBand = null;
  };
  zone.addEventListener("pointerup", endStrum);
  zone.addEventListener("pointercancel", endStrum);

  function playInstrument(o: SceneObject): void {
    lastSpot = hotspots.get(o.id) ?? null;
    if (!panel.hidden || location.pathname !== "/") {
      history.pushState(null, "", "/");
      closePanel();
      updateNav("/");
    }
    hint.hidden = true;
    setFocus(o);
    chordButtons.get(guitar.chord)?.focus({ preventScroll: true });
  }

  function leaveInstrument(): void {
    setFocus(null);
    lastSpot?.focus({ preventScroll: true });
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !document.querySelector("dialog[open]")) {
      if (!panel.hidden) void go("/", true);
      else if (focused?.play) leaveInstrument();
      return;
    }
    if (e.repeat || e.metaKey || e.ctrlKey || e.altKey) return;
    const t = e.target as HTMLElement;
    if (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
    const key = e.key.toLowerCase();
    if (focused?.id === "drums") {
      const pad = data.pads.find((p) => p.key === key);
      if (pad) {
        e.preventDefault();
        void hit(pad.id);
      }
    } else if (focused?.play === "guitar") {
      const chord = { g: "G", c: "C", d: "D", e: "Em" }[key];
      if (chord) {
        e.preventDefault();
        void strumChord(chord);
      } else if (/^[1-6]$/.test(key)) {
        e.preventDefault();
        void ensureSound().then(() => ring(Number(key) - 1, true));
      }
    }
  });

  // ---- Day / night ------------------------------------------------------------------------
  // Recheck the local time each minute; crossfade to the other photo set when it changes.
  const switchScene = async (to: string) => {
    if (!photos || to === sceneName || !art[to]?.length) return;
    sceneName = to;
    const next = photoArt(art[to], depth, hires);
    next.el.classList.add("is-entering");
    artwork.el.after(next.el);
    await next.ready();
    const old = artwork;
    artwork = next;
    requestAnimationFrame(() => next.el.classList.remove("is-entering"));
    setTimeout(() => old.el.remove(), 2000);
  };
  setInterval(() => void switchScene(sceneForNow()), SCENE_CHECK_MS);

  // ---- Initial view ----------------------------------------------------------------------
  stage.classList.add("no-anim");
  const path = location.pathname;
  if (path !== "/") {
    panelPath = path;
    openPanel(main, document.title, location.hash);
    setFocus(objectFor(path));
  } else {
    if (footer) body.append(footer);
    setFocus(null);
  }
  root.classList.add("scene-ready");
  requestAnimationFrame(() => requestAnimationFrame(() => stage.classList.remove("no-anim")));
}

const start = () => boot().catch(toStatic);
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
else start();
