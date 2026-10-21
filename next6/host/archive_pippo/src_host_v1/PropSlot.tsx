import React from "react";
import { Img, spring, staticFile } from "remotion";
import type { PropSlotMode } from "./types";

const pop = (frame: number, fps: number) =>
  spring({ frame, fps, durationInFrames: Math.round(fps * 0.25), config: { damping: 11, stiffness: 220, mass: 0.6 } });

/**
 * Topic-object cut-out. `hand` is rendered INSIDE HostLayer (positioned by % on the pose image, so it follows
 * squash/bounce/flip); `side` / `center` are frame-level and rendered by HostShort.
 */
export const PropSlot: React.FC<{
  src: string;
  mode: PropSlotMode;
  frame: number;
  fps: number;
  /** frame-level geometry (side/center) */
  width?: number;
  height?: number;
  hostX?: number;
  floorY?: number;
  hostH?: number;
  flip?: boolean;
  /** hand mode: anchor in % of the pose image */
  hand?: { x: number; y: number; rot: number };
}> = ({ src, mode, frame, fps, width = 1080, height = 1200, hostX = 0.5, floorY = 0.92, hostH = 660, flip, hand }) => {
  const s = pop(frame, fps);
  const img = <Img src={staticFile(src)} style={{ width: "100%", height: "auto", display: "block", filter: "drop-shadow(0 10px 14px rgba(0,0,0,0.35))" }} />;
  if (mode === "hand" && hand) {
    return (
      <div
        style={{
          position: "absolute",
          left: `${hand.x * 100}%`,
          top: `${hand.y * 100}%`,
          width: "62%",
          transform: `translate(-50%, -78%) ${flip ? "scaleX(-1)" : ""} rotate(${hand.rot}deg) scale(${s})`,
          transformOrigin: "50% 78%",
        }}
      >
        {img}
      </div>
    );
  }
  if (mode === "center") {
    const w = width * 0.58;
    const z = 1 + 0.06 * Math.min(1, frame / (fps * 2));
    return (
      <div style={{ position: "absolute", left: width / 2 - w / 2, top: height * 0.42 - w / 2, width: w, transform: `scale(${(s * z).toFixed(4)})` }}>{img}</div>
    );
  }
  // side: high beside the host, slow float
  const w = width * 0.36;
  const dir = flip ? -1 : 1;
  const cx = (hostX + dir * 0.27) * width;
  const cy = floorY * height - hostH * 0.9 + Math.sin((frame / fps) * Math.PI * 0.9) * 6;
  return <div style={{ position: "absolute", left: cx - w / 2, top: cy - w / 2, width: w, transform: `scale(${s})` }}>{img}</div>;
};
