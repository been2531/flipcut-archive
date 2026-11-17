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
  // ---- v3 (shot-based episodes). Frames relative to the cue start. All optional; v1/v2 timelines unchanged. ----
  /** no host in this shot (inserts, data cards, right-way demonstrations) */
  noHost?: boolean;
  /** free image plate (relative to public/) with its own camera move, instead of the bg library plate */
  plate?: PlateSpec;
  /** reusable graphic widgets (StampX, CheckBadge, ElectricTrace, Gauge, HeatHaze, StatCard) */
  widgets?: Widget[];
  /** full-screen number card (replaces the scene) */
  fullCard?: FullCardSpec;
  /** fixed branded end-card background + buttons (host is drawn on top as usual) */
  endCard?: EndCardSpec;
  /** hard cut into this cue (no crossfade) */
  cut?: boolean;
};

export type PlateCam = { z: number; x: number; y: number };
export type PlateSpec = {
  src: string;
  /** zoom (1 = cover) and focus point (0..1 of the image) at the start / end of the cue */
  from: PlateCam;
  to?: PlateCam;
  brightness?: number;
  /** image width / height (default 9/16) */
  aspect?: number;
  /** multiply tint */
  tint?: string;
  tintAlpha?: number;
};
export type WidgetBase = { at: number; until?: number };
export type Widget =
  | (WidgetBase & { kind: "stampX"; x: number; y: number; size: number; rot?: number; color?: string })
  | (WidgetBase & { kind: "check"; x: number; y: number; size: number })
  | (WidgetBase & { kind: "trace"; pts: [number, number][]; dur: number; width?: number })
  | (WidgetBase & { kind: "gauge"; x: number; y: number; size: number; to: number; label?: string; warn?: string })
  | (WidgetBase & { kind: "heat"; x: number; y: number; w: number; h: number; strength?: number })
  | (WidgetBase & { kind: "stat"; x: number; y: number; value: number; decimals?: number; suffix?: string; label?: string; size?: number; ring?: boolean })
  | (WidgetBase & { kind: "sparkles"; x: number; y: number; size: number; n?: number })
  /** keyframed cut-out (e.g. a paw insert): centre x/y, width (fractions), rotation; eased between keys (t in frames) */
  | (WidgetBase & { kind: "img"; src: string; w: number; keys: { t: number; x: number; y: number; rot?: number; s?: number }[]; shadow?: boolean })
  /** full-frame darkening ramp (e.g. power off) */
  | (WidgetBase & { kind: "shade"; to: number; dur?: number; color?: string })
  /** Korean wall socket (round well, two round pins, ground clips); optional plug that pushes in at plugAt */
  | (WidgetBase & { kind: "socket"; x: number; y: number; size: number; plugAt?: number; cable?: string; gang?: 1 | 2 })
  /** wispy translucent smoke (noise-displaced, drifting) */
  | (WidgetBase & { kind: "smoke"; x: number; y: number; size: number; dur?: number; puff?: boolean });
export type FullCardSpec = {
  at: number;
  value: number;
  suffix?: string;
  label?: string;
  bars?: { label: string; value: number }[];
  barsAt?: number;
  note?: string;
};
export type EndCardSpec = {
  /** band-aid count shown on the counter badge (the only per-episode variable) */
  bandaids: number;
  /** press times (frames from cue start) for 구독, 좋아요, 알림 */
  presses?: [number, number, number];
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
  /** v3.1 opt-in: extra CSS filter (colour grade to match the plate), and a soft contact shadow under the prop */
  filter?: string;
  contact?: { w?: number; opacity?: number };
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
  /** v3: hard cuts between all cues (no 6-frame crossfade) */
  cuts?: boolean;
  /** v3: loop seam — over the last N frames the final cue whip-pans out and cue 0 (frozen at its frame 0) whips in */
  loopWhip?: number;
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
