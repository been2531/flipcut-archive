import { Easing, interpolate } from "remotion";
import type { CamMode } from "./types";

/** Camera curve for one cue: background scale/x and the opposite (faster) host drift. p = 0..1 progress. */
export function camAt(mode: CamMode | undefined, frame: number, len: number) {
  const p = len > 1 ? Math.min(1, Math.max(0, frame / (len - 1))) : 0;
  const m = mode ?? "in";
  switch (m) {
    case "out":
      return { bgScale: interpolate(p, [0, 1], [1.12, 1.06]), bgX: 0, hostScale: interpolate(p, [0, 1], [1.04, 1.0]), hostX: 0 };
    case "panl":
      return { bgScale: 1.09, bgX: interpolate(p, [0, 1], [0.02, -0.02]), hostScale: 1.0, hostX: interpolate(p, [0, 1], [-0.04, 0.04]) };
    case "panr":
      return { bgScale: 1.09, bgX: interpolate(p, [0, 1], [-0.02, 0.02]), hostScale: 1.0, hostX: interpolate(p, [0, 1], [0.04, -0.04]) };
    case "punch": {
      const z = frame < 15 ? 1 + 0.1 * Easing.out(Easing.cubic)(frame / 15) : 1.1 + 0.06 * ((frame - 15) / Math.max(1, len - 16));
      return { bgScale: z, bgX: 0, hostScale: 1 + (z - 1) * 0.5, hostX: 0 };
    }
    case "hold":
      return { bgScale: 1.06, bgX: 0, hostScale: 1.0, hostX: 0 };
    case "in":
    default:
      return { bgScale: interpolate(p, [0, 1], [1.06, 1.12]), bgX: 0, hostScale: interpolate(p, [0, 1], [1.0, 1.04]), hostX: 0 };
  }
}

/** Deterministic PRNG (mulberry32). */
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Blink start frames every 2.5–4.5 s, seeded. */
export function blinkSchedule(seed: number, total: number, fps: number): number[] {
  const r = rng(seed);
  const out: number[] = [];
  let f = Math.round(fps * (0.8 + r() * 1.2));
  while (f < total) {
    out.push(f);
    f += Math.round(fps * (2.5 + r() * 2.0));
  }
  return out;
}

/** 0 (open) .. 1 (closed) for a 4-frame blink: down 2, up 2. */
export function lidAt(blinks: number[], frame: number): number {
  for (const b of blinks) {
    const d = frame - b;
    if (d >= 0 && d < 4) return [0.6, 1, 0.6, 0.15][d];
  }
  return 0;
}
