import React from "react";
import type { PoseAnchors } from "./types";

/** v2 mouth overlay (off in v1): covers the drawn mouth with a body-colour patch, then 4 shapes by envelope. */
export const Mouth: React.FC<{ anchors: PoseAnchors; env: number }> = ({ anchors, env }) => {
  const m = anchors.mouth;
  const shape = env < 0.08 ? "closed" : env < 0.3 ? "small" : env < 0.6 ? "big" : "o";
  const w = m.w * 100;
  const inner = "#3A1F25", tongue = "#E8606A";
  return (
    <div
      style={{
        position: "absolute",
        left: `${m.cx * 100}%`,
        top: `${m.cy * 100}%`,
        width: `${w * 1.2}%`,
        transform: "translate(-50%, -50%)",
        aspectRatio: "1.2 / 1",
        pointerEvents: "none",
      }}
    >
      <svg viewBox="0 0 120 100" width="100%" height="100%">
        <ellipse cx="60" cy="50" rx="58" ry="40" fill={anchors.bodyColor ?? "#F4F5F7"} />
        {shape === "closed" && <path d="M30 45 Q60 62 90 45" stroke={inner} strokeWidth="7" fill="none" strokeLinecap="round" />}
        {shape === "small" && (
          <g>
            <path d="M35 40 Q60 70 85 40 Z" fill={inner} />
            <path d="M48 56 Q60 64 72 56 Z" fill={tongue} />
          </g>
        )}
        {shape === "big" && (
          <g>
            <path d="M22 32 Q60 92 98 32 Z" fill={inner} />
            <path d="M42 64 Q60 80 78 64 Q60 56 42 64 Z" fill={tongue} />
          </g>
        )}
        {shape === "o" && <ellipse cx="60" cy="50" rx="16" ry="22" fill={inner} />}
      </svg>
    </div>
  );
};
