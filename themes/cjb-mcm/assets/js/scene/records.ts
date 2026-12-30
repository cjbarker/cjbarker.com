// Record player: a docked "now playing" mini-player for CJ's SoundCloud playlist.
// Playback runs through SoundCloud's widget (Widget API, https://developers.soundcloud.com/docs/api/html5-widget),
// loaded only on first use. The widget iframe lives inside the dock, collapsed; if the browser blocks
// playback started from our controls (e.g. iOS), it is revealed so visitors can press its own Play.
// Attribution per SoundCloud's API terms: uploader credit, "SoundCloud" as source, and a visible
// link to each track's soundcloud.com page.

const API = "https://w.soundcloud.com/player/api.js";
const BLOCKED_AFTER_MS = 4000; // no PLAY event this long after a play request = treat as blocked

interface Sound {
  title?: string;
  permalink_url?: string;
  artwork_url?: string | null;
  duration?: number;
  user?: { username?: string; permalink_url?: string; avatar_url?: string };
}

interface Widget {
  bind(event: string, cb: (e?: { currentPosition?: number; relativePosition?: number }) => void): void;
  play(): void;
  pause(): void;
  next(): void;
  prev(): void;
  seekTo(ms: number): void;
  getCurrentSound(cb: (s: Sound | null) => void): void;
  getDuration(cb: (ms: number) => void): void;
}

declare global {
  interface Window {
    SC?: { Widget: ((el: HTMLIFrameElement) => Widget) & { Events: Record<string, string> } };
  }
}

export interface RecordsOptions {
  playlist: string; // https://api.soundcloud.com/playlists/<id>
  profile: string; // fallback link when SoundCloud can't load
  onPlayingChange?: (playing: boolean) => void;
  onOpenChange?: (open: boolean) => void;
}

let apiPromise: Promise<void> | null = null;
function loadApi(): Promise<void> {
  apiPromise ??= new Promise((resolve, reject) => {
    if (window.SC?.Widget) return resolve();
    const s = document.createElement("script");
    s.src = API;
    s.async = true;
    s.onload = () => (window.SC?.Widget ? resolve() : reject(new Error("SoundCloud API missing")));
    s.onerror = () => reject(new Error("SoundCloud API failed to load"));
    document.head.append(s);
  });
  return apiPromise;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, className: string, text = ""): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  node.className = className;
  if (text) node.textContent = text;
  return node;
}

function time(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** "CJ - The End" -> { artist: "CJ", song: "The End" }; without a dash the uploader is the artist. */
function splitTitle(title: string, uploader: string): { artist: string; song: string } {
  const m = title.match(/^(.+?)\s+[-–—]\s+(.+)$/);
  return m ? { artist: m[1], song: m[2] } : { artist: uploader, song: title };
}

const ICONS = {
  play: "M8 5v14l11-7z",
  pause: "M7 5h4v14H7zM13 5h4v14h-4z",
  prev: "M7 6h2v12H7zM10 12l9-6v12z",
  next: "M15 6h2v12h-2zM5 6l9 6-9 6z",
  close: "M6 6l12 12M18 6L6 18",
};

function iconButton(className: string, label: string, path: string): HTMLButtonElement {
  const b = el("button", `records__btn ${className}`);
  b.type = "button";
  b.setAttribute("aria-label", label);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", path);
  svg.append(p);
  b.append(svg);
  return b;
}

export class RecordPlayer {
  readonly dock: HTMLElement;
  private widget: Widget | null = null;
  private starting: Promise<void> | null = null;
  private playing = false;
  private duration = 0;
  private blockTimer = 0;
  private art: HTMLImageElement;
  private song: HTMLElement;
  private artist: HTMLElement;
  private credit: HTMLAnchorElement;
  private toggleBtn: HTMLButtonElement;
  private bar: HTMLElement;
  private fill: HTMLElement;
  private clock: HTMLElement;
  private frameWrap: HTMLElement;
  private status: HTMLElement;

  constructor(private opts: RecordsOptions) {
    const dock = el("section", "records");
    dock.setAttribute("aria-label", "Now playing");
    dock.hidden = true;

    this.art = el("img", "records__art");
    this.art.alt = "";
    this.art.width = this.art.height = 56;

    const info = el("div", "records__info");
    this.song = el("p", "records__song", "Loading…");
    this.artist = el("span", "records__artist");
    this.credit = el("a", "records__credit", "on SoundCloud ↗");
    this.credit.target = "_blank";
    this.credit.rel = "noopener";
    this.credit.href = opts.profile;
    this.status = el("p", "records__status");
    this.status.setAttribute("aria-live", "polite");
    const meta = el("p", "records__meta");
    meta.append(this.artist, document.createTextNode(" · "), this.credit);
    info.append(this.song, meta);

    const controls = el("div", "records__controls");
    const prev = iconButton("records__prev", "Previous track", ICONS.prev);
    this.toggleBtn = iconButton("records__toggle", "Play", ICONS.play);
    const next = iconButton("records__next", "Next track", ICONS.next);
    controls.append(prev, this.toggleBtn, next);

    this.bar = el("div", "records__bar");
    this.bar.setAttribute("role", "slider");
    this.bar.setAttribute("aria-label", "Seek");
    this.bar.setAttribute("aria-valuemin", "0");
    this.bar.setAttribute("aria-valuemax", "100");
    this.bar.setAttribute("aria-valuenow", "0");
    this.bar.tabIndex = 0;
    this.fill = el("span", "records__fill");
    this.bar.append(this.fill);
    this.clock = el("span", "records__clock", "0:00");

    const close = iconButton("records__close", "Stop and close player", ICONS.close);
    this.frameWrap = el("div", "records__frame");

    const row = el("div", "records__row");
    row.append(this.art, info, controls, close);
    const progress = el("div", "records__progress");
    progress.append(this.bar, this.clock);
    dock.append(row, progress, this.status, this.frameWrap);
    this.dock = dock;

    this.toggleBtn.addEventListener("click", () => (this.playing ? this.pause() : this.play()));
    prev.addEventListener("click", () => this.widget?.prev());
    next.addEventListener("click", () => this.widget?.next());
    close.addEventListener("click", () => this.close());
    const seekTo = (rel: number) => {
      if (this.widget && this.duration) this.widget.seekTo(Math.max(0, Math.min(1, rel)) * this.duration);
    };
    this.bar.addEventListener("click", (e) => {
      const r = this.bar.getBoundingClientRect();
      seekTo((e.clientX - r.left) / r.width);
    });
    this.bar.addEventListener("keydown", (e) => {
      const now = Number(this.bar.getAttribute("aria-valuenow")) / 100;
      if (e.key === "ArrowRight") seekTo(now + 0.05);
      else if (e.key === "ArrowLeft") seekTo(now - 0.05);
      else return;
      e.preventDefault();
    });
  }

  get isPlaying(): boolean {
    return this.playing;
  }

  /** Record player clicked: open the dock and start the playlist, or, if it's already open, stop and close it. */
  activate(): void {
    if (!this.dock.hidden) {
      this.close();
      return;
    }
    this.dock.hidden = false;
    document.documentElement.classList.add("has-records");
    this.opts.onOpenChange?.(true);
    void this.play();
  }

  async play(): Promise<void> {
    try {
      await this.ensureWidget();
    } catch {
      this.song.textContent = "SoundCloud couldn't load";
      this.artist.textContent = "Listen";
      this.credit.href = this.opts.profile;
      return;
    }
    this.widget!.play();
    window.clearTimeout(this.blockTimer);
    this.blockTimer = window.setTimeout(() => {
      if (!this.playing) this.revealWidget();
    }, BLOCKED_AFTER_MS);
  }

  pause(): void {
    this.widget?.pause();
  }

  close(): void {
    window.clearTimeout(this.blockTimer);
    this.pause();
    this.dock.hidden = true;
    document.documentElement.classList.remove("has-records");
    this.opts.onOpenChange?.(false);
  }

  private ensureWidget(): Promise<void> {
    this.starting ??= (async () => {
      await loadApi();
      const frame = document.createElement("iframe");
      frame.title = "SoundCloud player";
      frame.allow = "autoplay; encrypted-media";
      frame.src =
        "https://w.soundcloud.com/player/?" +
        new URLSearchParams({
          url: this.opts.playlist,
          auto_play: "false",
          visual: "false",
          show_artwork: "true",
          show_user: "true",
          show_comments: "false",
          show_reposts: "false",
          show_teaser: "false",
          hide_related: "true",
          sharing: "false",
          buying: "false",
          download: "false",
          color: "#d2632b",
        }).toString();
      this.frameWrap.append(frame);
      const widget = window.SC!.Widget(frame);
      const E = window.SC!.Widget.Events;
      await new Promise<void>((resolve) => widget.bind(E.READY, () => resolve()));
      this.widget = widget;
      widget.bind(E.PLAY, () => this.setPlaying(true));
      widget.bind(E.PAUSE, () => this.setPlaying(false));
      widget.bind(E.FINISH, () => this.setPlaying(false));
      widget.bind(E.PLAY_PROGRESS, (e) => this.progress(e?.relativePosition ?? 0, e?.currentPosition ?? 0));
      this.refreshSound();
    })();
    return this.starting;
  }

  private setPlaying(on: boolean): void {
    this.playing = on;
    if (on) {
      window.clearTimeout(this.blockTimer);
      this.frameWrap.classList.remove("is-revealed");
      this.status.textContent = "";
      this.refreshSound();
    }
    this.toggleBtn.setAttribute("aria-label", on ? "Pause" : "Play");
    this.toggleBtn.querySelector("path")!.setAttribute("d", on ? ICONS.pause : ICONS.play);
    this.dock.classList.toggle("is-playing", on);
    this.opts.onPlayingChange?.(on);
  }

  private refreshSound(): void {
    const w = this.widget;
    if (!w) return;
    w.getCurrentSound((s) => {
      if (!s) return;
      const uploader = s.user?.username || "SoundCloud";
      const { artist, song } = splitTitle(s.title || "Untitled", uploader);
      if (this.song.textContent !== song) this.status.textContent = `Now playing: ${song} by ${artist}`;
      this.song.textContent = song;
      this.artist.textContent = artist;
      // Credit the uploader too, unless they're already named as the artist.
      this.credit.textContent = artist === uploader ? "on SoundCloud ↗" : `by ${uploader} on SoundCloud ↗`;
      this.credit.href = s.permalink_url || this.opts.profile;
      const art = (s.artwork_url || s.user?.avatar_url || "").replace("-large", "-t200x200");
      this.art.hidden = !art;
      if (art) this.art.src = art;
    });
    w.getDuration((ms) => (this.duration = ms));
  }

  private progress(rel: number, ms: number): void {
    this.fill.style.width = `${(rel * 100).toFixed(2)}%`;
    this.bar.setAttribute("aria-valuenow", String(Math.round(rel * 100)));
    this.clock.textContent = this.duration ? `${time(ms)} / ${time(this.duration)}` : time(ms);
  }

  private revealWidget(): void {
    this.frameWrap.classList.add("is-revealed");
    this.status.textContent = "Your browser blocked playback. Press play in the SoundCloud player below.";
  }
}
