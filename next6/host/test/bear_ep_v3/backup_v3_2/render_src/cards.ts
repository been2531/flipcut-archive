/**
 * `cards` kind: clip-less letterbox shorts. Everything on screen is generated:
 * white bands, a dark window with ASS vector shapes + text, persistent title bar,
 * caption, per-scene source line. Optional Korean TTS + self-made beat.
 */
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { beatInput, findTtsPython, synthVoice, type VoiceClip } from "./audio.ts";
import type { RenderResult } from "./bundle.ts";
import { assertFilters, ffmpeg, probe } from "./ffmpeg.ts";
import { resolveKoreanFont } from "./fonts.ts";
import { resolveFrom } from "./paths.ts";
import type { CardElement, CardScene, CardsSpec } from "./spec.ts";
import { assEscape, assTime, bandFrame, buildAss, markupToAss, stripMarkup, textWidthEm, titleLineCount } from "./subtitles.ts";

const W = 1080;
const H = 1920;

/** "#RRGGBB" -> ASS "&HBBGGRR&" */
export function assColor(hex: string | undefined, fallback = "#ffffff"): string {
  const h = (hex ?? fallback).replace(/^#/, "");
  if (!/^[0-9a-fA-F]{6}$/.test(h)) throw new Error(`invalid color ${hex} (use #RRGGBB)`);
  return `&H${h.slice(4, 6)}${h.slice(2, 4)}${h.slice(0, 2)}&`.toUpperCase();
}

/** alpha 0..1 (1 = opaque) -> ASS alpha "&HAA&" */
const assAlpha = (a = 1) => `&H${Math.round((1 - Math.min(1, Math.max(0, a))) * 255).toString(16).toUpperCase().padStart(2, "0")}&`;

const f = (n: number) => String(Math.round(n * 10) / 10);

/** Rounded-rect path in positive local coords. */
export function rectPath(w: number, h: number, r = 0): string {
  if (r <= 0) return `m 0 0 l ${f(w)} 0 ${f(w)} ${f(h)} 0 ${f(h)}`;
  r = Math.min(r, w / 2, h / 2);
  const k = r * 0.5523;
  return (
    `m ${f(r)} 0 l ${f(w - r)} 0 b ${f(w - r + k)} 0 ${f(w)} ${f(r - k)} ${f(w)} ${f(r)} ` +
    `l ${f(w)} ${f(h - r)} b ${f(w)} ${f(h - r + k)} ${f(w - r + k)} ${f(h)} ${f(w - r)} ${f(h)} ` +
    `l ${f(r)} ${f(h)} b ${f(r - k)} ${f(h)} 0 ${f(h - r + k)} 0 ${f(h - r)} ` +
    `l 0 ${f(r)} b 0 ${f(r - k)} ${f(r - k)} 0 ${f(r)} 0`
  );
}

export function circlePath(r: number): string {
  const k = r * 0.5523;
  const d = r * 2;
  return (
    `m 0 ${f(r)} b 0 ${f(r - k)} ${f(r - k)} 0 ${f(r)} 0 b ${f(r + k)} 0 ${f(d)} ${f(r - k)} ${f(d)} ${f(r)} ` +
    `b ${f(d)} ${f(r + k)} ${f(r + k)} ${f(d)} ${f(r)} ${f(d)} b ${f(r - k)} ${f(d)} 0 ${f(r + k)} 0 ${f(r)}`
  );
}

type Ev = { layer: number; start: number; end: number; style: string; text: string };

/** One element -> one ASS Dialogue payload (window-relative coords already offset by winTop). */
function elementEvent(el: CardElement, winTop: number, start: number, end: number, font: string): Ev {
  const t0 = start + (el.delay ?? 0);
  const anim = el.anim ?? "fade";
  const fad = anim === "none" ? "" : "\\fad(180,0)";
  const ox = (x: number) => f(x);
  const oy = (y: number) => f(winTop + y);
  const slide = (x: number, y: number) =>
    anim === "slide" ? `\\move(${ox(x)},${oy(y + 36)},${ox(x)},${oy(y)},0,260)` : `\\pos(${ox(x)},${oy(y)})`;

  if (el.type === "text") {
    const an = el.align === "left" ? 4 : el.align === "right" ? 6 : 5;
    const pop = anim === "pop" ? "\\fscx70\\fscy70\\t(0,240,\\fscx100\\fscy100)" : "";
    const color = assColor(el.color);
    const outline = el.outline ?? 0;
    const tags =
      `{\\an${an}${slide(el.x, el.y)}\\fn${font}\\fs${el.size}\\b${el.bold === false ? 0 : 1}\\i${el.italic ? 1 : 0}` +
      `\\1c${color}\\3c${assColor(el.outlineColor, "#000000")}\\bord${outline}\\shad0\\fsp${el.spacing ?? 0}${fad}${pop}}`;
    return { layer: 2, start: t0, end, style: "Elem", text: tags + markupToAss(el.text, color) };
  }

  let path: string;
  let w: number, h: number, x: number, y: number;
  const fill = (c?: string, a?: number) => `\\1c${assColor(c)}\\1a${assAlpha(a)}`;
  let paint = "";
  if (el.type === "rect") {
    ({ x, y, w, h } = el);
    path = rectPath(w, h, el.radius);
    paint = el.stroke ? `\\bord${el.stroke.width}\\3c${assColor(el.stroke.color)}` : "\\bord0";
    paint += el.color ? fill(el.color, el.alpha) : "\\1a&HFF&";
  } else if (el.type === "circle") {
    path = circlePath(el.r);
    x = el.x - el.r; y = el.y - el.r;
    paint = el.stroke ? `\\bord${el.stroke.width}\\3c${assColor(el.stroke.color)}` : "\\bord0";
    paint += el.color ? fill(el.color, el.alpha) : "\\1a&HFF&";
  } else {
    // line: thin rotated rect -> draw as polygon between the two points
    const dx = el.x2 - el.x1, dy = el.y2 - el.y1;
    const len = Math.hypot(dx, dy) || 1;
    const nx = (-dy / len) * (el.width / 2), ny = (dx / len) * (el.width / 2);
    const pts = [
      [el.x1 + nx, el.y1 + ny], [el.x2 + nx, el.y2 + ny], [el.x2 - nx, el.y2 - ny], [el.x1 - nx, el.y1 - ny],
    ];
    const minX = Math.min(...pts.map((p) => p[0])), minY = Math.min(...pts.map((p) => p[1]));
    path = `m ${f(pts[0][0] - minX)} ${f(pts[0][1] - minY)} l ${pts.slice(1).map((p) => `${f(p[0] - minX)} ${f(p[1] - minY)}`).join(" ")}`;
    x = minX; y = minY;
    paint = `\\bord0${fill(el.color, el.alpha)}`;
  }
  const tags = `{\\an7${slide(x, y)}\\shad0${paint}${fad}\\p1}`;
  return { layer: 1, start: t0, end, style: "Elem", text: `${tags}${path}{\\p0}` };
}

function dialogue(e: Ev): string {
  return `Dialogue: ${e.layer},${assTime(e.start)},${assTime(e.end)},${e.style},,0,0,0,,${e.text}`;
}

export type CardsPlan = { starts: number[]; durations: number[]; total: number };

/** Scene timing: planned minimum vs. voice length (+lead/tail). */
export function planTiming(scenes: CardScene[], voices: Array<VoiceClip | undefined>): CardsPlan {
  const starts: number[] = [];
  const durations: number[] = [];
  let t = 0;
  scenes.forEach((s, i) => {
    const min = s.seconds ?? 2.4;
    const need = voices[i] ? voices[i]!.seconds + 0.15 + 0.35 : 0;
    const d = Math.round(Math.max(min, need) * 100) / 100;
    starts.push(t);
    durations.push(d);
    t += d;
  });
  return { starts, durations, total: Math.round(t * 100) / 100 };
}

type ImagePlate = {
  file: string;
  x: number;
  y: number;
  w: number;
  h: number;
  srcCrop?: { x: number; y: number; w: number; h: number };
  motion: "still" | "push" | "punch" | "kenburns";
  spans: Array<{ start: number; end: number }>;
};

/** Commas inside a filtergraph option must be escaped or they split the chain. */
function escComma(expr: string): string {
  return expr.replace(/,/g, "\\,");
}

/** Seconds since the start of the span that contains t. */
function relSeconds(spans: Array<{ start: number }>): string {
  if (spans.length === 1) return `(t-${spans[0].start.toFixed(3)})`;
  let expr = `(t-${spans[spans.length - 1].start.toFixed(3)})`;
  for (let i = spans.length - 2; i >= 0; i--) {
    const boundary = spans[i + 1].start.toFixed(3);
    const start = spans[i].start.toFixed(3);
    expr = `if(lt(t,${boundary}),(t-${start}),${expr})`;
  }
  return expr;
}

/**
 * Zoom factor >= 1. Punch opens tight and settles in ~0.24s.
 * Push creeps in. Kenburns breathes. Null means a static fill.
 */
function zoomExpr(motion: ImagePlate["motion"], spans: Array<{ start: number }>): string | null {
  if (motion === "still" || spans.length === 0) return null;
  const rel = relSeconds(spans);
  if (motion === "punch") return `if(lt(${rel},0.24),1.16-0.16*${rel}/0.24,1)`;
  if (motion === "push") return `min(1.10,1+0.038*max(${rel},0))`;
  return `1.04+0.03*sin(2*PI*${rel}/3)`;
}

/** Same file + crop + window rect shares one ffmpeg input. */
function imagePlates(spec: CardsSpec, specDir: string, plan: CardsPlan, winTop: number): ImagePlate[] {
  const groups = new Map<string, ImagePlate>();
  spec.scenes.forEach((s, i) => {
    const start = plan.starts[i];
    const end = start + plan.durations[i];
    for (const el of s.elements ?? []) {
      if (el.type !== "image") continue;
      const file = resolveFrom(specDir, el.src);
      if (!existsSync(file)) throw new Error(`scene ${i + 1}: image not found: ${file}`);
      const delay = el.delay ?? 0;
      const motion = el.motion ?? "still";
      const key = JSON.stringify([file, el.x, el.y, el.w, el.h, el.srcCrop ?? null, motion]);
      const plate = groups.get(key) ?? {
        file, x: el.x, y: winTop + el.y, w: el.w, h: el.h, srcCrop: el.srcCrop, motion, spans: [],
      };
      plate.spans.push({ start: start + delay, end });
      groups.set(key, plate);
    }
  });
  return [...groups.values()];
}

export async function renderCards(spec: CardsSpec, specDir: string, outDir: string, date: string): Promise<RenderResult> {
  assertFilters(["ass"]);
  const warnings: string[] = [];
  const font = resolveKoreanFont();
  const fps = spec.fps ?? 30;
  const win = {
    height: spec.layout?.window?.height ?? 1000,
    centerY: spec.layout?.window?.centerY ?? 1010,
    color: spec.layout?.window?.color ?? "#0d1424",
  };
  const winTop = Math.round(win.centerY - win.height / 2);
  const winBottom = winTop + win.height;
  const bg = spec.layout?.background ?? "#ffffff";

  // ── voice-over ───────────────────────────────────────────────────────────
  const backend = spec.voice?.backend ?? "edge";
  const voices: Array<VoiceClip | undefined> = spec.scenes.map(() => undefined);
  if (backend === "edge") {
    const py = findTtsPython();
    if (!py) {
      warnings.push("edge-tts not found → silent voice track (run: npm run voice:setup -w @shorts-labs/signal). Beat only.");
    } else {
      try {
        spec.scenes.forEach((s, i) => {
          const text = (s.voice ?? stripMarkup(s.caption).replace(/\s*\n\s*/g, ", ")).trim();
          voices[i] = synthVoice(text, py, spec.voice);
        });
      } catch (e) {
        warnings.push(`voice-over failed → silent: ${(e as Error).message}`);
        voices.fill(undefined);
      }
    }
  }
  const plan = planTiming(spec.scenes, voices);

  // ── ASS: window, elements, captions, title bar, credits ─────────────────────
  const capFont = spec.style?.fontSize ?? 60;
  const maxEm = (W - 180) / capFont;
  const splitOver = spec.style?.splitCaptionOver ?? 3.4;
  const titleLen = [...spec.titleBar.title.replace(/\n/g, "")].length;
  const titleFont = spec.titleBar.fontSize ?? Math.max(48, Math.min(84, Math.floor(1900 / Math.max(titleLen, 1))));
  const titleLines = titleLineCount(spec.titleBar.title, titleFont);
  const onBand = spec.style?.captionOnBand === true;
  const band = onBand ? bandFrame(winTop, winBottom, capFont, titleFont, titleLines, H) : undefined;
  const titleY = band?.titleY ?? 150;
  if (titleY + titleLines * titleFont * 1.25 > winTop) {
    warnings.push(`title bar (${titleLines} line(s), ${titleFont}px) may overlap the window (top ${winTop}px)`);
  }

  const events: Ev[] = [];
  const credits: string[] = [];
  const captions: Array<{ start: number; end: number; text: string }> = [];
  spec.scenes.forEach((s, i) => {
    const start = plan.starts[i];
    const end = start + plan.durations[i];
    const hasImage = (s.elements ?? []).some((el) => el.type === "image");
    // window background (an image plate replaces it; text stays on top via ASS)
    if (!hasImage) {
      const wbg = assColor(s.bg ?? win.color);
      events.push({
        layer: 0, start, end, style: "Elem",
        text: `{\\an7\\pos(0,${winTop})\\shad0\\bord0\\1c${wbg}\\p1}${rectPath(W, win.height)}{\\p0}`,
      });
    }
    for (const el of s.elements ?? []) {
      if (el.type === "image") continue;
      if (el.type === "text") {
        const widest = Math.max(...stripMarkup(el.text).split("\n").map(textWidthEm));
        if (widest * el.size > W - 40) warnings.push(`scene ${i + 1}: text "${stripMarkup(el.text).slice(0, 14)}…" is ~${Math.round(widest * el.size)}px wide (> ${W - 40})`);
      }
      events.push(elementEvent(el, winTop, start, end, font.family));
    }
    // Long scenes: show the two caption lines one after another (keeps swaps ≈ 2–2.5s).
    const raw = s.caption.split("\n");
    if (raw.length === 2 && end - start >= splitOver) {
      const w0 = textWidthEm(stripMarkup(raw[0])), w1 = textWidthEm(stripMarkup(raw[1]));
      const mid = start + 0.15 + (end - start - 0.5) * (w0 / (w0 + w1)) + 0.1;
      captions.push({ start, end: mid, text: raw[0] }, { start: mid, end, text: raw[1] });
    } else {
      captions.push({ start, end, text: s.caption });
    }
    const lines = stripMarkup(s.caption).split("\n");
    if (lines.length > 2) warnings.push(`scene ${i + 1}: caption has ${lines.length} lines`);
    if (Math.max(...lines.map(textWidthEm)) > maxEm) warnings.push(`scene ${i + 1}: caption line wider than ~${maxEm.toFixed(1)}em → wraps`);
    if (s.credit) {
      // right edge at W-150: keeps the line clear of the Shorts action buttons (right column)
      const cw = textWidthEm(s.credit) * (spec.style?.creditFontSize ?? 30);
      if (cw > W - 150 - 60) warnings.push(`scene ${i + 1}: credit line ~${Math.round(cw)}px wide, may overflow`);
      const creditY = band?.creditY ?? winBottom + 18;
      credits.push(
        `Dialogue: 4,${assTime(start)},${assTime(end)},Credit,,0,0,0,,{\\pos(${W - 150},${creditY})}${assEscape(s.credit)}`,
      );
    }
  });

  const ass = buildAss({
    width: W, height: H, font: font.family, fontSize: capFont,
    marginBottom: band?.captionMarginBottom ?? H - winBottom + 40,
    captionPrimary: onBand ? "black" : "white",
    segments: captions.map((c) => ({ ...c })),
    credit: { text: "", position: "bottom-right", fontSize: spec.style?.creditFontSize ?? 30 },
    titleBar: { title: spec.titleBar.title, fontSize: titleFont, onWhite: true, titleY },
    extraStyles: [
      `Style: Elem,${font.family},40,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1`,
    ],
    extraEvents: [...events.sort((a, b) => a.layer - b.layer || a.start - b.start).map(dialogue), ...credits],
    totalSeconds: plan.total,
  });

  mkdirSync(outDir, { recursive: true });
  const tmp = mkdtempSync(join(tmpdir(), "shorts-cards-"));
  try {
    writeFileSync(join(tmp, "subs.ass"), ass, "utf8");
    const fontsdir = font.fontsDir ? `:fontsdir=${font.fontsDir.replace(/[\\:']/g, "\\$&")}` : "";
    const T = plan.total;
    const plates = imagePlates(spec, specDir, plan, winTop);

    // inputs: 0 = canvas, 1..n = image plates, then beat, then voice clips
    const args: string[] = ["-f", "lavfi", "-i", `color=c=${bg.replace(/^#/, "0x")}:s=${W}x${H}:r=${fps}:d=${T}`];
    for (const plate of plates) {
      args.push("-loop", "1", "-framerate", String(fps), "-t", T.toFixed(3), "-i", plate.file);
    }
    const beatInputIndex = 1 + plates.length;
    args.push(...beatInput(spec.beat?.bpm ?? 96, T));
    const voiceIdx: number[] = [];
    voices.forEach((v, i) => {
      if (v) {
        args.push("-i", v.file);
        voiceIdx.push(i);
      }
    });
    const fc: string[] = [];
    let vlabel = "base";
    fc.push("[0:v]format=yuv420p[base]");
    plates.forEach((plate, i) => {
      const crop = plate.srcCrop
        ? `crop=${Math.round(plate.srcCrop.w)}:${Math.round(plate.srcCrop.h)}:${Math.round(plate.srcCrop.x)}:${Math.round(plate.srcCrop.y)},`
        : "";
      const scaled = `img${i}`;
      const dw = Math.round(plate.w);
      const dh = Math.round(plate.h);
      // zoompan's `on` starts at the input, not the scene, and its commas break the graph.
      // Scale+crop uses `t` in seconds, so a punch lands when the scene does. Z>1 zooms in.
      const z = zoomExpr(plate.motion, plate.spans);
      const motion = z
        ? `${crop}scale=w='trunc(${dw}*(${escComma(z)})/2)*2':h='trunc(${dh}*(${escComma(z)})/2)*2':eval=frame:flags=lanczos,crop=${dw}:${dh}:(in_w-${dw})/2:(in_h-${dh})/2,eq=contrast=1.05:saturation=1.06,unsharp=5:5:0.35:5:5:0`
        : `${crop}scale=${dw}:${dh}:force_original_aspect_ratio=increase:flags=lanczos,crop=${dw}:${dh},eq=contrast=1.05:saturation=1.06`;
      fc.push(`[${i + 1}:v]${motion}[${scaled}]`);
      const enable = plate.spans.map((sp) => `between(t,${sp.start.toFixed(3)},${sp.end.toFixed(3)})`).join("+");
      const out = `ov${i}`;
      fc.push(`[${vlabel}][${scaled}]overlay=${Math.round(plate.x)}:${Math.round(plate.y)}:enable='${enable}'[${out}]`);
      vlabel = out;
    });
    fc.push(`[${vlabel}]ass=subs.ass${fontsdir}[v]`);
    const beatVol = spec.beat?.volume ?? 0.2;
    const voiceInput0 = beatInputIndex + 1;
    if (voiceIdx.length) {
      const labels = voiceIdx.map((si, k) => {
        const ms = Math.round((plan.starts[si] + 0.15) * 1000);
        fc.push(`[${k + voiceInput0}:a]aresample=48000,volume=${spec.voice?.volume ?? 1.0},adelay=${ms}|${ms}[vo${k}]`);
        return `[vo${k}]`;
      });
      fc.push(`${labels.join("")}amix=inputs=${labels.length}:normalize=0:duration=longest,apad=whole_dur=${T},asplit[vo_a][vo_b]`);
      fc.push(`[${beatInputIndex}:a]volume=${beatVol}[beat]`);
      fc.push(`[beat][vo_b]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=300[duck]`);
      fc.push(`[vo_a][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,atrim=0:${T}[a]`);
    } else {
      fc.push(`[${beatInputIndex}:a]volume=${beatVol},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,atrim=0:${T}[a]`);
    }
    const video = `${spec.slug}.mp4`;
    const outFile = join(outDir, video);
    args.push(
      "-filter_complex", fc.join(";"),
      "-map", "[v]", "-map", "[a]",
      "-t", String(T),
      "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(fps),
      "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", outFile,
    );
    ffmpeg(args, { cwd: tmp });
    const out = probe(outFile);
    if (out.width !== W || out.height !== H) throw new Error(`unexpected output size ${out.width}x${out.height}`);
    const swaps = captions.map((c) => Math.round((c.end - c.start) * 100) / 100);
    return {
      slug: spec.slug, kind: "cards", date, outDir, video, probe: out, warnings,
      details: {
        scenes: spec.scenes.length,
        captionCues: swaps.length,
        captionSwapSeconds: { min: Math.min(...swaps), max: Math.max(...swaps), avg: Math.round((T / swaps.length) * 100) / 100 },
        voice: voiceIdx.length ? { backend: "edge", voice: spec.voice?.voice ?? "ko-KR-HyunsuMultilingualNeural", scenes: voiceIdx.length } : "none",
        beat: { bpm: spec.beat?.bpm ?? 96, generated: true },
        font: font.family,
      },
    };
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}
