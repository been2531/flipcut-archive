import { writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Probe } from "./ffmpeg.ts";
import type { UploadMeta } from "./spec.ts";

export type RenderResult = {
  slug: string;
  kind: string;
  date: string;
  outDir: string;
  video: string; // file name inside outDir
  probe: Probe;
  warnings: string[];
  details?: Record<string, unknown>;
};

/** Raw lines, column 0, so a Studio paste does not include YAML indent. */
function copyBlock(label: string, text: string): string {
  return `# ${label}\n${text.replace(/\s+$/, "")}\n`;
}

/**
 * Write render.json (machine manifest, read by the dashboard) and, when the
 * spec has `upload`, UPLOAD.yaml (same shape as existing video/out bundles).
 * Upload: `npm run upload -- <outDir>` (packages/upload, docs/upload.md).
 */
export function writeBundle(r: RenderResult, upload?: UploadMeta, title?: string): void {
  const manifest = {
    slug: r.slug,
    kind: r.kind,
    date: r.date,
    video: r.video,
    title: upload?.title ?? title ?? r.slug,
    width: r.probe.width,
    height: r.probe.height,
    fps: r.probe.fps,
    durationSec: Math.round(r.probe.duration * 1000) / 1000,
    sizeBytes: r.probe.size,
    hasAudio: r.probe.hasAudio,
    renderedAt: new Date().toISOString(),
    warnings: r.warnings,
    ...(r.details ? { details: r.details } : {}),
  };
  writeFileSync(join(r.outDir, "render.json"), JSON.stringify(manifest, null, 2) + "\n");

  if (!upload) return;
  const desc = [upload.description ?? "", upload.credit ?? ""].filter(Boolean).join("\n\n");
  const lines = [
    `# Shorts upload bundle — ${r.slug}`,
    `date: ${r.date}`,
    `video: ${r.video}`,
    `durationSec: ${manifest.durationSec}`,
    "",
    "# npm run upload -- <this folder> [--dry-run]  (or paste into YouTube Studio)",
    "# publishAt: \"YYYY-MM-DD HH:mm\" KST, empty = no schedule. A scheduled video stays private until then.",
    `visibility: ${upload.visibility ?? "private"}`,
    `category: ${upload.category ?? "Entertainment"}`,
    `madeForKids: ${upload.madeForKids ?? false}`,
    `tags: ${(upload.tags ?? []).join(", ")}`,
    `publishAt: ${upload.publishAt ?? ""}`,
    "",
    copyBlock("title", upload.title),
    copyBlock("description", desc),
  ];
  writeFileSync(join(r.outDir, "UPLOAD.yaml"), lines.join("\n"));
}
