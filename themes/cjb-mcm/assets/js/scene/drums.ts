// Playable drum kit. Uses one-shot samples from `${base}<pad>.mp3` when a base URL is given
// (and the file loads), otherwise synthesizes each hit with Web Audio so the kit always works.

import { output } from "./audio";

type Synth = (ctx: AudioContext, out: AudioNode, t: number, noise: AudioBuffer) => void;

function noiseBuffer(ctx: AudioContext): AudioBuffer {
  const buf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
  const data = buf.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  return buf;
}

function envelope(ctx: AudioContext, out: AudioNode, t: number, peak: number, decay: number): GainNode {
  const g = ctx.createGain();
  g.gain.setValueAtTime(peak, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + decay);
  g.connect(out);
  return g;
}

function tone(ctx: AudioContext, out: AudioNode, t: number, from: number, to: number, decay: number, peak = 1) {
  const osc = ctx.createOscillator();
  osc.frequency.setValueAtTime(from, t);
  osc.frequency.exponentialRampToValueAtTime(to, t + decay * 0.6);
  osc.connect(envelope(ctx, out, t, peak, decay));
  osc.start(t);
  osc.stop(t + decay);
}

function hiss(ctx: AudioContext, out: AudioNode, t: number, noise: AudioBuffer, type: BiquadFilterType, freq: number, decay: number, peak: number) {
  const src = ctx.createBufferSource();
  src.buffer = noise;
  const filter = ctx.createBiquadFilter();
  filter.type = type;
  filter.frequency.value = freq;
  src.connect(filter).connect(envelope(ctx, out, t, peak, decay));
  src.start(t);
  src.stop(t + decay);
}

const SYNTHS: Record<string, Synth> = {
  kick: (c, o, t) => tone(c, o, t, 150, 45, 0.45, 1),
  snare: (c, o, t, n) => {
    tone(c, o, t, 220, 160, 0.12, 0.5);
    hiss(c, o, t, n, "highpass", 1200, 0.22, 0.6);
  },
  tom: (c, o, t) => tone(c, o, t, 220, 120, 0.3, 0.8),
  floortom: (c, o, t) => tone(c, o, t, 140, 70, 0.45, 0.9),
  hihat: (c, o, t, n) => hiss(c, o, t, n, "highpass", 7500, 0.06, 0.35),
  crash: (c, o, t, n) => hiss(c, o, t, n, "highpass", 4500, 1.4, 0.4),
  ride: (c, o, t, n) => {
    hiss(c, o, t, n, "bandpass", 8000, 0.7, 0.3);
    tone(c, o, t, 3200, 3000, 0.5, 0.05);
  },
};

export class DrumKit {
  private noise?: AudioBuffer;
  private samples = new Map<string, AudioBuffer>();
  private loading = false;

  constructor(private base: string, private pads: string[]) {}

  play(pad: string): void {
    const audio = output();
    if (!audio) return;
    const { ctx, out } = audio;
    this.load(ctx);
    const t = ctx.currentTime;
    const sample = this.samples.get(pad);
    if (sample) {
      const src = ctx.createBufferSource();
      src.buffer = sample;
      src.connect(out);
      src.start(t);
    } else {
      this.noise ??= noiseBuffer(ctx);
      SYNTHS[pad]?.(ctx, out, t, this.noise);
    }
  }

  /** Start fetching samples (once); hits are synthesized until they arrive. */
  load(ctx: AudioContext): void {
    if (this.loading || !this.base) return;
    this.loading = true;
    for (const pad of this.pads) {
      fetch(`${this.base}${pad}.mp3`)
        .then((res) => (res.ok ? res.arrayBuffer() : Promise.reject()))
        .then((data) => ctx.decodeAudioData(data))
        .then((buf) => this.samples.set(pad, buf))
        .catch(() => {
          // Missing or undecodable sample: keep using the synthesized hit.
        });
    }
  }
}
