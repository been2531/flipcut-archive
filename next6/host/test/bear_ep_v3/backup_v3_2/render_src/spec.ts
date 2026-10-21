import { readFileSync } from "node:fs";
import { dirname } from "node:path";

export type UploadMeta = {
  title: string;
  description?: string;
  tags?: string[];
  category?: string;
  visibility?: "private" | "unlisted" | "public";
  madeForKids?: boolean;
  /** Scheduled publish time, "YYYY-MM-DD HH:mm" in KST (or RFC3339). Forces private until then. */
  publishAt?: string;
  /** Source credit line — appended to the description in the upload bundle. */
  credit?: string;
};

type Base = {
  slug: string;
  /** YYYY-MM-DD output folder (defaults to today, Asia/Seoul) */
  date?: string;
  title?: string;
  upload?: UploadMeta;
};

export type RecipeSpec = Base & {
  kind: "recipe";
  /** Same shape as RecipePlanInput in @shorts-labs/signal (planning). */
  recipe: Record<string, unknown>;
  mode?: "preview" | "final";
  /** Passed to the production pipeline (e.g. { "voice": false }). */
  brief?: Record<string, unknown>;
};

export type StillScene = {
  seconds: number;
  caption?: string;
  /** Image path (relative to the spec file). Mutually exclusive with `color`. */
  image?: string;
  /** Generated gradient background (no image needed): [top, bottom] hex colors. */
  color?: [string, string];
  motion?: "kenburns_in" | "kenburns_out" | "pan_left" | "pan_right" | "still";
};

export type StillsSpec = Base & {
  kind: "stills";
  fps?: number;
  scenes: StillScene[];
  /** Optional background music path (relative to the spec file). */
  bgm?: string;
  bgmVolume?: number;
};

export type SubtitleSource =
  | string
  | Array<{ start: number | string; end: number | string; text: string; color?: "white" | "red" | "yellow" }>;

export type ClipSpec = Base & {
  kind: "clip";
  /** Source video path (relative to the spec file). Never committed to the repo. */
  source: string;
  segment: { start: number | string; end: number | string };
  /** Korean subtitles: path to .json/.srt (relative to spec) or inline cue array. */
  subtitles: SubtitleSource;
  /** Whether cue times are on the source timeline (default) or already clip-relative. */
  subtitleTimebase?: "source" | "clip";
  /** Required: on-screen source credit, e.g. "출처: ○○ 인터뷰 (유튜브)". */
  /**
   * "full" (default): clip fills the 9:16 frame (see `framing`).
   * "letterbox": white bands top/bottom, clip scaled to full width and centered
   * (신박쓰-style), with room for a persistent title bar above it.
   */
  layout?: "full" | "letterbox";
  /**
   * Series frame for every Short. "r3c1" is the locked letterbox
   * (video/channel/letterbox-layout/R3-C1-locked.jpg / LOCK.md): black bands, torn window,
     title 8px line gap + 50px above video,
   * grayscale plate, East Sea Dokdo + cyan Black Han Sans title, upright caption.
   * Title uses a newline: brush line, then punch line.
   */
  look?: "r3c1";
  letterbox?: {
    /** band color, default "#ffffff" */
    background?: string;
    /** max clip window height in px (default 1080); taller sources are cropped (focusY) */
    clipMaxHeight?: number;
    /** vertical center of the clip window in px (default 960) */
    clipCenterY?: number;
    /** 0..1 vertical focus when cropping a tall source (default 0.5) */
    focusY?: number;
    /** 0..1 horizontal focus for `fit: "cover"` (default 0.5). Width-fit ignores this. */
    focusX?: number;
    /** "width" (default) scales to 1080 wide. "cover" fills the window and crops. */
    fit?: "width" | "cover";
    /** Drop color on the plate. */
    grayscale?: boolean;
    /** "torn" draws the soft torn edge + white ribs over the window. */
    edge?: "straight" | "torn";
  };
  /** Persistent top title bar: optional round channel icon + channel name + one-line hook title. */
  titleBar?: {
    title: string;
    channel?: string;
    /** icon image path (relative to the spec file); never commit real channel art you do not own */
    icon?: string;
    fontSize?: number;
    /** OpenType weight for the title. 800 is ExtraBold, a step past the default bold face. */
    fontWeight?: number;
    /** opt-in: title visible only from start..end seconds (default: whole clip). Frame-0-clean hooks use start≈1.0 */
    start?: number;
    end?: number;
  };
  /**
   * End CTA: self-drawn generic subscribe button + cursor tap + "구독중" + sparkle/bell,
   * overlaid on the clip window for the last `seconds` (default 3.0). Default ON for look "r3c1";
   * set false to disable (already-published episodes keep false so re-renders stay identical).
   */
  endCta?: boolean | { seconds?: number; /** default true: blur the picture window behind the CTA; false keeps the picture clear (loop endings) */ glass?: boolean; /** default true: last caption starts at the ending start */ alignLastCue?: boolean };
  /**
   * Series badge, e.g. { name: "생활 안전·건강", no: 3 } → "생활 안전·건강 #3" small top-left (Pretendard,
   * white ~75%, tiny red dot). Fades in after the hook (1.2s). dot:false hides the red dot.
   */
  series?: { name: string; no: number; dot?: boolean };
  /** First-second hook: title pop-in + punch-in zoom + whoosh/impact SFX. Default ON for r3c1. */
  hookIntro?: boolean;
  /**
   * Opt-in loop ending (README_flags.md): over the last `seconds` (default 0.5) the whole frame cross-fades into
   * frame 0 of this render (optional `zoom` > 1 eases the picture window from `zoom` to 1.0; default 1.0 = pure cross-fade), so the last frame
   * equals the first frame and the Shorts replay reads as one continuous loop. Off unless set.
   */
  loopEnd?: boolean | { seconds?: number; zoom?: number };
  /**
   * Opt-in on-screen source line: small pill "출처 · 질병관리청" top-left inside the picture window.
   * text defaults to credit.text minus AI/generator parts (agency names only). Shown from `start` (default 2.2s,
   * the Rule A safety-info start, so the first frame stays text-free in the picture) to the end-CTA start.
   */
  sourceLine?: boolean | { text?: string; start?: number; end?: number; position?: "top-left" | "top-right" };
  /** Volume of the hook whoosh/impact SFX. Default 0.3. */
  hookSfxVolume?: number;
  /** Volume of the end-CTA SFX (tap/shimmer/bell) under the source mix. Default 0.35. */
  endCtaSfxVolume?: number;
  /** top/bottom = pill box; bottom-right = small plain text under the clip (letterbox) */
  credit: { text: string; position?: "top" | "bottom" | "bottom-right"; seconds?: number; /** opt-in: first second the credit shows (default 0) */ start?: number };
  framing?: {
    /** "crop" fills 9:16 by cropping; "fit-blur" keeps whole frame over a blurred backdrop. */
    mode?: "crop" | "fit-blur";
    /** 0..1 horizontal focus for crop (0 left, 0.5 center, 1 right). */
    focusX?: number;
    focusY?: number;
  };
  style?: {
    fontSize?: number;
    creditFontSize?: number;
    marginBottom?: number;
    /** r3c1 only: "tall" = 1200px picture window (62.5%), captions over the picture's lower part. Default standard 796px. */
    window?: "standard" | "tall";
    /** r3c1 window edge: "torn" (zigzag tear + white ribs) or "straight" (clean edge). Default: torn for standard, straight for tall. */
    edge?: "straight" | "torn";
    /** Caption sits on the white band under the window, in black. Same geometry as cards. */
    captionOnBand?: boolean;
    /**
     * Accent for `[[단어]]` keyword marks in subtitle text (same font/weight, color only).
     * Default: #E0262E on dark/photo, #C4141C on white bands. false = render marks as plain text.
     */
    keywordColor?: string | false;
    /** r3c1 title punch line (2nd line). Default "white" so red keywords are the only accent; "cyan" = legacy look; or "#RRGGBB". */
    titleColor?: "white" | "cyan" | string;
  };
  /**
   * "source" keeps the interview audio and burns Korean subtitles only.
   * "narration" speaks the subtitle lines in Korean and ducks the source.
   * "beat" drops the source audio and lays a self-synthesized beat (see `beat`) —
   * for silent/archival clips where subtitles carry the story.
   * "none" drops the source audio and keeps a silent stereo track (YouTube can still attach Shorts music).
   * Default "source".
   */
  audio?: "source" | "narration" | "beat" | "none" | "bgm";
  /** Audio (or video-with-audio) path when `audio` is "bgm". Relative to the spec file. */
  bgm?: string;
  bgmVolume?: number;
  /**
   * Generated beat for `audio: "beat"`.
   * `profile: "pulse"` (default) = looping kick/hat/pad via ffmpeg aevalsrc.
   * `profile: "tension"` = scripted get-louder bed with hard drops at `hits` (pure math wav, no samples).
   */
  beat?: {
    profile?: "pulse" | "tension";
    bpm?: number;
    volume?: number;
    /** Tension-profile hit times in seconds (clip timeline). Defaults match stapp-smile cues. */
    hits?: {
      drop?: number;
      whoosh?: number;
      brake?: number;
      pullback?: number;
      hit2?: number;
      resolve?: number;
      loopTail?: number;
    };
  };
  /** Narration voice. Ignored when audio is "source". */
  voice?: { voice?: string; rate?: string; pitch?: string; volume?: number };
  /** Single-pass EBU R128 loudness normalisation to -14 LUFS (default true). */
  loudnorm?: boolean;
};

/** Window-relative graphic elements for `cards` scenes (px, origin = window top-left). */
export type CardElement = { delay?: number; anim?: "fade" | "pop" | "slide" | "none" } & (
  | { type: "text"; text: string; x: number; y: number; size: number; color?: string; bold?: boolean; italic?: boolean; align?: "left" | "center" | "right"; outline?: number; outlineColor?: string; spacing?: number }
  | { type: "rect"; x: number; y: number; w: number; h: number; color?: string; alpha?: number; radius?: number; stroke?: { color: string; width: number } }
  | { type: "circle"; x: number; y: number; r: number; color?: string; alpha?: number; stroke?: { color: string; width: number } }
  | { type: "line"; x1: number; y1: number; x2: number; y2: number; width: number; color?: string; alpha?: number }
  | {
      type: "image";
      /** Path relative to the spec file. */
      src: string;
      x: number;
      y: number;
      w: number;
      h: number;
      /** Source rectangle in pixels, applied before scale-to-fill. */
      srcCrop?: { x: number; y: number; w: number; h: number };
      /** still | slow push-in | punch that opens tight and settles. Default still. */
      motion?: "still" | "push" | "punch" | "kenburns";
    }
);

export type CardScene = {
  /** Minimum on-screen seconds; extended to fit the voice-over (+0.45s). Default 2.4. */
  seconds?: number;
  /** Bottom caption (2 lines max, supports {red}…{/red}). */
  caption: string;
  /** Voice-over text; defaults to the caption with markup/newlines stripped. */
  voice?: string;
  /** Window background color for this scene (default layout.window.color). */
  bg?: string;
  /** Small source line under the clip window, bottom-right. */
  credit?: string;
  elements?: CardElement[];
};

/**
 * Clip-less version of the letterbox look: generated typographic/graphic cards
 * (ASS vector shapes + text) inside the window, same title bar / captions / credit,
 * optional Korean TTS voice-over and a self-generated beat. Rights-safe by construction.
 */
export type CardsSpec = Base & {
  kind: "cards";
  fps?: number;
  layout?: {
    background?: string;
    window?: { height?: number; centerY?: number; color?: string };
  };
  titleBar: { title: string; fontSize?: number };
  style?: {
    fontSize?: number;
    creditFontSize?: number;
    splitCaptionOver?: number;
    /** Caption sits on the white band under the window, in black. */
    captionOnBand?: boolean;
  };
  voice?: { backend?: "edge" | "none"; voice?: string; rate?: string; pitch?: string; volume?: number };
  beat?: { bpm?: number; volume?: number };
  scenes: CardScene[];
};

export type RenderSpec = RecipeSpec | StillsSpec | ClipSpec | CardsSpec;

export function loadSpec(file: string): { spec: RenderSpec; dir: string } {
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(file, "utf8"));
  } catch (e) {
    throw new Error(`cannot read spec ${file}: ${(e as Error).message}`);
  }
  return { spec: validateSpec(raw), dir: dirname(file) };
}

const SLUG = /^[a-z0-9][a-z0-9-]*$/;

export function validateSpec(raw: unknown): RenderSpec {
  const s = raw as Partial<RenderSpec> & Record<string, unknown>;
  if (!s || typeof s !== "object") throw new Error("spec must be a JSON object");
  if (!s.kind) throw new Error('spec.kind is required: "recipe" | "stills" | "clip" | "cards"');
  if (typeof s.slug !== "string" || !SLUG.test(s.slug)) {
    throw new Error("spec.slug must be short kebab-case (a-z0-9-)");
  }
  if (s.date !== undefined && !/^\d{4}-\d{2}-\d{2}$/.test(String(s.date))) {
    throw new Error("spec.date must be YYYY-MM-DD");
  }
  switch (s.kind) {
    case "recipe": {
      if (!s.recipe || typeof s.recipe !== "object") throw new Error("recipe spec needs `recipe` object");
      break;
    }
    case "stills": {
      const sc = (s as StillsSpec).scenes;
      if (!Array.isArray(sc) || sc.length === 0) throw new Error("stills spec needs non-empty `scenes`");
      sc.forEach((x, i) => {
        if (!(x.seconds > 0 && x.seconds <= 30)) throw new Error(`scenes[${i}].seconds must be 0..30`);
        if (!x.image && !x.color) throw new Error(`scenes[${i}] needs \`image\` or \`color\``);
        if (x.image && x.color) throw new Error(`scenes[${i}]: use either image or color`);
      });
      break;
    }
    case "cards": {
      const c = s as CardsSpec;
      if (!c.titleBar?.title?.trim()) throw new Error("cards spec needs titleBar.title");
      if (!Array.isArray(c.scenes) || c.scenes.length === 0) throw new Error("cards spec needs non-empty `scenes`");
      c.scenes.forEach((x, i) => {
        if (!x.caption?.trim()) throw new Error(`scenes[${i}].caption is required`);
        for (const el of x.elements ?? []) {
          if (el.type !== "image") continue;
          if (!el.src?.trim()) throw new Error(`scenes[${i}] image needs src`);
          if (!(el.w > 0 && el.h > 0)) throw new Error(`scenes[${i}] image needs positive w/h`);
          const crop = el.srcCrop;
          if (crop && !(crop.w > 0 && crop.h > 0)) throw new Error(`scenes[${i}] image srcCrop needs positive w/h`);
        }
      });
      break;
    }
    case "clip": {
      const c = s as ClipSpec;
      if (!c.source) throw new Error("clip spec needs `source` (video path)");
      if (!c.segment) throw new Error("clip spec needs `segment: {start,end}`");
      if (!c.subtitles) throw new Error("clip spec needs `subtitles` (json/srt path or inline array)");
      if (!c.credit?.text?.trim()) throw new Error("clip spec needs `credit.text` (source credit overlay)");
      if (c.layout && c.layout !== "full" && c.layout !== "letterbox") throw new Error('clip.layout must be "full" | "letterbox"');
      if (c.look !== undefined && c.look !== "r3c1") throw new Error('clip.look must be "r3c1"');
      if (c.look === "r3c1" && c.layout && c.layout !== "letterbox") throw new Error('clip.look "r3c1" requires layout "letterbox"');
      if (c.titleBar && !c.titleBar.title?.trim()) throw new Error("clip.titleBar.title is required");
      if (c.audio && c.audio !== "source" && c.audio !== "narration" && c.audio !== "beat" && c.audio !== "none" && c.audio !== "bgm") {
        throw new Error('clip.audio must be "source" | "narration" | "beat" | "none" | "bgm"');
      }
      if (c.audio === "bgm" && !c.bgm?.trim()) throw new Error('clip.audio "bgm" needs a bgm path');
      break;
    }
    default:
      throw new Error(`unknown spec.kind: ${String(s.kind)}`);
  }
  return s as RenderSpec;
}
