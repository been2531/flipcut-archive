import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { deflateSync } from "node:zlib";

/** OFL fonts bundled with the locked series frame. */
export const R3C1_FONTS_DIR = join(
  dirname(fileURLToPath(import.meta.url)),
  "../../../video/channel/letterbox-layout/fonts",
);

/**
 * Locked series frame (`video/channel/letterbox-layout/R3-C1-locked.jpg`).
 *
 * All FlipCut Shorts use this look. Title **size** is series-fixed (copy changes per short):
 * brush 90 / punch 110 / 15px ink gap — do not shrink back to 58/70.
 * Geometry (ink-measured on 1080×1920):
 * - window top = clipCenterY - clipMaxHeight/2 = 502
 * - 15px between brush and cyan punch lines
 * - 50px from punch ink bottom to the video window top
 * ASS titleParts use alignment 8 (y = top of line).
 */
export const R3C1 = {
  clipMaxHeight: 796,
  clipCenterY: 900,
  background: "#000000",
  brushFont: "East Sea Dokdo",
  punchFont: "Black Han Sans",
  captionFont: "Black Han Sans",
  /** Series-locked. Large title for feed/search. */
  brushSize: 90,
  /** Series-locked. Large cyan punch line. */
  punchSize: 110,
  /** Top of brush line (ASS an8). */
  brushY: 279,
  /** Top of cyan punch line (ASS an8). */
  punchY: 365,
  /** Locked air between brush ink bottom and punch ink top. */
  titleLineGap: 15,
  /** Locked air between punch ink bottom and video window top (y=502). */
  titleAboveVideo: 50,
  captionSize: 60,
  captionSpacing: -2,
  captionOutline: 7,
  /** #00EBFF as ASS &HBBGGRR */
  cyan: "&H00FFEB00",
  creditColor: "&H00C8C8C8",
  creditSize: 22,
  rib: 8,
} as const;

/**
 * Opt-in tall window (clip.json `style.window: "tall"`): picture 1200px = 62.5% of 1920 (standard 796 = 41%).
 * Title band moves up 100px (same sizes/gap), captions sit on the lower part of the picture
 * (outline + soft shadow), credit just under the window. Sources should be 1080x1200 to avoid upscaling.
 */
export const R3C1_TALL = {
  clipMaxHeight: 1200,
  clipCenterY: 1000,
  brushY: 179,
  punchY: 265,
  /** caption bottom edge 60px above the window bottom (y 1540) */
  captionMarginBottom: 1920 - 1540,
  creditY: 1622,
} as const;

function hash(n: number): number {
  let x = (n >>> 0) * 374761393 + 668265263;
  x = Math.imul(x ^ (x >>> 13), 1274126177);
  return (x ^ (x >>> 16)) >>> 0;
}

/**
 * Paper tear matched to the locked plate: sharp peaks with uneven width and height.
 * Top and bottom use different seeds so they don't mirror.
 */
export function tearDepth(x: number, edge: "top" | "bottom" = "top"): number {
  const seed = edge === "top" ? 3 : 9;
  let cursor = 0;
  for (let i = 0; i < 80; i++) {
    const width = 16 + (hash(i * 13 + seed) % 26);
    const next = cursor + width;
    if (x < next) {
      const t = width === 0 ? 0 : (x - cursor) / width;
      const a = 14 + (hash(i * 19 + seed) % 38);
      const b = 14 + (hash((i + 1) * 19 + seed) % 38);
      return Math.round(a + (b - a) * t);
    }
    cursor = next;
  }
  return 28;
}

function crc32(buf: Buffer): number {
  let c = ~0;
  for (let i = 0; i < buf.length; i++) {
    c ^= buf[i];
    for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1));
  }
  return ~c >>> 0;
}

function pngChunk(type: string, data: Buffer): Buffer {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length);
  const body = Buffer.concat([Buffer.from(type), data]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(body));
  return Buffer.concat([len, body, crc]);
}

/** Full-canvas RGBA overlay: straight white ribs + soft torn black edge over the window. */
export function writeTornOverlay(path: string, clipTop: number, clipHeight: number, width = 1080, height = 1920): void {
  const rgba = Buffer.alloc(width * height * 4);
  const clipBottom = clipTop + clipHeight;
  const rib = R3C1.rib;
  const set = (x: number, y: number, r: number, g: number, b: number, a: number) => {
    if (y < 0 || y >= height || x < 0 || x >= width) return;
    const i = (y * width + x) * 4;
    rgba[i] = r;
    rgba[i + 1] = g;
    rgba[i + 2] = b;
    rgba[i + 3] = a;
  };
  for (let x = 0; x < width; x++) {
    const topD = tearDepth(x, "top");
    const botD = tearDepth(x, "bottom");
    for (let y = clipTop - rib; y < clipTop; y++) set(x, y, 255, 255, 255, 255);
    for (let y = clipTop; y < clipTop + topD; y++) set(x, y, 0, 0, 0, 255);
    for (let y = clipBottom - botD; y < clipBottom; y++) set(x, y, 0, 0, 0, 255);
    for (let y = clipBottom; y < clipBottom + rib; y++) set(x, y, 255, 255, 255, 255);
  }
  const raw = Buffer.alloc(height * (1 + width * 4));
  for (let y = 0; y < height; y++) {
    const row = y * (1 + width * 4);
    raw[row] = 0;
    rgba.copy(raw, row + 1, y * width * 4, (y + 1) * width * 4);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8;
  ihdr[9] = 6;
  const png = Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk("IHDR", ihdr),
    pngChunk("IDAT", deflateSync(raw)),
    pngChunk("IEND", Buffer.alloc(0)),
  ]);
  writeFileSync(path, png);
}
