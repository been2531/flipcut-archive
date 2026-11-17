/**
 * Generate a tiny synthetic 16:9 "interview" source (ffmpeg testsrc2 + sine) so the
 * Korean-subtitle clip path can be demonstrated without any copyrighted media.
 *   npm run sample:source -w @shorts-labs/render
 * Output (gitignored): video/samples/.gen/sample-source.mp4
 */
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { ffmpeg } from "./ffmpeg.ts";
import { REPO_ROOT } from "./paths.ts";

const dir = join(REPO_ROOT, "video/samples/.gen");
mkdirSync(dir, { recursive: true });
const out = join(dir, "sample-source.mp4");
ffmpeg([
  "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=30",
  "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000:duration=30",
  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "28",
  "-c:a", "aac", "-b:a", "96k", "-shortest", out,
]);
console.log(`sample source -> ${out}`);

// Synthetic channel icon for titleBar demos (square; the renderer masks it into a circle).
const icon = join(dir, "sample-icon.png");
ffmpeg([
  "-f", "lavfi", "-i", "color=c=0xFFC400:s=256x256:d=1",
  "-vf", "drawbox=x=64:y=64:w=128:h=128:color=0x222222:t=fill,drawbox=x=96:y=96:w=64:h=64:color=0xFFFFFF:t=fill",
  "-frames:v", "1", icon,
]);
console.log(`sample icon   -> ${icon}`);
