/**
 * Still-image scenes -> Ken Burns 1080x1920 mp4 (ffmpeg only).
 * Ported from legacy shorts-factory (render.py) and shorts-video (build_episode.py):
 * zoompan motions, per-scene clips, concat, optional BGM mix. Captions are burned with
 * libass + a Hangul font instead of PIL, so Node + ffmpeg are the only requirements.
 */
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { RenderResult } from "./bundle.ts";
import { assertFilters, ffmpeg, probe } from "./ffmpeg.ts";
import { resolveKoreanFont } from "./fonts.ts";
import { resolveFrom } from "./paths.ts";
import type { StillScene, StillsSpec } from "./spec.ts";
import { buildAss } from "./subtitles.ts";

const W = 1080;
const H = 1920;

export function zoompanFilter(motion: StillScene["motion"], frames: number, fps: number): string {
  const n = Math.max(frames - 1, 1);
  let z: string, x: string, y: string;
  const cy = "ih/2-(ih/zoom/2)";
  switch (motion) {
    case "kenburns_out":
      z = "if(eq(on,1),1.18,max(1.0,zoom-0.0015))"; x = "iw/2-(iw/zoom/2)"; y = cy; break;
    case "pan_left":
      z = "1.12"; x = `iw/2-(iw/zoom/2)+((on/${n})*120-60)`; y = cy; break;
    case "pan_right":
      z = "1.12"; x = `iw/2-(iw/zoom/2)-((on/${n})*120-60)`; y = cy; break;
    case "still":
      z = "1.0"; x = "iw/2-(iw/zoom/2)"; y = cy; break;
    default:
      z = "min(1.18,zoom+0.0015)"; x = "iw/2-(iw/zoom/2)"; y = cy;
  }
  return `zoompan=z='${z}':x='${x}':y='${y}':d=${frames}:s=${W}x${H}:fps=${fps}`;
}

export function renderStills(spec: StillsSpec, specDir: string, outDir: string, date: string): RenderResult {
  const fps = spec.fps ?? 30;
  const warnings: string[] = [];
  assertFilters(["ass"]);
  const font = resolveKoreanFont();
  const fontsdir = font.fontsDir ? `:fontsdir=${font.fontsDir.replace(/[\\:']/g, "\\$&")}` : "";
  mkdirSync(outDir, { recursive: true });
  const tmp = mkdtempSync(join(tmpdir(), "shorts-stills-"));
  try {
    const clips: string[] = [];
    spec.scenes.forEach((sc, i) => {
      const frames = Math.max(Math.round(sc.seconds * fps), 2);
      const clip = `clip_${String(i).padStart(2, "0")}.mp4`;
      const assName = `cap_${i}.ass`;
      const caption = sc.caption?.trim();
      writeFileSync(
        join(tmp, assName),
        buildAss({
          width: W, height: H, font: font.family, fontSize: 76, marginBottom: 320,
          segments: caption ? [{ start: 0, end: sc.seconds, text: caption }] : [],
          totalSeconds: sc.seconds,
        }),
        "utf8",
      );
      const post = `ass=${assName}${fontsdir}`;
      const args: string[] = [];
      let vf: string;
      if (sc.image) {
        const img = resolveFrom(specDir, sc.image);
        if (!existsSync(img)) throw new Error(`scene ${i}: image not found: ${img}`);
        copyFileSync(img, join(tmp, `img_${i}`));
        args.push("-loop", "1", "-framerate", String(fps), "-i", `img_${i}`);
        vf = `scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,${zoompanFilter(sc.motion, frames, fps)},${post}`;
      } else {
        const [c0, c1] = sc.color!;
        args.push(
          "-f", "lavfi", "-i",
          `gradients=s=${W}x${H}:c0=${hex(c0)}:c1=${hex(c1)}:x0=0:y0=0:x1=${W}:y1=${H}:speed=0.0001:rate=${fps}`,
        );
        vf = `${post}`;
      }
      args.push(
        "-vf", `${vf},format=yuv420p`,
        "-frames:v", String(frames),
        "-r", String(fps),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-an", clip,
      );
      ffmpeg(args, { cwd: tmp });
      clips.push(clip);
    });

    writeFileSync(join(tmp, "list.txt"), clips.map((c) => `file '${c}'`).join("\n") + "\n");
    ffmpeg(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "silent.mp4"], { cwd: tmp });

    const video = `${spec.slug}.mp4`;
    const outFile = join(outDir, video);
    const total = spec.scenes.reduce((a, s) => a + s.seconds, 0);
    const bgm = spec.bgm ? resolveFrom(specDir, spec.bgm) : undefined;
    if (bgm && !existsSync(bgm)) throw new Error(`bgm not found: ${bgm}`);
    const audioIn = bgm
      ? ["-stream_loop", "-1", "-i", bgm]
      : ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"];
    ffmpeg([
      "-i", join(tmp, "silent.mp4"),
      ...audioIn,
      "-filter_complex", bgm ? `[1:a]volume=${spec.bgmVolume ?? 0.25},aresample=48000[a]` : "[1:a]anull[a]",
      "-map", "0:v", "-map", "[a]",
      "-t", String(total),
      "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
      "-movflags", "+faststart", outFile,
    ]);
    const out = probe(outFile);
    if (out.width !== W || out.height !== H) throw new Error(`unexpected output size ${out.width}x${out.height}`);
    return {
      slug: spec.slug, kind: "stills", date, outDir, video, probe: out, warnings,
      details: { scenes: spec.scenes.length, font: font.family, bgm: Boolean(bgm) },
    };
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

function hex(c: string): string {
  const h = c.replace(/^#/, "");
  if (!/^[0-9a-fA-F]{6}$/.test(h)) throw new Error(`invalid color ${c} (use #RRGGBB)`);
  return `0x${h}`;
}
