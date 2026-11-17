import { dirname, isAbsolute, resolve } from "node:path";
import { fileURLToPath } from "node:url";

/** Repo root (…/packages/render/src -> repo). */
export const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");

export function today(): string {
  // Asia/Seoul calendar date (matches video/out/YYYY-MM-DD convention).
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul" }).format(new Date());
}

/** Resolve a path relative to a base dir (spec file dir), falling back to repo root. */
export function resolveFrom(baseDir: string, p: string): string {
  if (isAbsolute(p)) return p;
  return resolve(baseDir, p);
}

export function resolveRepo(p: string): string {
  return isAbsolute(p) ? p : resolve(REPO_ROOT, p);
}
