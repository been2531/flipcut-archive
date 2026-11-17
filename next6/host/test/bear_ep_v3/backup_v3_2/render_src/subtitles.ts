import { readFileSync } from "node:fs";
import { extname } from "node:path";

export type SubSegment = { start: number; end: number; text: string; color?: string };

/** "12.5" | 12.5 | "00:00:12,500" | "00:12.5" -> seconds */
export function parseTime(v: unknown): number {
  if (typeof v === "number" && Number.isFinite(v)) return v;
  if (typeof v !== "string") throw new Error(`invalid time: ${JSON.stringify(v)}`);
  const s = v.trim().replace(",", ".");
  if (/^\d+(\.\d+)?$/.test(s)) return Number(s);
  const parts = s.split(":");
  if (parts.length < 2 || parts.length > 3 || parts.some((p) => !/^\d+(\.\d+)?$/.test(p))) {
    throw new Error(`invalid time: ${JSON.stringify(v)}`);
  }
  return parts.reduce((acc, p) => acc * 60 + Number(p), 0);
}

export function parseSrt(src: string): SubSegment[] {
  const text = src.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").trim();
  if (!text) return [];
  const out: SubSegment[] = [];
  for (const block of text.split(/\n{2,}/)) {
    const lines = block.split("\n").map((l) => l.trimEnd());
    const ti = lines.findIndex((l) => l.includes("-->"));
    if (ti < 0) continue;
    const [a, b] = lines[ti].split("-->").map((s) => s.trim().split(/\s+/)[0]);
    const body = lines.slice(ti + 1).join("\n").trim();
    if (!body) continue;
    out.push({ start: parseTime(a), end: parseTime(b), text: body });
  }
  return out;
}

export function loadSubtitles(file: string): SubSegment[] {
  const raw = readFileSync(file, "utf8");
  if (extname(file).toLowerCase() === ".srt") return parseSrt(raw);
  return normalizeSegments(JSON.parse(raw));
}

export function normalizeSegments(data: unknown): SubSegment[] {
  const arr = Array.isArray(data)
    ? data
    : (data as { segments?: unknown[] } | null)?.segments;
  if (!Array.isArray(arr)) {
    throw new Error('subtitles JSON must be an array or { "segments": [...] }');
  }
  return arr.map((s, i) => {
    const o = s as Record<string, unknown>;
    const text = String(o.text ?? "").trim();
    if (!text) throw new Error(`subtitle #${i + 1}: empty text`);
    const color = o.color === undefined ? undefined : String(o.color);
    if (color !== undefined && !(color in COLORS)) throw new Error(`subtitle #${i + 1}: unknown color "${color}" (use ${Object.keys(COLORS).join("|")})`);
    return { start: parseTime(o.start), end: parseTime(o.end), text, ...(color ? { color } : {}) };
  });
}

/**
 * Keep only cues overlapping [segStart, segEnd] (source timeline) and shift them
 * so 0 = segment start. Cues are clipped to the segment.
 */
export function windowSegments(
  segs: SubSegment[],
  segStart: number,
  segEnd: number,
  timebase: "source" | "clip",
): SubSegment[] {
  const dur = segEnd - segStart;
  const shift = timebase === "source" ? segStart : 0;
  const out: SubSegment[] = [];
  for (const s of segs) {
    if (!(s.end > s.start)) throw new Error(`subtitle "${s.text.slice(0, 20)}": end must be > start`);
    const a = Math.max(0, s.start - shift);
    const b = Math.min(dur, s.end - shift);
    if (b - a > 0.05) out.push({ ...s, start: a, end: b });
  }
  return out.sort((x, y) => x.start - y.start);
}

export function warnOverlaps(segs: SubSegment[]): string[] {
  const w: string[] = [];
  for (let i = 1; i < segs.length; i++) {
    if (segs[i].start < segs[i - 1].end - 0.001) {
      w.push(`subtitle overlap: #${i} and #${i + 1} (${segs[i].start.toFixed(2)}s)`);
    }
  }
  return w;
}

export function assTime(t: number): string {
  const cs = Math.round(t * 100);
  const h = Math.floor(cs / 360000);
  const m = Math.floor((cs % 360000) / 6000);
  const s = Math.floor((cs % 6000) / 100);
  return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(cs % 100).padStart(2, "0")}`;
}

export function assEscape(text: string): string {
  return text
    .replace(/\\/g, "\\\\")
    .replace(/\{/g, "\\{")
    .replace(/\}/g, "\\}")
    .replace(/\n/g, "\\N");
}

/** Highlight colors as ASS &HBBGGRR& (note BGR order). */
export const COLORS: Record<string, string> = {
  white: "&HFFFFFF&",
  red: "&H3030FF&", // #FF3030
  yellow: "&H00E6FF&", // #FFE600
};

/**
 * Convert caption markup to ASS text. `{red}key line{/red}` switches the fill color
 * (also {yellow}, {white}); `{/red}` etc. return to the cue's base color. Everything
 * else is escaped literally. Unknown tags stay literal text.
 */
/**
 * Black Han Sans has no U+00B7, so a literal middle dot vanishes and
 * "예술·체육요원" reads as "예술 체육요원". Draw a square on the midline.
 * Coordinates are libass drawing pixels (y up from the baseline) at caption ~60px.
 */
const MIDDOT_DRAW = "{\\p1}m 2 -24 l 13 -24 l 13 -13 l 2 -13{\\p0}";

/** Channel accent for [[keyword]] marks: #C4141C lifted to #E0262E so it reads on dark/photo backgrounds. */
export const KEYWORD_ACCENT_DARK = "#E0262E";
/** On white bands the original deep red is readable as-is. */
export const KEYWORD_ACCENT_LIGHT = "#C4141C";

/** "#RRGGBB" → ASS "&HBBGGRR&". */
export function hexToAss(hex: string): string {
  const h = hex.replace("#", "");
  return `&H${h.slice(4, 6)}${h.slice(2, 4)}${h.slice(0, 2)}&`.toUpperCase();
}

/**
 * `[[단어]]` marks a reversal keyword: same font/weight, only the fill switches to the accent.
 * accent=null (disabled) just drops the brackets.
 */
export function keywordsToMarkup(text: string, accent: string | null): string {
  return text.replace(/\[\[(.+?)\]\]/g, (_, w) => (accent ? `{kw}${w}{/kw}` : w));
}

export function markupToAss(text: string, baseColor = "white", accent: string | null = KEYWORD_ACCENT_DARK): string {
  const base = baseColor.startsWith("&H") ? baseColor : COLORS[baseColor] ?? COLORS.white;
  text = keywordsToMarkup(text, accent);
  const re = /\{(\/?)(white|red|yellow|kw)\}/g;
  const paint = (chunk: string) => assEscape(chunk).replace(/·/g, MIDDOT_DRAW);
  let out = "";
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(text))) {
    out += paint(text.slice(last, m.index));
    out += m[1] ? `{\\c${base}}` : `{\\c${m[2] === "kw" ? hexToAss(accent!) : COLORS[m[2]]}}`;
    last = m.index + m[0].length;
  }
  out += paint(text.slice(last));
  return baseColor === "white" ? out : `{\\c${base}}${out}`;
}

/** How many title lines to reserve. Width is real glyph em, not one em per character. */
export function titleLineCount(title: string, fontSize: number, maxPx = 960): number {
  let lines = 0;
  for (const part of title.split("\n")) {
    lines += Math.max(1, Math.ceil((textWidthEm(part) * fontSize) / maxPx));
  }
  return lines || 1;
}

/** Approximate rendered width of a line in em (Hangul/CJK = 1, ASCII narrower). */
export function textWidthEm(line: string): number {
  let w = 0;
  for (const ch of line) {
    if (/\s/.test(ch)) w += 0.3;
    else if (/[0-9A-Za-z]/.test(ch)) w += 0.58;
    else if (/[.,:;!?'"()\-–—·’‘“”]/.test(ch)) w += 0.4;
    else w += 1;
  }
  return w;
}

/**
 * Shared letterbox numbers for a caption on the white band.
 * Title sits just above the window. Caption and credit sit below it.
 */
export function bandFrame(
  winTop: number,
  winBottom: number,
  capFont: number,
  titleFont: number,
  titleLines: number,
  canvasHeight = 1920,
): { titleY: number; captionMarginBottom: number; creditY: number } {
  return {
    titleY: Math.max(80, winTop - 28 - Math.round(titleLines * titleFont * 1.2)),
    captionMarginBottom: canvasHeight - (winBottom + 36 + capFont),
    creditY: winBottom + 36 + capFont + 28,
  };
}

/** Strip markup (for length checks). */
export function stripMarkup(text: string): string {
  return text.replace(/\{\/?(white|red|yellow|kw)\}/g, "").replace(/\[\[(.+?)\]\]/g, "$1");
}

export type AssOptions = {
  width: number;
  height: number;
  font: string;
  fontSize: number;
  /** px from bottom edge to the caption block (keep above Shorts UI) */
  marginBottom: number;
  /**
   * Caption fill. Default white with a black outline (over a clip).
   * "black" is for a caption sitting on the white band under the window.
   */
  captionPrimary?: "white" | "black";
  /** Accent hex for [[keyword]] marks in captions; null drops the marks. Default picks dark/light variant. */
  keywordColor?: string | null;
  /** Override the caption face. Default is `font`. */
  captionFont?: string;
  /** ASS Spacing. Negative pulls glyphs together (R3-C1 upright tight). */
  captionSpacing?: number;
  /** Outline width in px. Default 7 (white) or 0 (black-on-band). */
  captionOutline?: number;
  /** ASS Bold. -1 is the default faux-bold. 0 keeps a display face as drawn. */
  captionBold?: number;
  segments: SubSegment[];
  credit?: {
    text: string;
    position: "top" | "bottom" | "bottom-right";
    seconds?: number;
    fontSize: number;
    /** bottom-right only: y (px from top) where the credit's top edge sits */
    y?: number;
    /** bottom-right only: x of the right edge. Default width - 50. */
    x?: number;
    /** bottom-right only: text color, ASS BGR (default dark gray, for white bands) */
    color?: string;
    /** Face for the credit line. Default is the caption font. */
    font?: string;
  };
  /** Persistent top title bar (text part; the icon is an ffmpeg overlay). */
  titleBar?: {
    title: string;
    channel?: string;
    fontSize: number;
    onWhite: boolean;
    /** CSS-style weight. 800 is a step past the bold face. Omitted keeps the style bold flag. */
    fontWeight?: number;
    /** y of the title's top edge */
    titleY: number;
    /** left x of channel text and its center y (when channel is set) */
    channelX?: number;
    channelY?: number;
  };
  /**
   * Per-line title (R3-C1). When set, the single Title dialogue is skipped.
   * `y` is the top of the line (alignment 8). `primary` / `outlineColor` are ASS &HBBGGRR.
   */
  titleParts?: Array<{
    text: string;
    font: string;
    fontSize: number;
    y: number;
    primary: string;
    outline: number;
    outlineColor?: string;
    /** ASS Spacing. Negative pulls glyphs together. */
    spacing?: number;
    /** Extra blurred copy in the fill color, drawn behind the stroke. */
    glow?: number;
  }>;
  /** First-second hook: title parts scale 0.92→1 + fade + blur-in (staggered). */
  titleIntro?: Record<string, never>;
  /** opt-in: show the title (titleParts / titleBar) only from..to seconds (default whole clip) */
  titleStart?: number;
  titleEnd?: number;
  /** opt-in: credit line starts at this second (default 0) */
  creditStart?: number;
  /** Small series badge (e.g. "생활 안전·건강 #3"), top-left, fades in after the hook. */
  series?: { text: string; x: number; y: number; fontSize: number; start: number; dot?: string | null };
  /** Extra style lines / pre-built Dialogue lines (used by the cards renderer). */
  extraStyles?: string[];
  extraEvents?: string[];
  totalSeconds: number;
};

/** Build an ASS script: bottom-center captions, credit, optional title bar. */
export function buildAss(o: AssOptions): string {
  const c = o.credit;
  const creditFont = c?.font ?? o.font;
  const creditStyle =
    c?.position === "bottom-right"
      ? // plain small text, top-right anchored (an9), for white bands
        `Style: Credit,${creditFont},${c.fontSize},${c.color ?? "&H00555555"},&H000000FF,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,1,0,0,9,60,50,0,1`
      : `Style: Credit,${creditFont},${c?.fontSize ?? 34},&H00FFFFFF,&H000000FF,&H99000000,&H00000000,0,0,0,0,100,100,0,0,3,14,0,${c?.position === "bottom" ? 1 : 7},60,60,150,1`;
  const t = o.titleBar;
  const titleStyles = t
    ? [
        t.onWhite
          ? `Style: Title,${o.font},${t.fontSize},&H00111111,&H000000FF,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,8,60,60,0,1`
          : `Style: Title,${o.font},${t.fontSize},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,6,2,8,60,60,0,1`,
        `Style: Channel,${o.font},44,${t.onWhite ? "&H00222222" : "&H00FFFFFF"},&H000000FF,${t.onWhite ? "&H00FFFFFF" : "&H00000000"},&H00000000,-1,0,0,0,100,100,0,0,1,${t.onWhite ? 0 : 4},0,4,0,0,0,1`,
      ]
    : [];
  const head = [
    "[Script Info]",
    "ScriptType: v4.00+",
    `PlayResX: ${o.width}`,
    `PlayResY: ${o.height}`,
    "WrapStyle: 0",
    "ScaledBorderAndShadow: yes",
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    // bold white text, thick black outline
    o.captionPrimary === "black"
      ? `Style: Caption,${o.captionFont ?? o.font},${o.fontSize},&H00000000,&H000000FF,&H00FFFFFF,&H00000000,${o.captionBold ?? -1},0,0,0,100,100,${o.captionSpacing ?? 0},0,1,${o.captionOutline ?? 0},0,2,80,80,${o.marginBottom},1`
      : `Style: Caption,${o.captionFont ?? o.font},${o.fontSize},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,${o.captionBold ?? -1},0,0,0,100,100,${o.captionSpacing ?? 0},0,1,${o.captionOutline ?? 7},2,2,90,90,${o.marginBottom},1`,
    creditStyle,
    ...titleStyles,
    ...(o.titleParts ?? []).map(
      (p, i) =>
        `Style: Title${i},${p.font},${p.fontSize},${p.primary},&H000000FF,${p.outlineColor ?? "&H00000000"},&H00000000,0,0,0,0,100,100,${p.spacing ?? 0},0,1,${p.outline},0,8,40,40,0,1`,
    ),
    ...(o.extraStyles ?? []),
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
  ];
  const ev: string[] = [];
  const full = assTime(o.totalSeconds);
  const tS = assTime(Math.max(0, o.titleStart ?? 0));
  const tE = o.titleEnd !== undefined ? assTime(Math.min(o.titleEnd, o.totalSeconds)) : full;
  const tFad = o.titleStart || o.titleEnd !== undefined ? `\\fad(${o.titleStart ? 200 : 0},${o.titleEnd !== undefined ? 150 : 0})` : "";
  const parts = o.titleParts ?? [];
  for (const [i, p] of parts.entries()) {
    const text = assEscape(p.text);
    // hook intro: title is fully readable on frame 0 (views count from the first frame and most
    // swipes happen in the first second), so no alpha fade-in — only a small scale settle 96→100
    // (decelerating, 60ms stagger per part).
    const d = i * 60;
    const intro = (blurTo: number) =>
      o.titleIntro
        ? `\\fscx96\\fscy96\\t(${d},${d + 300},0.5,\\fscx100\\fscy100\\blur${blurTo})`
        : "";
    if (p.glow) {
      ev.push(
        `Dialogue: 1,${tS},${tE},Title${i},,0,0,0,,{\\pos(${o.width / 2},${p.y})${tFad}\\blur${p.glow}\\bord${p.outline + 2}\\c${p.primary}\\3c${p.primary}${intro(p.glow)}}${text}`,
      );
    }
    ev.push(`Dialogue: 2,${tS},${tE},Title${i},,0,0,0,,{\\pos(${o.width / 2},${p.y})${tFad}${intro(0)}}${text}`);
  }
  if (o.series) {
    const b = o.series;
    // Pretendard SemiBold, white @ ~75% (alpha &H40), hairline dark shadow for legibility on bright plates. No box.
    const st = assTime(Math.min(b.start, o.totalSeconds));
    const tx = b.dot ? b.x + Math.round(b.fontSize * 0.62) : b.x;
    if (b.dot) {
      const r = Math.max(4, Math.round(b.fontSize * 0.17)), cx = b.x + r, cy = b.y + Math.round(b.fontSize * 0.55);
      ev.push(
        `Dialogue: 4,${st},${full},Credit,,0,0,0,,{\\an7\\pos(0,0)\\bord0\\shad0\\1c${b.dot}\\1a&H10&\\fad(400,0)\\p1}m ${cx - r} ${cy} b ${cx - r} ${cy - r * 1.33} ${cx + r} ${cy - r * 1.33} ${cx + r} ${cy} b ${cx + r} ${cy + r * 1.33} ${cx - r} ${cy + r * 1.33} ${cx - r} ${cy}{\\p0}`,
      );
    }
    ev.push(
      `Dialogue: 4,${st},${full},Credit,,0,0,0,,{\\an7\\pos(${tx},${b.y})\\fnPretendard SemiBold\\fs${b.fontSize}\\b0\\fsp1\\1c&HFFFFFF&\\1a&H40&\\bord0\\shad1.5\\4c&H000000&\\4a&H90&\\fad(400,0)}${assEscape(b.text)}`,
    );
  }
  if (t && !o.titleParts?.length) {
    const weight = t.fontWeight ? `\\b${t.fontWeight}` : "";
    ev.push(`Dialogue: 2,${tS},${tE},Title,,0,0,0,,{\\pos(${o.width / 2},${t.titleY})${tFad}${weight}}${assEscape(t.title)}`);
    if (t.channel) {
      ev.push(`Dialogue: 2,${assTime(0)},${full},Channel,,0,0,0,,{\\pos(${t.channelX ?? 210},${t.channelY ?? 150})}${assEscape(t.channel)}`);
    }
  }
  if (c?.text) {
    const end = c.seconds && c.seconds > 0 ? Math.min(c.seconds, o.totalSeconds) : o.totalSeconds;
    const pos = c.position === "bottom-right" ? `{\\pos(${c.x ?? o.width - 50},${c.y ?? o.height - 120})}` : "";
    ev.push(`Dialogue: 1,${assTime(Math.max(0, o.creditStart ?? 0))},${assTime(end)},Credit,,0,0,0,,${pos}${assEscape(c.text)}`);
  }
  ev.push(...(o.extraEvents ?? []));
  for (const s of o.segments) {
    ev.push(`Dialogue: 0,${assTime(s.start)},${assTime(s.end)},Caption,,0,0,0,,${markupToAss(s.text, s.color ?? (o.captionPrimary === "black" ? "&H00000000&" : "white"), o.keywordColor === undefined ? (o.captionPrimary === "black" ? KEYWORD_ACCENT_LIGHT : KEYWORD_ACCENT_DARK) : o.keywordColor)}`);
  }
  return head.concat(ev, "").join("\n");
}
