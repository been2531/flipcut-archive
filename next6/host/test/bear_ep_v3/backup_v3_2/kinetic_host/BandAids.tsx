import React from "react";
import { Img, interpolate, spring, staticFile } from "remotion";

/**
 * Extra band-aids for the 반창곰 host, drawn INSIDE HostLayer (so they follow squash / bounce / flip).
 * Slots are in head-local units of the drawn X width (anchors.head.w), rotated by the head tilt:
 *   u = right, v = down from the X centre. Order = the order they get added (1..5).
 * Newly added ones (index >= prev) slap on at `at` frames: scale 1.7→1, opacity in, small rotation wobble.
 */
export const BANDAID_SLOTS: { u: number; v: number; rot: number; s: number }[] = [
  { u: 0.74, v: 0.40, rot: 42, s: 0.82 }, // 1 right forehead
  { u: -0.72, v: 0.36, rot: -38, s: 0.7 }, // 2 left forehead
  { u: 0.0, v: 0.02, rot: 90, s: 0.72 }, // 3 vertical through the X (asterisk)
  { u: 0.98, v: -0.04, rot: 24, s: 0.46 }, // 4 right ear
  { u: -0.98, v: -0.04, rot: -24, s: 0.46 }, // 5 left ear
];
const ASPECT = 560 / 176; // overlay/bandaid.png

export const BandAids: React.FC<{
  src: string;
  head: { x: number; y: number; rot: number; w: number };
  px: [number, number];
  count: number;
  prev: number;
  at: number;
  frame: number;
  fps: number;
}> = ({ src, head, px, count, prev, at, frame, fps }) => {
  const [W, H] = px;
  const unit = head.w * W; // px of the source image
  const t = (head.rot * Math.PI) / 180;
  const n = Math.max(0, Math.min(BANDAID_SLOTS.length, Math.round(count)));
  return (
    <>
      {BANDAID_SLOTS.slice(0, n).map((sl, i) => {
        const isNew = i >= prev;
        const delay = at + (i - prev) * 5; // several new ones land 5 frames apart
        const k = isNew ? spring({ frame: frame - delay, fps, config: { damping: 10, stiffness: 240, mass: 0.6 } }) : 1;
        if (isNew && frame < delay) return null;
        const x = head.x * W + (sl.u * Math.cos(t) - sl.v * Math.sin(t)) * unit;
        const y = head.y * H + (sl.u * Math.sin(t) + sl.v * Math.cos(t)) * unit;
        const bw = sl.s * unit; // px
        const sc = isNew ? interpolate(k, [0, 1], [1.7, 1]) : 1;
        const wob = isNew ? (1 - k) * 18 : 0;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: `${(x / W) * 100}%`,
              top: `${(y / H) * 100}%`,
              width: `${(bw / W) * 100}%`,
              aspectRatio: `${ASPECT}`,
              transform: `translate(-50%, -50%) rotate(${(head.rot + sl.rot + wob).toFixed(2)}deg) scale(${sc.toFixed(4)})`,
              opacity: isNew ? Math.min(1, k * 1.6) : 1,
              filter: "drop-shadow(0 3px 2px rgba(40,70,60,0.35))",
            }}
          >
            <Img src={staticFile(src)} style={{ width: "100%", height: "100%", display: "block" }} />
            {isNew && frame - delay < 10 ? (
              <div
                style={{
                  position: "absolute",
                  left: "50%",
                  top: "50%",
                  width: `${60 + (frame - delay) * 14}%`,
                  aspectRatio: "1",
                  transform: "translate(-50%,-50%)",
                  borderRadius: "50%",
                  border: "8px solid rgba(255,255,255,0.9)",
                  opacity: 1 - (frame - delay) / 10,
                }}
              />
            ) : null}
          </div>
        );
      })}
    </>
  );
};
