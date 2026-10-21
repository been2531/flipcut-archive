import { existsSync, mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { beatInput, DEFAULT_TENSION_HITS, findTtsPython, normalizeBeatWav, silentInput, synthTensionBeat, synthVoice, type TensionHits } from "./audio.ts";
import type { RenderResult } from "./bundle.ts";
import { assertFilters, ffmpeg, probe } from "./ffmpeg.ts";
import { resolveKoreanFont } from "./fonts.ts";
import { REPO_ROOT, resolveFrom } from "./paths.ts";
import { execFileSync } from "node:child_process";
import { R3C1, R3C1_TALL, R3C1_FONTS_DIR, writeTornOverlay } from "./r3c1.ts";
import type { ClipSpec } from "./spec.ts";
import {
  assEscape,
  assTime,
  bandFrame,
  buildAss,
  loadSubtitles,
  normalizeSegments,
  parseTime,
  stripMarkup,
  textWidthEm,
  titleLineCount,
  warnOverlaps,
  windowSegments,
} from "./subtitles.ts";

const W = 1080;
const H = 1920;
const FPS = 30;

/** Build the video filter chain that turns a (sw x sh) source into 1080x1920. */
export function framingFilter(
  sw: number,
  sh: number,
  f: NonNullable<ClipSpec["framing"]> = {},
): string {
  const mode = f.mode ?? "crop";
  if (mode === "fit-blur") {
    return (
      `split[a][b];[a]scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},boxblur=40:6[bg];` +
      `[b]scale=${W}:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=${FPS},setsar=1`
    );
  }
  const target = W / H;
  const fx = clamp01(f.focusX ?? 0.5);
  const fy = clamp01(f.focusY ?? 0.5);
  let cw: number, ch: number;
  if (sw / sh > target) {
    ch = sh;
    cw = even(Math.round(sh * target));
  } else {
    cw = sw;
    ch = even(Math.round(sw / target));
  }
  cw = Math.min(cw, sw);
  ch = Math.min(ch, sh);
  const x = Math.round((sw - cw) * fx);
  const y = Math.round((sh - ch) * fy);
  return `crop=${cw}:${ch}:${x}:${y},scale=${W}:${H}:flags=lanczos,fps=${FPS},setsar=1`;
}

export type LetterboxGeometry = {
  /** filter chain producing the full 1080x1920 canvas from the source */
  filter: string;
  clipTop: number;
  clipBottom: number;
  clipHeight: number;
};

/** White bands top/bottom, clip scaled to full width and centered at clipCenterY. */
export function letterboxGeometry(
  sw: number,
  sh: number,
  lb: NonNullable<ClipSpec["letterbox"]> = {},
): LetterboxGeometry {
  const maxH = even(Math.min(lb.clipMaxHeight ?? 1080, H));
  const gray = lb.grayscale ? ",eq=saturation=0" : "";
  const bg = (lb.background ?? "#ffffff").replace(/^#/, "0x");
  if (lb.fit === "cover") {
    const winH = maxH;
    const top = Math.max(0, Math.min(H - winH, even(Math.round((lb.clipCenterY ?? H / 2) - winH / 2))));
    const fx = clamp01(lb.focusX ?? 0.5);
    const fy = clamp01(lb.focusY ?? 0.5);
    // scale-to-cover, then crop. x/y expressions run after scale, so iw/ih are the covered size.
    const cropX = fx === 0.5 ? "(iw-ow)/2" : `(iw-ow)*${fx.toFixed(4)}`;
    const cropY = fy === 0.5 ? "(ih-oh)/2" : `(ih-oh)*${fy.toFixed(4)}`;
    return {
      filter:
        `scale=${W}:${winH}:force_original_aspect_ratio=increase:flags=lanczos,` +
        `crop=${W}:${winH}:${cropX}:${cropY}${gray},pad=${W}:${H}:0:${top}:color=${bg},fps=${FPS},setsar=1`,
      clipTop: top,
      clipBottom: top + winH,
      clipHeight: winH,
    };
  }
  const scaledH = even(Math.round((W * sh) / sw));
  const clipH = Math.min(scaledH, maxH);
  const fy = clamp01(lb.focusY ?? 0.5);
  const cropY = Math.round((scaledH - clipH) * fy);
  const top = Math.max(0, Math.min(H - clipH, even(Math.round((lb.clipCenterY ?? H / 2) - clipH / 2))));
  const crop = scaledH > clipH ? `,crop=${W}:${clipH}:0:${cropY}` : "";
  return {
    filter: `scale=${W}:${scaledH}:flags=lanczos${crop}${gray},pad=${W}:${H}:0:${top}:color=${bg},fps=${FPS},setsar=1`,
    clipTop: top,
    clipBottom: top + clipH,
    clipHeight: clipH,
  };
}

const clamp01 = (n: number) => Math.min(1, Math.max(0, n));
const even = (n: number) => n - (n % 2);

export function renderClip(spec: ClipSpec, specDir: string, outDir: string, date: string): RenderResult {
  const warnings: string[] = [];
  const source = resolveFrom(specDir, spec.source);
  if (!existsSync(source)) {
    throw new Error(
      `source clip not found: ${source}\n` +
        "  (source media is never committed; for the demo run `npm run render:sample`)",
    );
  }
  const src = probe(source);
  const start = parseTime(spec.segment.start);
  const end = parseTime(spec.segment.end);
  if (!(end > start)) throw new Error("segment.end must be > segment.start");
  if (end > src.duration + 0.05) {
    throw new Error(`segment end ${end}s exceeds source duration ${src.duration.toFixed(2)}s`);
  }
  const dur = end - start;
  if (dur > 180) warnings.push(`clip is ${dur.toFixed(0)}s — Shorts max is 180s`);

  const rawCues =
    typeof spec.subtitles === "string"
      ? loadSubtitles(resolveFrom(specDir, spec.subtitles))
      : normalizeSegments(spec.subtitles);
  const cues = windowSegments(rawCues, start, end, spec.subtitleTimebase ?? "source");
  // End CTA defaults on for the r3c1 look; the last cue (CTA line) is aligned to the ending start.
  const ctaOpt = spec.endCta ?? spec.look === "r3c1";
  const ctaSec = typeof ctaOpt === "object" ? ctaOpt.seconds ?? 3.0 : 3.0;
  const ctaOn = Boolean(ctaOpt) && dur > ctaSec + 1;
  if (ctaOn && cues.length && !(typeof ctaOpt === "object" && ctaOpt.alignLastCue === false)) {
    const st = dur - ctaSec;
    const last = cues[cues.length - 1];
    if (Math.abs(last.start - st) > 0.01) {
      warnings.push(`endCta: last caption moved ${last.start.toFixed(2)}s → ${st.toFixed(2)}s (narration must match: supertonic_cues.py --end-cta ${ctaSec})`);
      last.start = st;
      if (cues.length > 1) cues[cues.length - 2].end = Math.min(cues[cues.length - 2].end, st);
    }
  }
  if (cues.length === 0) warnings.push("no subtitle cues fall inside the segment");
  warnings.push(...warnOverlaps(cues));

  assertFilters(["ass"]);
  const font = resolveKoreanFont();
  const r3 = spec.look === "r3c1";
  const hookOn = spec.hookIntro ?? r3;
  const letterbox = spec.layout === "letterbox" || r3;
  const tall = r3 && spec.style?.window === "tall";
  const lb = r3
    ? {
        background: R3C1.background,
        clipMaxHeight: tall ? R3C1_TALL.clipMaxHeight : R3C1.clipMaxHeight,
        clipCenterY: tall ? R3C1_TALL.clipCenterY : R3C1.clipCenterY,
        fit: "cover" as const,
        grayscale: true,
        edge: (spec.style?.edge ?? (tall ? "straight" : "torn")) as "straight" | "torn",
        focusX: 0.5,
        focusY: 0.5,
        ...spec.letterbox,
      }
    : spec.letterbox;
  const geo = letterbox ? letterboxGeometry(src.width, src.height, lb) : undefined;
  const torn = Boolean(geo && lb?.edge === "torn");
  const tb = spec.titleBar;
  const iconPath = tb?.icon ? resolveFrom(specDir, tb.icon) : undefined;
  if (iconPath && !existsSync(iconPath)) throw new Error(`titleBar.icon not found: ${iconPath}`);

  // Title bar geometry (px). Icon + channel on the first row, hook title below.
  const ICON = 112;
  const hasRow = Boolean(iconPath || tb?.channel);
  const rowY = letterbox ? 110 : 150;
  const titleLen = tb ? [...tb.title.replace(/\n/g, "")].length : 0;
  const titleFont = tb
    ? tb.fontSize ?? (spec.style?.captionOnBand ? 48 : Math.max(48, Math.min(84, Math.floor(1900 / Math.max(titleLen, 1)))))
    : 0;
  const credit = spec.credit;
  const creditPos = credit.position ?? (letterbox ? "bottom-right" : "top");
  const onBand = spec.style?.captionOnBand === true && geo != null && !r3;
  const capFont = spec.style?.fontSize ?? (r3 ? R3C1.captionSize : onBand ? 54 : 68);
  const maxEm = (W - 180) / capFont;
  for (const c of cues) {
    const lines = stripMarkup(c.text).split("\n");
    const widest = Math.max(...lines.map(textWidthEm));
    if (widest > maxEm) {
      warnings.push(`caption at ${c.start.toFixed(1)}s: a line is ~${widest.toFixed(1)}em wide, max ~${maxEm.toFixed(1)}em at ${capFont}px — it will wrap (shorten, add \\n, or lower style.fontSize)`);
    }
    if (c.end - c.start > 3.5) warnings.push(`caption at ${c.start.toFixed(1)}s stays ${(c.end - c.start).toFixed(1)}s — reference shorts swap every ~2–2.5s`);
  }
  const titleLines = tb ? titleLineCount(tb.title, titleFont) : 1;
  const band = onBand && geo ? bandFrame(geo.clipTop, geo.clipBottom, capFont, titleFont, titleLines, H) : undefined;
  const titleY = band?.titleY ?? (hasRow ? rowY + ICON + 36 : rowY + 40);
  if (geo && tb && titleY + titleLines * titleFont * 1.25 > geo.clipTop) {
    warnings.push(`title bar (${titleLines} line${titleLines > 1 ? "s" : ""}, ${titleFont}px) may overlap the clip window (top ${geo.clipTop}px)`);
  }
  // R3-C1: keep captions just under the torn window, clear of Shorts bottom UI (~280px).
  const captionMarginBottom =
    spec.style?.marginBottom ??
    (tall ? R3C1_TALL.captionMarginBottom : undefined) ??
    (r3 && geo ? H - (geo.clipBottom + R3C1.rib + 28 + capFont) : undefined) ??
    band?.captionMarginBottom ??
    (geo ? H - geo.clipBottom + 36 : 300);
  const titleLinesText = (tb?.title ?? "").split("\n").map((s) => s.trim()).filter(Boolean);
  const punchColor = titleColorAss(spec.style?.titleColor);
  const titleParts = r3 && tb
    ? titleLinesText.length >= 2
      ? [
          { text: titleLinesText[0], font: R3C1.brushFont, fontSize: R3C1.brushSize, y: tall ? R3C1_TALL.brushY : R3C1.brushY, primary: "&H00FFFFFF", outline: 2 },
          { text: titleLinesText.slice(1).join(" "), font: R3C1.punchFont, fontSize: R3C1.punchSize, y: tall ? R3C1_TALL.punchY : R3C1.punchY, primary: punchColor, outline: 5, glow: 2 },
        ]
      : [
          { text: titleLinesText[0] ?? tb.title, font: R3C1.punchFont, fontSize: R3C1.punchSize, y: tall ? R3C1_TALL.punchY : R3C1.punchY, primary: punchColor, outline: 5, glow: 2 },
        ]
    : undefined;

  // Opt-in on-screen source line (agency names only), inside the picture window.
  const srcOpt = spec.sourceLine;
  const sourceEvents: string[] = [];
  if (srcOpt) {
    const o = typeof srcOpt === "object" ? srcOpt : {};
    const agencies = (o.text ?? sourceAgencies(credit.text)).trim();
    if (!agencies) warnings.push("sourceLine: no agency name found in credit.text — set sourceLine.text");
    else {
      const text = /^출처/.test(agencies) ? agencies : `출처 · ${agencies}`;
      const st = Math.max(0, o.start ?? 2.2);
      const en = Math.min(dur, o.end ?? (ctaOn ? dur - ctaSec : dur));
      const fs = 30, padX = 18, padY = 10, h = fs + padY * 2;
      const w = Math.round(textWidthEm(text) * fs + padX * 2);
      // keep clear of a wrapped r3c1 punch title that spills into the window
      const punch = titleParts?.[titleParts.length - 1];
      const titleBottom = punch ? punch.y + titleLineCount(punch.text, punch.fontSize, W - 80) * punch.fontSize * 1.08 : 0;
      const top = Math.round(Math.max((geo ? geo.clipTop : 0) + 30, titleBottom + 24));
      const left = o.position === "top-right" ? W - 40 - w : 40;
      if (st < en) {
        const r = h / 2;
        sourceEvents.push(
          `Dialogue: 4,${assTime(st)},${assTime(en)},Credit,,0,0,0,,{\\an7\\pos(0,0)\\bord0\\shad0\\1c&H000000&\\1a&H66&\\fad(250,200)\\p1}` +
            `m ${left + r} ${top} l ${left + w - r} ${top} b ${left + w + r * 0.33} ${top} ${left + w + r * 0.33} ${top + h} ${left + w - r} ${top + h} l ${left + r} ${top + h} b ${left - r * 0.33} ${top + h} ${left - r * 0.33} ${top} ${left + r} ${top}{\\p0}`,
          `Dialogue: 5,${assTime(st)},${assTime(en)},Credit,,0,0,0,,{\\an4\\pos(${left + padX},${top + h / 2})\\fnNanumGothic\\b1\\fs${fs}\\1c&HFFFFFF&\\1a&H00&\\bord0\\shad0\\fsp0\\fad(250,200)}${assEscape(text)}`,
        );
      }
    }
  }

  const ass = buildAss({
    width: W,
    height: H,
    font: r3 ? R3C1.captionFont : font.family,
    fontSize: capFont,
    marginBottom: captionMarginBottom,
    captionPrimary: onBand ? "black" : "white",
    keywordColor: spec.style?.keywordColor === false ? null : spec.style?.keywordColor,
    captionFont: r3 ? R3C1.captionFont : undefined,
    captionSpacing: r3 ? R3C1.captionSpacing : undefined,
    captionOutline: r3 ? R3C1.captionOutline : undefined,
    captionBold: r3 ? 0 : undefined,
    segments: cues,
    credit: {
      text: credit.text,
      position: creditPos,
      seconds: credit.seconds,
      fontSize: spec.style?.creditFontSize ?? (r3 ? R3C1.creditSize : onBand ? 26 : creditPos === "bottom-right" ? 30 : 36),
      y: tall ? R3C1_TALL.creditY : r3 ? 1548 : band?.creditY ?? (geo ? geo.clipBottom + 18 : undefined),
      x: r3 ? W - 48 : onBand ? W - 150 : undefined,
      color: r3 ? R3C1.creditColor : undefined,
      font: r3 ? font.family : undefined,
    },
    titleBar: tb && !titleParts
      ? {
          title: tb.title,
          channel: tb.channel,
          fontSize: titleFont,
          onWhite: letterbox && !r3,
          fontWeight: tb.fontWeight,
          titleY,
          channelX: 60 + (iconPath ? ICON + 24 : 0),
          channelY: rowY + ICON / 2,
        }
      : undefined,
    titleParts,
    titleIntro: hookOn && titleParts ? {} : undefined,
    titleStart: tb?.start,
    titleEnd: tb?.end,
    creditStart: credit.start,
    series: spec.series
      ? { text: `${spec.series.name} #${spec.series.no}`, x: 64, y: 186, fontSize: 30, start: hookOn ? 1.2 : 0, dot: spec.series.dot === false ? null : "&H2E26E0&" }
      : undefined,
    extraEvents: sourceEvents.length ? sourceEvents : undefined,
    totalSeconds: dur,
  });

  mkdirSync(outDir, { recursive: true });
  const tmp = mkdtempSync(join(tmpdir(), "shorts-clip-"));
  try {
    writeFileSync(join(tmp, "subs.ass"), ass, "utf8");
    const tearPath = torn && geo ? join(tmp, "tear.png") : undefined;
    if (tearPath && geo) writeTornOverlay(tearPath, geo.clipTop, geo.clipHeight);
    const fontsDir = r3 ? R3C1_FONTS_DIR : font.fontsDir;
    if (r3 && !existsSync(R3C1_FONTS_DIR)) throw new Error(`r3c1 fonts not found: ${R3C1_FONTS_DIR}`);
    const fontsdir = fontsDir ? `:fontsdir=${fontsDir.replace(/[\\:']/g, "\\$&")}` : "";
    // hook: quick punch-in on the picture (1.00→1.06 in 0.3s, eases back by 1.2s), before framing
    const Z = "if(lt(t,0.3),1-pow(1-t/0.3,3),if(lt(t,1.2),1-pow((t-0.3)/0.9,2)*(3-2*(t-0.3)/0.9),0))";
    const punch = hookOn
      ? `scale=w='trunc(${src.width}*(1+0.06*${Z})/2)*2':h=-2:eval=frame:flags=bicubic,crop=${src.width}:${src.height},setsar=1,`
      : "";
    const base = punch + (geo ? geo.filter : framingFilter(src.width, src.height, spec.framing));
    const assReal = `ass=subs.ass${fontsdir}`;
    // tall window: captions sit on the picture, so draw text after the CTA glass blur or the CTA line is blurred out
    const assLate = tall && ctaOn;
    const assFilter = assLate ? "null" : assReal;
    const graph = tearPath
      ? `[0:v]${base}[base];[1:v]format=rgba[tear];[base][tear]overlay=0:0:shortest=1,${assFilter}[v]`
      : iconPath
        ? `[0:v]${base}[base];` +
          // circular icon: scale, then alpha = inside-circle mask
          `[1:v]scale=${ICON}:${ICON},format=yuva420p,` +
          `geq=lum='p(X,Y)':cb='p(X,Y)':cr='p(X,Y)':a='if(lte(hypot(X-W/2,Y-H/2),W/2),255,0)'[ic];` +
          `[base][ic]overlay=60:${rowY},${assFilter}[v]`
        : `[0:v]${base},${assFilter}[v]`;
    // End CTA overlay (PNG sequence from video/channel/cta/subscribe_cta.py), appended as the last input.
    if (ctaOn) {
      const top = geo ? geo.clipTop : 0, bottom = geo ? geo.clipBottom : H;
      execFileSync("python3", [join(REPO_ROOT, "video/channel/cta/subscribe_cta.py"), join(tmp, "cta"),
        "--top", String(Math.round(top)), "--bottom", String(Math.round(bottom)), "--dur", String(ctaSec), "--sfx", join(tmp, "cta", "sfx.wav"),
        ...(typeof ctaOpt === "object" && ctaOpt.glass === false ? ["--no-vignette"] : [])], { stdio: "pipe" });
    }
    const narration = spec.audio === "narration";
    const voiceOpts = {
      voice: spec.voice?.voice ?? "ko-KR-InJoonNeural",
      rate: spec.voice?.rate ?? "+4%",
      pitch: spec.voice?.pitch ?? "-3Hz",
    };
    const spoken: Array<{ file: string; start: number }> = [];
    if (narration) {
      const py = findTtsPython();
      if (!py) {
        warnings.push("narration requested but edge-tts is missing → source audio only");
      } else {
        for (const c of cues) {
          const text = stripMarkup(c.text).replace(/\s*\n\s*/g, ", ").trim();
          if (!text) continue;
          const line = synthVoice(text, py, voiceOpts);
          spoken.push({ file: line.file, start: c.start });
          if (line.seconds > c.end - c.start + 0.4) {
            warnings.push(`narration at ${c.start.toFixed(1)}s is ${line.seconds.toFixed(1)}s, longer than the caption`);
          }
        }
      }
    }
    const video = `${spec.slug}.mp4`;
    const outFile = join(outDir, video);
    const args = ["-ss", String(start), "-t", String(dur), "-i", source];
    if (tearPath) args.push("-loop", "1", "-t", String(dur), "-i", tearPath);
    if (iconPath && !tearPath) args.push("-loop", "1", "-t", String(dur), "-i", iconPath);
    const voiceInput0 = 1 + (tearPath || iconPath ? 1 : 0);
    for (const line of spoken) args.push("-i", line.file);
    const fc = [ctaOn ? graph.replace(/\[v\]$/, "[v0]") : graph];
    let audioMap: string[] = [];
    if (spec.audio === "none") {
      // silent stereo track kept so YouTube Shorts can attach music in-app
      const silentIdx = voiceInput0 + spoken.length;
      args.push(...silentInput(dur));
      fc.push(`[${silentIdx}:a]atrim=0:${dur.toFixed(3)},aresample=48000[a]`);
      audioMap = ["-map", "[a]"];
    } else if (spec.audio === "bgm") {
      const bgmPath = resolveFrom(specDir, spec.bgm ?? "");
      if (!existsSync(bgmPath)) throw new Error(`bgm not found: ${bgmPath}`);
      const bgmIdx = voiceInput0 + spoken.length;
      const fadeOut = Math.max(0, dur - 0.45).toFixed(3);
      args.push("-t", String(dur), "-i", bgmPath);
      fc.push(
        `[${bgmIdx}:a]volume=${spec.bgmVolume ?? 0.55},afade=t=in:d=0.08,afade=t=out:st=${fadeOut}:d=0.35,` +
          `aresample=48000,atrim=0:${dur.toFixed(3)}[a]`,
      );
      audioMap = ["-map", "[a]"];
    } else if (spec.audio === "beat") {
      // source audio is dropped; self-synthesized beat only (rights-safe)
      const beatIdx = voiceInput0 + spoken.length;
      const profile = spec.beat?.profile ?? "pulse";
      const fadeOut = Math.max(0, dur - 0.6).toFixed(3);
      if (profile === "tension") {
        const hits: TensionHits = { ...DEFAULT_TENSION_HITS, ...(spec.beat?.hits ?? {}) };
        const raw = synthTensionBeat(dur, hits);
        const wav = normalizeBeatWav(raw, dur, -14, -2.0); // TP -2 leaves AAC true-peak headroom to stay ≤ -1 dBTP
        args.push("-i", wav);
        fc.push(
          `[${beatIdx}:a]volume=${spec.beat?.volume ?? 1},afade=t=in:d=0.08,afade=t=out:st=${fadeOut}:d=0.4,` +
            `aresample=48000,atrim=0:${dur.toFixed(3)}[a]`,
        );
      } else {
        args.push(...beatInput(spec.beat?.bpm ?? 96, dur));
        fc.push(
          `[${beatIdx}:a]volume=${spec.beat?.volume ?? 0.35},afade=t=in:d=0.15,afade=t=out:st=${fadeOut}:d=0.6,` +
            `loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,atrim=0:${dur.toFixed(3)}[a]`,
        );
      }
      audioMap = ["-map", "[a]"];
    } else if (spoken.length) {
      const labels = spoken.map((line, k) => {
        const ms = Math.round(line.start * 1000);
        fc.push(`[${k + voiceInput0}:a]aresample=48000,volume=${spec.voice?.volume ?? 1},adelay=${ms}|${ms}[vo${k}]`);
        return `[vo${k}]`;
      });
      fc.push(`${labels.join("")}amix=inputs=${labels.length}:normalize=0:duration=longest,apad=whole_dur=${dur.toFixed(3)},asplit[vo_a][vo_b]`);
      if (src.hasAudio) {
        fc.push(`[0:a]aresample=48000,volume=0.28[bed]`);
        fc.push(`[bed][vo_b]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=280[duck]`);
        fc.push(`[vo_a][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,atrim=0:${dur.toFixed(3)}[a]`);
      } else {
        fc.push(`[vo_a]loudnorm=I=-14:TP=-1.5:LRA=11,atrim=0:${dur.toFixed(3)}[a]`);
      }
      audioMap = ["-map", "[a]"];
    } else if (src.hasAudio && (ctaOn || hookOn)) {
      // source mix + self-synthesized SFX (hook whoosh at 0s, end-CTA click/chime), then the usual loudness target
      const sfx: Array<{ file: string; ms: number; vol: number }> = [];
      if (hookOn) {
        const f = join(tmp, "hook-sfx.wav");
        execFileSync("python3", [join(REPO_ROOT, "video/channel/hook/hook_sfx.py"), f], { stdio: "pipe" });
        sfx.push({ file: f, ms: 0, vol: spec.hookSfxVolume ?? 0.3 });
      }
      if (ctaOn) sfx.push({ file: join(tmp, "cta", "sfx.wav"), ms: Math.round((dur - ctaSec) * 1000), vol: spec.endCtaSfxVolume ?? 0.35 });
      const labels = sfx.map((x, k) => {
        const idx = args.filter((a) => a === "-i").length;
        args.push("-i", x.file);
        fc.push(`[${idx}:a]aresample=48000,volume=${x.vol},adelay=${x.ms}|${x.ms},aformat=channel_layouts=stereo,apad[sfx${k}]`);
        return `[sfx${k}]`;
      });
      fc.push(`[0:a]aresample=48000,aformat=channel_layouts=stereo[src];[src]${labels.join("")}amix=inputs=${1 + labels.length}:normalize=0:duration=first,` +
        (spec.loudnorm === false ? "anull" : "loudnorm=I=-14:TP=-1.5:LRA=11") + `,atrim=0:${dur.toFixed(3)}[a]`);
      audioMap = ["-map", "[a]"];
    } else if (src.hasAudio) {
      audioMap = ["-map", "0:a:0", "-af", spec.loudnorm === false ? "aresample=48000" : "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000"];
    }
    if (ctaOn) {
      const nIn = args.filter((x) => x === "-i").length;
      args.push("-framerate", "30", "-i", join(tmp, "cta", "cta_%03d.png"));
      if (tearPath) args.push("-loop", "1", "-t", String(dur), "-i", tearPath);
      const st = (dur - ctaSec).toFixed(3);
      const glassOn = !(typeof ctaOpt === "object" && ctaOpt.glass === false);
      // glass dim: blur the picture window behind the CTA (fades in over 0.5s), then the CTA frames
      const top = Math.round(geo ? geo.clipTop : 0), ch = Math.round(geo ? geo.clipHeight : H);
      fc.push(
        `[v0]split[vs][vb]`,
        glassOn ? `[vb]crop=${W}:${ch}:0:${top},gblur=sigma=14,format=yuva420p,fade=t=in:st=${st}:d=0.5:alpha=1[blur]` : `[vb]nullsink`,
        glassOn ? `[vs][blur]overlay=0:${top}:enable='gte(t,${st})'[v1pre]` : `[vs]null[v1pre]`,
        ...(tearPath
          ? [`[${nIn + 1}:v]format=rgba[tear2]`, `[v1pre][tear2]overlay=0:0:enable='gte(t,${st})'[v1]`]
          : [`[v1pre]null[v1]`]),
        `[${nIn}:v]format=rgba,setpts=PTS-STARTPTS+${st}/TB[cta]`,
        assLate ? `[v1][cta]overlay=0:0:eof_action=pass:format=auto[vc];[vc]${assReal}[v]` : `[v1][cta]overlay=0:0:eof_action=pass:format=auto[v]`,
      );
    }
    args.push("-filter_complex", fc.join(";"), "-map", "[v]", ...audioMap);
    args.push(
      "-t", String(dur),
      "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
      "-c:a", "aac", "-b:a", "160k",
      "-movflags", "+faststart",
      outFile,
    );
    ffmpeg(args, { cwd: tmp });
    if (spec.loopEnd) {
      const lo = typeof spec.loopEnd === "object" ? spec.loopEnd : {};
      const secs = Math.min(Math.max(lo.seconds ?? 0.5, 0.2), Math.max(0.2, dur / 4));
      const zoom = lo.zoom ?? 1.0;
      applyLoopEnd(outFile, tmp, dur, secs, zoom, geo ? geo.clipTop : 0, geo ? geo.clipHeight : H);
      warnings.push(`loopEnd: last ${secs.toFixed(2)}s cross-fades into frame 0 (zoom ${zoom}→1)`);
    }
    const out = probe(outFile);
    if (out.width !== W || out.height !== H) {
      throw new Error(`unexpected output size ${out.width}x${out.height}`);
    }
    return {
      slug: spec.slug,
      kind: "clip",
      date,
      outDir,
      video,
      probe: out,
      warnings,
      details: {
        source: { name: spec.source.split("/").pop(), width: src.width, height: src.height },
        segment: { start, end },
        subtitleCues: cues.length,
        font: font.family,
        layout: spec.layout ?? "full",
        titleBar: tb?.title,
        credit: spec.credit.text,
      },
    };
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

/** Agency names only: drop AI / generator parts from the credit line ("보건복지부 · 질병관리청 · AI 재현(Seedream)"). */
export function sourceAgencies(credit: string): string {
  return credit
    .split(/\s*[·|,]\s*/)
    .map((x) => x.trim())
    .filter((x) => x && !/AI|재현|Seedream|Grok|Imagine|Higgsfield|생성|이미지|^출처$/i.test(x))
    .map((x) => x.replace(/^출처\s*[:·]?\s*/, ""))
    .join(" · ");
}

/**
 * Loop ending post-pass: the last `secs` cross-fade into this render's frame 0, the picture window easing from
 * `zoom` to 1.0, so the final frame matches the first frame. Video re-encoded (crf 16), audio stream-copied
 * (the mix's loudness / true peak are untouched).
 */
function applyLoopEnd(file: string, tmp: string, dur: number, secs: number, zoom: number, top: number, ch: number): void {
  const first = join(tmp, "loop-first.png");
  ffmpeg(["-i", file, "-frames:v", "1", first]);
  const fd = Math.max(1 / FPS, secs - 1 / FPS); // fully opaque on the last frame
  const st = (dur - secs).toFixed(3);
  const z = `(1+${(zoom - 1).toFixed(4)}*(1-min(1,max(0,(t-${st})/${fd.toFixed(3)}))))`;
  const fc = [
    `[1:v]format=rgba,split[s1][s2]`,
    `[s2]crop=${W}:${ch}:0:${top},scale=w='trunc(${W}*${z}/2)*2':h=-2:eval=frame:flags=bicubic,crop=${W}:${ch}[win]`,
    `[s1][win]overlay=0:${top}:format=auto,format=yuva420p,fade=t=in:st=${st}:d=${fd.toFixed(3)}:alpha=1[still]`,
    `[0:v][still]overlay=0:0:enable='gte(t,${st})':format=auto,format=yuv420p[v]`,
  ].join(";");
  const tmpOut = join(tmp, "loop-out.mp4");
  ffmpeg([
    "-i", file, "-loop", "1", "-framerate", String(FPS), "-t", String(dur), "-i", first,
    "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-t", String(dur),
    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", tmpOut,
  ]);
  renameSync(tmpOut, file);
}

/** r3c1 punch-line color: default white (red stays the only accent); "cyan" = legacy look; or "#RRGGBB". */
function titleColorAss(c?: string): string {
  if (!c || c === "white") return "&H00FFFFFF";
  if (c === "cyan") return R3C1.cyan;
  const h = c.replace("#", "");
  return `&H00${h.slice(4, 6)}${h.slice(2, 4)}${h.slice(0, 2)}`.toUpperCase();
}
