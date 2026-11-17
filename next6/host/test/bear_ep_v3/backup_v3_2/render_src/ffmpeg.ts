import { spawnSync } from "node:child_process";

export function run(cmd: string, args: string[], opts: { cwd?: string } = {}): string {
  const r = spawnSync(cmd, args, {
    cwd: opts.cwd,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
  if (r.error) {
    throw new Error(`${cmd} failed to start: ${r.error.message} (is it installed and on PATH?)`);
  }
  if (r.status !== 0) {
    const tail = (r.stderr || "").split("\n").slice(-25).join("\n");
    throw new Error(`${cmd} exited ${r.status}\n$ ${cmd} ${args.join(" ")}\n${tail}`);
  }
  return r.stdout;
}

export function ffmpeg(args: string[], opts: { cwd?: string } = {}): void {
  run("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", ...args], opts);
}

export type Probe = {
  width: number;
  height: number;
  fps: number;
  duration: number;
  codec: string;
  hasAudio: boolean;
  size: number;
};

export function probe(file: string): Probe {
  const out = run("ffprobe", [
    "-v", "error",
    "-print_format", "json",
    "-show_streams",
    "-show_format",
    file,
  ]);
  const j = JSON.parse(out) as {
    streams: Array<Record<string, string | number>>;
    format: Record<string, string>;
  };
  const v = j.streams.find((s) => s.codec_type === "video");
  if (!v) throw new Error(`no video stream in ${file}`);
  let fps = 30;
  const rate = String(v.r_frame_rate ?? "30/1");
  if (rate.includes("/")) {
    const [a, b] = rate.split("/").map(Number);
    if (b) fps = Math.round((a / b) * 100) / 100;
  }
  return {
    width: Number(v.width),
    height: Number(v.height),
    fps,
    duration: Number(j.format.duration ?? v.duration ?? 0),
    codec: String(v.codec_name),
    hasAudio: j.streams.some((s) => s.codec_type === "audio"),
    size: Number(j.format.size ?? 0),
  };
}

let filterCache: string | undefined;

/**
 * Fail early with an actionable message when ffmpeg lacks a needed filter
 * (typically `ass` = libass, missing in minimal macOS Homebrew builds).
 */
export function assertFilters(names: string[] = ["ass"]): void {
  filterCache ??= run("ffmpeg", ["-hide_banner", "-filters"]);
  const missing = names.filter((n) => !new RegExp(`\\s${n}\\s`).test(filterCache!));
  if (missing.length) {
    throw new Error(
      `ffmpeg is missing filter(s): ${missing.join(", ")} (needs libass + libfreetype + fontconfig).\n` +
        "  macOS: brew install ffmpeg-full && export PATH=\"$(brew --prefix ffmpeg-full)/bin:$PATH\"\n" +
        "  Linux: use a distro/static ffmpeg built with --enable-libass (apt install ffmpeg).\n" +
        "  Check:  ffmpeg -hide_banner -filters | grep -E ' (ass|subtitles|drawtext) '",
    );
  }
}

/** Duration (s) of any media file, audio-only included. */
export function durationOf(file: string): number {
  return Number(run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file]).trim());
}
