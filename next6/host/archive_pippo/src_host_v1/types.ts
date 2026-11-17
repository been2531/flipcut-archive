/** HostShort timeline (public/host/ep/<slug>/timeline.json). Frames are absolute at `fps`. */
export type CamMode = "in" | "out" | "panl" | "panr" | "punch";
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
};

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
  cues: HostCue[];
};

export type PoseAnchors = {
  /** eye boxes [x, y, w, h] normalised to the pose image */
  eyes: [number, number, number, number][];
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
