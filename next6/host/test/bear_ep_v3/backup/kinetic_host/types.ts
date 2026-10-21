/** HostShort timeline (public/host/ep/<slug>/timeline.json). Frames are absolute at `fps`. */
export type CamMode = "in" | "out" | "panl" | "panr" | "punch" | "hold";
export type PropSlotMode = "hand" | "side" | "center";

export type HostCue = {
  start: number;
  end: number;
  /** E0-style full-frame plate (relative to public/), e.g. "host/ep/humid/E0.png". Overrides pose/bg. */
  full?: string;
  pose?: string; // "P01".."P30"
  bg?: string; // "B01".."B10"
  prop?: string; // cut-out PNG relative to public/
  propSlot?: PropSlotMode;
  flip?: boolean;
  cam?: CamMode;
  /** darken the whole cue (CTA cue 9 uses ~0.6) */
  dim?: number;
  /** extra band-aids on the host's head (0..5) on top of the drawn X. host_timeline.py carries the last value forward.
   *  When it rises vs the previous cue, the new ones slap on at `bandaidAt` frames into the cue (default 8). */
  bandaids?: number;
  bandaidAt?: number;
  /** cue role (hook|warning|wrong|right|number|tip|cta|sleep|neutral) — informational; pose defaults come from manifest.roles */
  role?: string;
  // ---- v2 (반창곰 "저지르곰" format). All times are frames relative to the cue start. ----
  /** host placement overrides: foot x (0..1 of frame width), floor y (0..1 of frame height), height (fraction of frame height) */
  hostX?: number;
  floorY?: number;
  hostH?: number;
  /** mid-cue changes (pose swap → squash/stretch; placement springs to the new values) */
  beats?: HostBeat[];
  /** white speech bubble next to the head (e.g. "괜찮곰~") */
  bubble?: { text: string; at: number; until?: number; side?: "l" | "r" };
  /** SVG emotion marks anchored to the head (sweat, bang "!", zzz, lines = fur standing up) or free (puff, spark, check) */
  emotes?: Emote[];
  /** cue-level camera/impact effects */
  fx?: Fx[];
  /** free-placed props (cut-outs or built-in SVG kinds) */
  props?: StageProp[];
  /** SVG cords in frame px (1080x1200) */
  cords?: { d: string; at?: number; until?: number; width?: number }[];
  /** count-up number card */
  card?: NumberCardSpec;
  /** red vignette strength 0..1 */
  alarm?: number;
};

export type HostBeat = { at: number; pose?: string; flip?: boolean; hostX?: number; floorY?: number; hostH?: number };
export type Emote = {
  kind: "sweat" | "bang" | "zzz" | "lines" | "puff" | "spark" | "check" | "smoke";
  at: number;
  until?: number;
  /** free position (frame fractions) for puff/spark/check/smoke; head-anchored kinds ignore it */
  x?: number;
  y?: number;
  s?: number;
};
export type Fx = {
  kind: "punch" | "shake" | "freeze" | "flash";
  at: number;
  dur?: number;
  amt?: number;
  /** zoom origin (frame fractions); default = host head */
  ox?: number;
  oy?: number;
};
export type StageProp = {
  /** cut-out PNG relative to public/, or a built-in: "@outlet" (Korean wall socket plate) */
  src: string;
  /** bottom-centre (frame fractions) and width (fraction of frame width) */
  x: number;
  y: number;
  w: number;
  rot?: number;
  front?: boolean;
  at?: number;
  brightness?: number;
  /** pulsing orange heat glow at (gx, gy) inside the prop box (fractions) */
  glow?: { at: number; until?: number; gx: number; gy: number; strength?: number };
  /** falls / slides out of frame from this frame */
  fall?: { at: number; dir?: 1 | -1 };
  shake?: { at: number; dur?: number };
  /** fade out from this frame (8 frames) */
  out?: number;
};
export type NumberCardSpec = { at: number; to: number; decimals?: number; suffix?: string; label?: string; x?: number; y?: number; size?: number };

export type HostTimeline = {
  fps: number;
  durationInFrames: number;
  width: number;
  height: number;
  /** envelope JSON relative to public/ ({fps, frames, values:number[]}) */
  envelope?: string | null;
  /** optional fixed overlay (e.g. the 'AI 재현 이미지' label.png, 1080x1200) */
  label?: string | null;
  seed?: number;
  /** v2 mouth overlay; v1 keeps it off (bounce only) */
  mouth?: boolean;
  /** band-aid overlay PNG relative to public/ (default host/overlay/bandaid.png) */
  bandaid?: string;
  cues: HostCue[];
};

export type PoseAnchors = {
  /** eye boxes [x, y, w, h] normalised to the pose image. Empty = no lid-patch blinks (반창곰 poses). */
  eyes: [number, number, number, number][];
  /** 반창곰: centre of the drawn band-aid X, head tilt (deg, + = clockwise on screen), X width (fraction of image width) */
  head?: { x: number; y: number; rot: number; w: number };
  /** eyes+muzzle box [x, y, w, h] (normalised) */
  face?: [number, number, number, number];
  /** source pixel size [w, h] of the pose image (needed to keep overlays square) */
  px?: [number, number];
  lidColor?: string;
  mouth: { cx: number; cy: number; w: number };
  /** contact point of the feet (normalised) */
  foot: [number, number];
  hand: { x: number; y: number; rot: number };
  bodyColor?: string;
  /** host height as a fraction of frame height (default 0.55) */
  heightFrac?: number;
};

export type BgMeta = {
  file: string;
  label?: string;
  tint?: string;
  tintAlpha?: number;
  brightness?: number;
  /** y (0..1 of frame) where the host's feet stand */
  floorY?: number;
  /** x (0..1 of frame) of the host's foot anchor */
  hostX?: number;
  /** object-position y for the 9:16 plate inside the 1080x1200 frame */
  focusY?: number;
  /** rim-light colour on the host */
  rim?: string;
};

export type HostLibrary = {
  anchors: Record<string, PoseAnchors>;
  bgs: Record<string, BgMeta>;
  manifest: { poses: Record<string, { file: string; placeholder?: boolean }>; bgs: Record<string, { file: string; placeholder?: boolean }> };
};

export const FADE_FRAMES = 6;
