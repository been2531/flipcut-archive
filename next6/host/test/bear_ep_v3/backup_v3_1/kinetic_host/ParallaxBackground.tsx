import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { camAt } from "./camera";
import type { BgMeta, CamMode } from "./types";

/** Slow layer: 9:16 plate covered into the 1080x1200 frame, scale 1.06→1.12 / ±2% pan, per-bg tint. */
export const ParallaxBackground: React.FC<{
  bg: BgMeta;
  frame: number;
  len: number;
  cam?: CamMode;
}> = ({ bg, frame, len, cam }) => {
  const c = camAt(cam, frame, len);
  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#080E22" }}>
      <Img
        src={staticFile(`host/${bg.file}`)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          objectPosition: `50% ${Math.round((bg.focusY ?? 0.6) * 100)}%`,
          transform: `translateX(${(c.bgX * 100).toFixed(3)}%) scale(${c.bgScale.toFixed(4)})`,
          filter: bg.brightness && bg.brightness !== 1 ? `brightness(${bg.brightness})` : undefined,
        }}
      />
      {bg.tint ? (
        <AbsoluteFill style={{ backgroundColor: bg.tint, opacity: bg.tintAlpha ?? 0.15, mixBlendMode: "multiply" }} />
      ) : null}
    </AbsoluteFill>
  );
};

/** Same navy grade as the PIL GR step (start 0.70, strength 0.55, #080E22) + a slightly darker top third. */
export const Grade: React.FC<{ start?: number; strength?: number }> = ({ start = 0.7, strength = 0.55 }) => (
  <AbsoluteFill
    style={{
      background:
        `linear-gradient(to bottom, rgba(8,14,34,0) ${start * 100}%, rgba(8,14,34,${strength}) 100%),` +
        `linear-gradient(to bottom, rgba(0,0,0,0.28) 0%, rgba(0,0,0,0) 33%)`,
    }}
  />
);
