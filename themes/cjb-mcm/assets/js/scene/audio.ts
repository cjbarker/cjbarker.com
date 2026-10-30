// Shared Web Audio output for the scene's instruments, controlled by the header Sound toggle.
// Browsers only allow audio to start from a user gesture, so enableSound() must be called from one.

let ctx: AudioContext | null = null;
let out: GainNode | null = null;
let on = false;

export function soundOn(): boolean {
  return on;
}

export async function enableSound(): Promise<void> {
  if (!ctx) {
    ctx = new AudioContext();
    out = ctx.createGain();
    out.gain.value = 0.8;
    out.connect(ctx.destination);
  }
  on = true;
  await ctx.resume();
}

export function disableSound(): void {
  on = false;
  void ctx?.suspend();
}

/** The live audio graph, or null while sound is off. */
export function output(): { ctx: AudioContext; out: GainNode } | null {
  return on && ctx && out ? { ctx, out } : null;
}
