import React from "react";
import { Img, spring, staticFile } from "remotion";
import { camAt, lidAt } from "./camera";
import { BandAids } from "./BandAids";
import { Mouth } from "./Mouth";
import { PropSlot } from "./PropSlot";
import type { BgMeta, CamMode, PoseAnchors } from "./types";

/**
 * Fast layer: host pose cut-out anchored at the feet. Squash→overshoot on pose change, envelope bounce,
 * seeded blinks (eyelid patches over the anchor eye boxes), flip, contact shadow, rim light matched to the bg.
 */
export const HostLayer: React.FC<{
  src: string;
  anchors: PoseAnchors;
  bg: BgMeta;
  frame: number; // frame within the cue
  absFrame: number;
  len: number;
  fps: number;
  height: number;
  width: number;
  cam?: CamMode;
  flip?: boolean;
  poseChanged: boolean;
  env: number;
  blinks: number[];
  mouth?: boolean;
  handProp?: string;
  bandaids?: number;
  prevBandaids?: number;
  bandaidAt?: number;
  bandaidSrc?: string;
  /** v2 placement override (foot x / floor y as frame fractions, h = height fraction) */
  place?: { x: number; floor: number; h: number };
  /** v2: frames since the last pose change (cue start or beat); undefined = use poseChanged + frame */
  sqFrame?: number;
  /** v2: stronger squash/stretch (0.85 → 1.08 overshoot) */
  bouncy?: boolean;
}> = ({ src, anchors, bg, frame, absFrame, len, fps, height, width, cam, flip, poseChanged, env, blinks, mouth, handProp, bandaids, prevBandaids, bandaidAt, bandaidSrc, place, sqFrame, bouncy }) => {
  const c = camAt(cam, frame, len);
  const hostH = height * (place?.h ?? anchors.heightFrac ?? 0.55);
  const [fx, fy] = anchors.foot;
  const sqF = sqFrame ?? (poseChanged ? frame : 999);
  const sq = sqF < 60 ? spring({ frame: sqF, fps, config: { damping: bouncy ? 7 : 9, stiffness: 260, mass: 0.55 } }) : 1;
  const sq0 = bouncy ? 0.84 : 0.92;
  const sy = (sq0 + (1 - sq0) * sq) * (1 + env * 0.03);
  const sx = 1 + (1 - sq0 - (1 - sq0) * sq) * 0.6;
  const lift = env * 6;
  const left = ((place?.x ?? bg.hostX ?? 0.5) + c.hostX) * width;
  const top = (place?.floor ?? bg.floorY ?? 0.92) * height;
  const lid = lidAt(blinks, absFrame);
  const rim = bg.rim ?? "#6FA8FF";
  const mask = `url(${staticFile(src)})`;
  return (
    <div
      style={{
        position: "absolute",
        left,
        top,
        height: hostH,
        transform: `translate(${-fx * 100}%, ${-fy * 100}%) translateY(${-lift}px) scale(${(c.hostScale * sx * (flip ? -1 : 1)).toFixed(4)}, ${(c.hostScale * sy).toFixed(4)})`,
        transformOrigin: `${fx * 100}% ${fy * 100}%`,
      }}
    >
      {/* contact shadow (behind) */}
      <div
        style={{
          position: "absolute",
          left: `${fx * 100}%`,
          top: `${fy * 100}%`,
          width: "62%",
          height: hostH * 0.06,
          transform: "translate(-50%, -50%)",
          borderRadius: "50%",
          background: "rgba(0,0,0,1)",
          opacity: 0.35 * (1 - env * 0.25),
          filter: "blur(10px)",
        }}
      />
      <Img src={staticFile(src)} style={{ height: hostH, width: "auto", display: "block", position: "relative" }} />
      {/* rim light from frame-right (gradient flips with the host so it stays on screen-right) */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: `linear-gradient(${flip ? "to right" : "to left"}, ${rim}AA 0%, ${rim}00 42%)`,
          mixBlendMode: "screen",
          WebkitMaskImage: mask,
          maskImage: mask,
          WebkitMaskSize: "100% 100%",
          maskSize: "100% 100%",
        }}
      />
      {bg.tint ? (
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundColor: bg.tint,
            opacity: (bg.tintAlpha ?? 0.15) * 0.8,
            mixBlendMode: "multiply",
            WebkitMaskImage: mask,
            maskImage: mask,
            WebkitMaskSize: "100% 100%",
            maskSize: "100% 100%",
          }}
        />
      ) : null}
      {/* eyelids */}
      {lid > 0
        ? anchors.eyes.map(([x, y, w, h], i) => (
            <div
              key={i}
              style={{
                position: "absolute",
                left: `${x * 100}%`,
                top: `${y * 100}%`,
                width: `${w * 100}%`,
                height: `${h * 100}%`,
                borderRadius: "50%",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: "100%",
                  height: `${Math.min(100, lid * 104)}%`,
                  background: anchors.lidColor ?? anchors.bodyColor ?? "#F4F5F7",
                  borderBottom: lid > 0.9 ? "3px solid #3B3F47" : "2px solid rgba(59,63,71,0.6)",
                  borderBottomLeftRadius: "50% 30%",
                  borderBottomRightRadius: "50% 30%",
                }}
              />
            </div>
          ))
        : null}
      {mouth ? <Mouth anchors={anchors} env={env} /> : null}
      {bandaids && anchors.head ? (
        <BandAids
          src={bandaidSrc ?? "host/overlay/bandaid.png"}
          head={anchors.head}
          px={anchors.px ?? [1000, 1000]}
          count={bandaids}
          prev={prevBandaids ?? 0}
          at={bandaidAt ?? 8}
          frame={frame}
          fps={fps}
        />
      ) : null}
      {handProp ? <PropSlot src={handProp} mode="hand" frame={frame} fps={fps} hand={anchors.hand} flip={flip} /> : null}
    </div>
  );
};
