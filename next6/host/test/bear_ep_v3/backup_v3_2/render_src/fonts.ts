import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname } from "node:path";

/**
 * Hangul-capable font resolution for burned-in captions (libass/fontconfig).
 *
 * Order: $SHORTS_SUB_FONT (family name) -> Pretendard -> Noto Sans CJK KR ->
 * Noto Sans KR -> Gothic A1 -> NanumGothic -> Apple SD Gothic Neo.
 * Optional $SHORTS_FONTS_DIR is passed to libass as an extra font directory
 * (drop Pretendard-*.otf/ttf there if it is not installed system-wide).
 */
export const FONT_CANDIDATES = [
  "Pretendard",
  "Noto Sans CJK KR",
  "Noto Sans KR",
  "Gothic A1",
  "NanumGothic",
  "Apple SD Gothic Neo",
];

export type ResolvedFont = { family: string; fontsDir?: string; source: string };

/** fc-list/fc-scan: PATH first, then Homebrew prefixes (macOS ffmpeg-full pulls in fontconfig). */
function fcBin(name: "fc-list" | "fc-scan"): string | undefined {
  const probe = (b: string) => spawnSync(b, ["--version"], { encoding: "utf8" }).error === undefined;
  if (probe(name)) return name;
  const ffm = spawnSync("which", ["ffmpeg"], { encoding: "utf8" }).stdout.trim();
  const dirs = ["/opt/homebrew/bin", "/usr/local/bin", ...(ffm ? [dirname(ffm)] : [])];
  return dirs.map((d) => `${d}/${name}`).find((b) => existsSync(b));
}

function koFamilies(fontsDir?: string): string[] {
  const fcList = fcBin("fc-list");
  const fcScan = fcBin("fc-scan");
  if (!fcList) {
    // macOS without fontconfig tools: Apple SD Gothic Neo ships with the OS.
    return existsSync("/System/Library/Fonts/AppleSDGothicNeo.ttc") ? ["Apple SD Gothic Neo"] : [];
  }
  const args = [":lang=ko", "family"];
  const env = { ...process.env };
  if (fontsDir && existsSync(fontsDir)) {
    // fontconfig picks up extra dirs through a generated config; keep it simple:
    // list the dir contents explicitly.
    const r = spawnSync(fcScan ?? "fc-scan", ["--format", "%{family}\n", fontsDir], { encoding: "utf8" });
    const extra = (r.stdout ?? "").split("\n").filter(Boolean);
    const sys = spawnSync(fcList, args, { encoding: "utf8", env });
    return [...extra, ...(sys.stdout ?? "").split("\n")].flatMap((l) => l.split(","));
  }
  const r = spawnSync(fcList, args, { encoding: "utf8", env });
  return (r.stdout ?? "").split("\n").flatMap((l) => l.split(","));
}

export function resolveKoreanFont(): ResolvedFont {
  const fontsDir = process.env.SHORTS_FONTS_DIR || undefined;
  const have = new Set(koFamilies(fontsDir).map((s) => s.trim().toLowerCase()).filter(Boolean));
  const wanted = process.env.SHORTS_SUB_FONT;
  const list = wanted ? [wanted, ...FONT_CANDIDATES] : FONT_CANDIDATES;
  for (const family of list) {
    if (have.has(family.toLowerCase())) {
      return {
        family,
        fontsDir,
        source: family === wanted ? "env SHORTS_SUB_FONT" : "auto",
      };
    }
  }
  throw new Error(
    "No Hangul-capable font found. Install one of: " +
      FONT_CANDIDATES.join(", ") +
      " (e.g. `apt install fonts-noto-cjk`), or set SHORTS_FONTS_DIR to a folder with Pretendard and " +
      "SHORTS_SUB_FONT=Pretendard.",
  );
}
