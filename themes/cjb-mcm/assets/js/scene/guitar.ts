// Playable acoustic guitar. Each note is a Karplus-Strong plucked string: a short noise burst
// circulating through a damped delay line one period long. Buffers are rendered once per pitch
// and cached, so plucks are cheap.

import { output } from "./audio";

/** Open strings, low E to high E (Hz). */
const OPEN = [82.41, 110.0, 146.83, 196.0, 246.94, 329.63];

/** Frets per string, low E to high E; -1 = not played. */
export const CHORDS: Record<string, number[]> = {
  G: [3, 2, 0, 0, 0, 3],
  C: [-1, 3, 2, 0, 1, 0],
  D: [-1, -1, 0, 2, 3, 2],
  Em: [0, 2, 2, 0, 0, 0],
};

const STRUM_GAP = 0.018; // seconds between strings in a strum
const SUSTAIN = 2.5; // seconds rendered per note

function pluckBuffer(ctx: AudioContext, freq: number): AudioBuffer {
  const sr = ctx.sampleRate;
  const length = Math.floor(sr * SUSTAIN);
  const buf = ctx.createBuffer(1, length, sr);
  const data = buf.getChannelData(0);
  const period = Math.max(2, Math.round(sr / freq));
  const ring = new Float32Array(period);
  // Softened noise burst: a gentler, rounder pluck than raw white noise.
  let prev = 0;
  for (let i = 0; i < period; i++) {
    prev = prev * 0.45 + (Math.random() * 2 - 1) * 0.55;
    ring[i] = prev;
  }
  const damping = 0.4985; // 0.5 = no loss; lower = shorter sustain
  let idx = 0;
  for (let i = 0; i < length; i++) {
    const next = (idx + 1) % period;
    const y = ring[idx];
    ring[idx] = damping * (y + ring[next]);
    data[i] = y * 0.6;
    idx = next;
  }
  // Short fade so long notes don't click when the buffer ends.
  const fade = Math.floor(sr * 0.2);
  for (let i = 0; i < fade; i++) data[length - 1 - i] *= i / fade;
  return buf;
}

export class Guitar {
  chord = "G";
  private cache = new Map<number, AudioBuffer>();
  private tone?: BiquadFilterNode;

  /** Pluck one string (0 = low E) of the current chord, or open if that string is muted. */
  pluck(string: number, when = 0): void {
    const audio = output();
    if (!audio) return;
    const { ctx, out } = audio;
    if (!this.tone || this.tone.context !== ctx) {
      // Gentle low-pass for a warmer, wooden body tone.
      this.tone = ctx.createBiquadFilter();
      this.tone.type = "lowpass";
      this.tone.frequency.value = 3800;
      this.tone.connect(out);
    }
    const fret = Math.max(0, CHORDS[this.chord][string]);
    const freq = Math.round(OPEN[string] * 2 ** (fret / 12) * 100) / 100;
    let buf = this.cache.get(freq);
    if (!buf) {
      buf = pluckBuffer(ctx, freq);
      this.cache.set(freq, buf);
    }
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(this.tone);
    src.start(ctx.currentTime + when);
  }

  /** Strum the current chord, low to high (down) or high to low (up). Returns strings played in order. */
  strum(direction: "down" | "up" = "down"): number[] {
    const strings = CHORDS[this.chord].map((fret, i) => (fret < 0 ? -1 : i)).filter((i) => i >= 0);
    if (direction === "up") strings.reverse();
    strings.forEach((s, n) => this.pluck(s, n * STRUM_GAP));
    return strings;
  }

  isMuted(string: number): boolean {
    return CHORDS[this.chord][string] < 0;
  }
}
