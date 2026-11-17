/**
 * recipe spec -> Remotion (kinetic) via the in-repo production pipeline
 * (@shorts-labs/signal: Recipe -> Scene -> Shot -> Assets -> Composition -> PilotTimeline),
 * which shells out to `remotion render` in packages/kinetic.
 */
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { runProductionPipeline } from "@shorts-labs/signal";
import type { RenderResult } from "./bundle.ts";
import { probe } from "./ffmpeg.ts";
import { REPO_ROOT } from "./paths.ts";
import type { RecipeSpec } from "./spec.ts";

export async function renderRecipe(spec: RecipeSpec, outDir: string, date: string): Promise<RenderResult> {
  mkdirSync(outDir, { recursive: true });
  const video = `${spec.slug}.mp4`;
  const outFile = join(outDir, video);
  const kineticPublic = join(REPO_ROOT, "packages/kinetic/public");
  // The kinetic composition reads a fixed, git-tracked e2e-timeline.json; restore it afterwards
  // so a render never leaves the working tree dirty.
  const fixed = join(kineticPublic, "e2e-timeline.json");
  const backup = existsSync(fixed) ? readFileSync(fixed) : null;
  try {
    const result = await runProductionPipeline({
      mode: spec.mode ?? "preview",
      recipe: spec.recipe as never,
      brief: { mock: true, voice: true, ...(spec.brief ?? {}) },
      output: {
        path: outFile,
        // gitignored scratch dir for mock asset PNGs (see .gitignore)
        assetDir: join(kineticPublic, "render-assets", spec.slug),
        timelineFile: "e2e-timeline.json",
      },
    });
    if (!result.success || !existsSync(outFile)) {
      const why = result.errors.map((e) => `${e.stage}: ${e.message}${e.detail ? ` (${e.detail})` : ""}`).join("\n  ");
      throw new Error(`pipeline failed\n  ${why}`);
    }
    if (result.timelinePath && existsSync(result.timelinePath)) {
      copyFileSync(result.timelinePath, join(outDir, "timeline.json"));
    }
    const out = probe(outFile);
    if (out.width !== 1080 || out.height !== 1920) throw new Error(`unexpected output size ${out.width}x${out.height}`);
    return {
      slug: spec.slug, kind: "recipe", date, outDir, video, probe: out,
      warnings: result.warnings.filter((w) => !w.startsWith("score:") || w.includes("FAIL")),
      details: { engine: "kinetic/remotion", scenes: result.timeline.scenes.length, mode: result.mode },
    };
  } finally {
    if (backup) writeFileSync(fixed, backup);
  }
}
