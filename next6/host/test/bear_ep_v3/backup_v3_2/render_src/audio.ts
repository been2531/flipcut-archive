/**
 * Voice-over (Korean TTS via edge-tts, cached) and a self-generated beat (ffmpeg synth).
 * Everything here is optional: no TTS -> silent scenes + beat only.
 */
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { durationOf, ffmpeg } from "./ffmpeg.ts";
import { REPO_ROOT } from "./paths.ts";

export type VoiceOpts = { voice?: string; rate?: string; pitch?: string };
export const DEFAULT_VOICE: Required<VoiceOpts> = {
  voice: "ko-KR-HyunsuMultilingualNeural",
  rate: "+22%",
  pitch: "+0Hz",
};

/** Python with edge_tts: $SHORTS_TTS_PYTHON, the signal voice venv, or system python3. */
export function findTtsPython(): string | undefined {
  const cands = [
    process.env.SHORTS_TTS_PYTHON,
    join(REPO_ROOT, "packages/signal/.venv-voice/bin/python"),
    "python3",
  ].filter(Boolean) as string[];
  for (const py of cands) {
    if (py.startsWith("/") && !existsSync(py)) continue;
    const r = spawnSync(py, ["-c", "import edge_tts"], { encoding: "utf8" });
    if (r.status === 0) return py;
  }
  return undefined;
}

export type VoiceClip = { file: string; seconds: number };

/** Synthesize one line to a silence-trimmed wav (cached in video/.cache/vo). */
export function synthVoice(text: string, py: string, o: VoiceOpts = {}): VoiceClip {
  const v = { ...DEFAULT_VOICE, ...o };
  const key = createHash("sha1").update(JSON.stringify([text, v])).digest("hex").slice(0, 16);
  const dir = join(REPO_ROOT, "video/.cache/vo");
  mkdirSync(dir, { recursive: true });
  const wav = join(dir, `${key}.wav`);
  if (!existsSync(wav)) {
    const mp3 = join(dir, `${key}.mp3`);
    const r = spawnSync(
      py,
      // Use --flag=value so negative pitch/rate (e.g. -3Hz) is not parsed as a new option.
      [join(REPO_ROOT, "packages/signal/scripts/edge_tts_line.py"), `--text=${text}`, `--out=${mp3}`,
        `--voice=${v.voice}`, `--rate=${v.rate}`, `--pitch=${v.pitch}`],
      { encoding: "utf8" },
    );
    if (r.status !== 0 || !existsSync(mp3)) {
      throw new Error(`edge-tts failed: ${(r.stderr || r.stdout || "").trim().split("\n").slice(-2).join(" ")}`);
    }
    // trim only leading/trailing silence (not the pauses inside the sentence)
    ffmpeg([
      "-i", mp3, "-ar", "48000", "-ac", "1",
      "-af", "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
      wav,
    ]);
  }
  return { file: wav, seconds: durationOf(wav) };
}

/** Self-made kick + off-beat hat + soft two-note pad. Pure ffmpeg synthesis, no samples. */
export function beatInput(bpm: number, seconds: number): string[] {
  const B = (60 / bpm).toFixed(4);
  const expr =
    `0.9*sin(2*PI*mod(t,${B})*(48+90*exp(-28*mod(t,${B}))))*exp(-7*mod(t,${B}))` +
    `+0.10*(random(0)*2-1)*exp(-90*mod(t+${B}/2,${B}))` +
    `+0.05*(sin(2*PI*110*t)+0.8*sin(2*PI*164.81*t))*(0.6+0.4*sin(2*PI*t/(${B}*8)))`;
  return ["-f", "lavfi", "-i", `aevalsrc='${expr}':s=48000:d=${seconds.toFixed(3)}`];
}

/** Marks for the scripted tension beat (seconds on the clip timeline). */
export type TensionHits = {
  /** Hard drop + impact (first reveal). */
  drop: number;
  /** Whoosh for the speed line. */
  whoosh: number;
  /** Sharp brake/stop hit. */
  brake: number;
  /** Pull-back / riser before the second twist. */
  pullback: number;
  /** Second bigger hit. */
  hit2: number;
  /** Resolve / settle starts. */
  resolve?: number;
  /** Loop-friendly tail start (should match the final caption). */
  loopTail?: number;
};

export const DEFAULT_TENSION_HITS: TensionHits = {
  drop: 6.4,
  whoosh: 8.6,
  brake: 10.8,
  pullback: 15.0,
  hit2: 17.0,
  resolve: 19.2,
  loopTail: 21.4,
};

function writeWav16(path: string, samples: Float32Array, sr = 48000): void {
  const n = samples.length;
  const buf = Buffer.alloc(44 + n * 2);
  buf.write("RIFF", 0);
  buf.writeUInt32LE(36 + n * 2, 4);
  buf.write("WAVE", 8);
  buf.write("fmt ", 12);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(sr, 24);
  buf.writeUInt32LE(sr * 2, 28);
  buf.writeUInt16LE(2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write("data", 36);
  buf.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]!));
    buf.writeInt16LE((s * 32767) | 0, 44 + i * 2);
  }
  writeFileSync(path, buf);
}

const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
const env = (t: number, a: number, d: number) => {
  if (t < 0) return 0;
  if (t < a) return t / a;
  return Math.exp(-(t - a) / d);
};

/**
 * Scripted tension/phonk-ish bed, pure math (no samples). Cached under video/.cache/beat.
 * Quiet bass pulse → hard drop → driving 808-ish kick/hat → whoosh/brake → pullback → second hit → loop tail.
 */
export function synthTensionBeat(seconds: number, hits: TensionHits = DEFAULT_TENSION_HITS): string {
  const key = createHash("sha1").update(JSON.stringify(["tension-v3", seconds, hits])).digest("hex").slice(0, 16);
  const dir = join(REPO_ROOT, "video/.cache/beat");
  mkdirSync(dir, { recursive: true });
  const wav = join(dir, `tension-${key}.wav`);
  if (existsSync(wav)) return wav;

  const sr = 48000;
  const n = Math.round(seconds * sr);
  const out = new Float32Array(n);
  const bpm = 140;
  const beat = 60 / bpm;
  const {
    drop, whoosh, brake, pullback, hit2,
    resolve = hit2 + 2.2,
    loopTail = Math.max(resolve + 1.5, seconds - 2.2),
  } = hits;

  // Deterministic noise (no Math.random drift across runs)
  let seed = 0xC0FFEE;
  const rnd = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 0xffffffff * 2 - 1;
  };

  for (let i = 0; i < n; i++) {
    const t = i / sr;
    let s = 0;

    // ── 0 → drop: quiet low bass pulse + rising drone ──────────────────────
    if (t < drop) {
      const build = t / drop; // 0..1
      const pulse = Math.sin(2 * Math.PI * 48 * t) * Math.exp(-6 * ((t % (beat * 2)) / (beat * 2))) * (0.12 + 0.18 * build);
      const drone = Math.sin(2 * Math.PI * 55 * t) * 0.06 * build
        + Math.sin(2 * Math.PI * 82.5 * t) * 0.04 * build * build;
      // soft riser in the last 1.2 s before the drop
      const toDrop = drop - t;
      const riser = toDrop < 1.2 ? (1 - toDrop / 1.2) * (rnd() * 0.08) * Math.sin(2 * Math.PI * (400 + 2400 * (1 - toDrop / 1.2)) * t) : 0;
      s += pulse + drone + riser;
    }

    // ── drop impact ────────────────────────────────────────────────────────
    {
      const dt = t - drop;
      if (dt >= 0 && dt < 0.9) {
        const kick = Math.sin(2 * Math.PI * (55 + 90 * Math.exp(-28 * dt)) * t) * Math.exp(-5.5 * dt) * 0.95;
        const body = Math.sin(2 * Math.PI * 70 * t) * Math.exp(-3.2 * dt) * 0.45;
        const crack = rnd() * Math.exp(-35 * dt) * 0.55;
        s += kick + body + crack;
      }
    }

    // ── driving beat after drop until pullback ─────────────────────────────
    if (t >= drop && t < pullback) {
      const local = t - drop;
      const phase = local % beat;
      // phonk-ish 808 kick on every beat
      const kick = Math.sin(2 * Math.PI * (48 + 70 * Math.exp(-22 * phase)) * t) * Math.exp(-7 * phase) * 0.62;
      // snappy hat on off-beats
      const hatPhase = (local + beat / 2) % beat;
      const hat = rnd() * Math.exp(-70 * hatPhase) * 0.14;
      // dark bass drone
      const bass = Math.sin(2 * Math.PI * 55 * t) * 0.15 + Math.sin(2 * Math.PI * 110 * t) * 0.05;
      // sidechain duck: dip on each kick
      const duck = 0.45 + 0.55 * (1 - Math.exp(-14 * phase));
      s += (kick + hat) + bass * duck * 0.7;
    }

    // ── whoosh (speed line) — onset at the cue ─────────────────────────────
    {
      const dt = t - whoosh;
      if (dt >= 0 && dt < 0.5) {
        const f = 220 + 2400 * clamp(dt / 0.5, 0, 1);
        s += Math.sin(2 * Math.PI * f * t) * Math.exp(-5 * dt) * 0.4;
        s += rnd() * Math.exp(-18 * dt) * 0.22;
      }
    }

    // ── brake / hard stop ──────────────────────────────────────────────────
    {
      const dt = t - brake;
      if (dt >= 0 && dt < 0.7) {
        const thud = Math.sin(2 * Math.PI * (40 + 60 * Math.exp(-20 * dt)) * t) * Math.exp(-4 * dt) * 0.85;
        const scrape = rnd() * Math.exp(-18 * dt) * 0.4;
        // brief mute of the driving bed right at the hit (already mixed; add gate dip via negative)
        s += thud + scrape;
      }
    }

    // ── pullback / riser (line 8) ───────────────────────────────────────────
    if (t >= pullback && t < hit2) {
      const u = (t - pullback) / Math.max(0.01, hit2 - pullback);
      // thin the bed
      const pulse = Math.sin(2 * Math.PI * 48 * t) * Math.exp(-8 * ((t % (beat * 2)) / (beat * 2))) * (0.06 * (1 - u * 0.5));
      const riser = rnd() * 0.05 * u + Math.sin(2 * Math.PI * (300 + 2800 * u) * t) * 0.12 * u;
      s += pulse + riser;
    }

    // ── second bigger hit ──────────────────────────────────────────────────
    {
      const dt = t - hit2;
      if (dt >= 0 && dt < 1.1) {
        const kick = Math.sin(2 * Math.PI * (50 + 110 * Math.exp(-24 * dt)) * t) * Math.exp(-4.5 * dt) * 1.05;
        const sub = Math.sin(2 * Math.PI * 45 * t) * Math.exp(-2.8 * dt) * 0.5;
        const crack = rnd() * Math.exp(-28 * dt) * 0.6;
        s += kick + sub + crack;
      }
    }

    // ── resolve after hit2 ─────────────────────────────────────────────────
    if (t >= hit2 + 0.15 && t < loopTail) {
      const local = t - hit2;
      const phase = local % (beat * 2);
      const kick = Math.sin(2 * Math.PI * (48 + 55 * Math.exp(-20 * phase)) * t) * Math.exp(-8 * phase) * 0.28;
      const pad = (Math.sin(2 * Math.PI * 110 * t) + 0.7 * Math.sin(2 * Math.PI * 164.8 * t)) * 0.05;
      s += kick + pad;
    }

    // ── loop-friendly tail: fade toward the opening pulse level ────────────
    if (t >= loopTail) {
      const u = (t - loopTail) / Math.max(0.01, seconds - loopTail);
      const pulse = Math.sin(2 * Math.PI * 48 * t) * Math.exp(-6 * ((t % (beat * 2)) / (beat * 2))) * (0.1 * (1 - u * 0.3));
      const drone = Math.sin(2 * Math.PI * 55 * t) * 0.03 * (1 - u);
      s = s * (1 - u * 0.85) + pulse + drone;
      // soft fade out in the last 0.35 s so a loop back to t=0 doesn't click
      if (seconds - t < 0.35) s *= (seconds - t) / 0.35;
    }

    out[i] = clamp(s, -1, 1);
  }

  // soft peak normalize to ~-3 dBFS before ffmpeg loudnorm
  let peak = 0;
  for (let i = 0; i < n; i++) peak = Math.max(peak, Math.abs(out[i]!));
  const g = peak > 0 ? 0.7 / peak : 1;
  for (let i = 0; i < n; i++) out[i]! *= g;

  writeWav16(wav, out, sr);
  return wav;
}

/** Silent stereo bed so the file still has an audio track (YouTube Shorts music picker). */
export function silentInput(seconds: number): string[] {
  return ["-f", "lavfi", "-i", `anullsrc=r=48000:cl=stereo:d=${seconds.toFixed(3)}`];
}


/**
 * Two-pass EBU R128 loudnorm to integrated ≈ -14 LUFS, true peak ≤ -1 dBTP.
 * Returns a new cached wav path (source wav is left untouched).
 */
export function normalizeBeatWav(src: string, _seconds: number, targetI = -14, targetTP = -1.5): string {
  const key = createHash("sha1").update(JSON.stringify(["ln-v4", src, targetI, targetTP])).digest("hex").slice(0, 16);
  const dir = join(REPO_ROOT, "video/.cache/beat");
  mkdirSync(dir, { recursive: true });
  const out = join(dir, `ln-${key}.wav`);
  if (existsSync(out)) return out;
  const probe = spawnSync(
    "ffmpeg",
    ["-hide_banner", "-i", src, "-af", `loudnorm=I=${targetI}:TP=${targetTP}:LRA=11:print_format=json`, "-f", "null", "-"],
    { encoding: "utf8" },
  );
  const blob = (probe.stderr || "") + (probe.stdout || "");
  const matches = blob.match(/\{[^{}]*"input_i"[^{}]*\}/g);
  if (!matches?.length) throw new Error(`loudnorm measure failed: ${blob.slice(-400)}`);
  const j = JSON.parse(matches[matches.length - 1]!) as Record<string, string>;
  const af =
    `loudnorm=I=${targetI}:TP=${targetTP}:LRA=11:` +
    `measured_I=${j.input_i}:measured_TP=${j.input_tp}:measured_LRA=${j.input_lra}:` +
    `measured_thresh=${j.input_thresh}:offset=${j.target_offset}:linear=true`;
  ffmpeg(["-i", src, "-af", af, "-ar", "48000", "-ac", "1", out]);
  return out;
}
