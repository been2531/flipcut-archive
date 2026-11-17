export { HostShort, type HostShortProps } from "./HostShort";
export { HostLayer } from "./HostLayer";
export { ParallaxBackground, Grade } from "./ParallaxBackground";
export { PropSlot } from "./PropSlot";
export { Mouth } from "./Mouth";
export { BandAids, BANDAID_SLOTS } from "./BandAids";
export { useEnvelope, useJson } from "./useEnvelope";
export * from "./types";

import { staticFile } from "remotion";
import type { HostTimeline } from "./types";

/** calculateMetadata helper: --props='{"timeline":"host/ep/<slug>/timeline.json"}' */
export async function loadHostTimeline(file: string) {
  const res = await fetch(staticFile(file));
  if (!res.ok) throw new Error(`host timeline ${file}: HTTP ${res.status}`);
  const data = (await res.json()) as HostTimeline;
  return {
    durationInFrames: data.durationInFrames,
    fps: data.fps ?? 30,
    width: data.width ?? 1080,
    height: data.height ?? 1200,
    props: { timeline: file, data },
  };
}
export * from "./Stage";
export * from "./Widgets";
