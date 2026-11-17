#!/usr/bin/env tsx
/**
 * npm run render -- <spec.json> [--date=YYYY-MM-DD] [--out=<dir>]
 * Renders a spec to video/out/<date>/<slug>/<slug>.mp4 (+ render.json, UPLOAD.yaml).
 */
import { resolve } from "node:path";
import { writeBundle } from "./bundle.ts";
import { renderCards } from "./cards.ts";
import { renderClip } from "./clip.ts";
import { REPO_ROOT, resolveRepo, today } from "./paths.ts";
import { loadSpec } from "./spec.ts";
import { renderStills } from "./stills.ts";

const USAGE = `usage: npm run render -- <spec.json> [--date=YYYY-MM-DD] [--out=<dir>]

kinds: recipe (Remotion/kinetic) · stills (ffmpeg Ken Burns) · clip (Korean-subtitled 9:16 clip) · cards (generated letterbox cards + TTS)
examples: video/projects/<slug>/*.json or video/specs/*.json   docs: docs/rendering.md`;

async function main() {
  const args = process.argv.slice(2);
  const flag = (n: string) => args.find((a) => a.startsWith(`--${n}=`))?.split("=").slice(1).join("=");
  const file = args.find((a) => !a.startsWith("--"));
  if (!file || args.includes("--help")) {
    console.log(USAGE);
    process.exit(file ? 0 : 1);
  }
  // npm runs scripts from the repo root; INIT_CWD is where the user typed the command.
  const base = process.env.INIT_CWD ?? process.cwd();
  const specPath = resolve(base, file);
  const { spec, dir } = loadSpec(specPath);
  const date = flag("date") ?? spec.date ?? today();
  const outDir = flag("out") ? resolveRepo(flag("out")!) : resolve(REPO_ROOT, "video/out", date, spec.slug);
  console.log(`▶ ${spec.kind} · ${spec.slug} → ${outDir}`);

  const t0 = Date.now();
  const result =
    spec.kind === "clip" ? renderClip(spec, dir, outDir, date)
    : spec.kind === "cards" ? await renderCards(spec, dir, outDir, date)
    : spec.kind === "stills" ? renderStills(spec, dir, outDir, date)
    : await (await import("./recipe.ts")).renderRecipe(spec, outDir, date);

  writeBundle(result, spec.upload, spec.title);
  const p = result.probe;
  console.log(
    `✔ ${result.outDir}/${result.video}\n  ${p.width}x${p.height} ${p.fps}fps ${p.duration.toFixed(2)}s ` +
      `${(p.size / 1024 / 1024).toFixed(2)}MB audio=${p.hasAudio} (${((Date.now() - t0) / 1000).toFixed(1)}s)`,
  );
  for (const w of result.warnings) console.log(`  ⚠ ${w}`);
}

main().catch((e) => {
  console.error(`✖ ${(e as Error).message}`);
  process.exit(1);
});
