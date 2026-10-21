import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile } from "remotion";
import type { Emote, Fx, NumberCardSpec, StageProp } from "./types";

/** v2 stage layer for the 반창곰 "저지르곰" format: bubble, SVG emotes, props, cords, number card, cue fx. */
export const FONT_POP = "'Black Han Sans', 'Noto Sans KR', 'Noto Sans CJK KR', sans-serif";
export const FONT_UI = "'Noto Sans KR', 'Noto Sans CJK KR', sans-serif";

const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const pop = (f: number, fps: number, damping = 10) => (f < 0 ? 0 : spring({ frame: f, fps, config: { damping, stiffness: 240, mass: 0.6 } }));

// ---------------------------------------------------------------- fx
export type FxState = { scale: number; ox: number; oy: number; tx: number; ty: number; flash: number; frozenAt: number | null; desat: number };
/** Combined camera effect for one cue at `frame`. `head` = default zoom origin (px). */
export function fxAt(list: Fx[] | undefined, frame: number, fps: number, W: number, H: number, head: { x: number; y: number }): FxState {
  const st: FxState = { scale: 1, ox: head.x, oy: head.y, tx: 0, ty: 0, flash: 0, frozenAt: null, desat: 0 };
  for (const f of list ?? []) {
    const d = frame - f.at;
    if (d < 0) continue;
    const dur = f.dur ?? (f.kind === "flash" ? 4 : f.kind === "shake" ? 10 : f.kind === "freeze" ? 6 : 999);
    if (f.kind === "punch") {
      const k = spring({ frame: d, fps, config: { damping: 14, stiffness: 300, mass: 0.5 } });
      const rel = d > dur ? interpolate(d - dur, [0, 8], [1, 0.35], { extrapolateRight: "clamp" }) : 1;
      st.scale *= 1 + (f.amt ?? 0.12) * k * rel;
      if (f.ox !== undefined) st.ox = f.ox * W;
      if (f.oy !== undefined) st.oy = f.oy * H;
    } else if (f.kind === "shake" && d < dur) {
      const a = (f.amt ?? 16) * (1 - d / dur);
      st.tx += a * Math.sin(d * 2.9);
      st.ty += a * 0.6 * Math.cos(d * 3.7);
    } else if (f.kind === "flash" && d < dur) {
      st.flash = Math.max(st.flash, (f.amt ?? 0.85) * (1 - d / dur));
    } else if (f.kind === "freeze" && d < dur) {
      st.frozenAt = f.at;
      st.desat = 0.55;
    }
  }
  return st;
}

// ---------------------------------------------------------------- bubble
export const Bubble: React.FC<{ text: string; f: number; until?: number; headX: number; headY: number; hw: number; side: "l" | "r"; W: number; fps: number }> = ({ text, f, until, headX, headY, hw, side, W, fps }) => {
  if (f < 0 || (until !== undefined && f > until + 6)) return null;
  const k = pop(f, fps, 9) * (until !== undefined && f > until ? 1 - (f - until) / 6 : 1);
  const fs = 64;
  const bw = text.length * fs * 0.92 + 70;
  const bh = fs + 44;
  const dir = side === "r" ? 1 : -1;
  let cx = headX + dir * (hw * 0.55 + bw * 0.5);
  cx = clamp(cx, bw / 2 + 24, W - bw / 2 - 24);
  const cy = Math.max(120 + bh / 2, headY - hw * 0.55);
  // tail points from bubble edge toward the head
  const tx = clamp(headX + dir * hw * 0.25, cx - bw / 2 + 30, cx + bw / 2 - 30);
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", pointerEvents: "none" }}>
      <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <g transform={`translate(${cx} ${cy}) scale(${k}) translate(${-cx} ${-cy})`}>
          <path d={`M ${tx - 22} ${cy + bh / 2 - 6} L ${tx - dir * 6} ${cy + bh / 2 + 34} L ${tx + 22} ${cy + bh / 2 - 6} Z`} fill="#fff" stroke="#2B2F36" strokeWidth={6} strokeLinejoin="round" />
          <rect x={cx - bw / 2} y={cy - bh / 2} width={bw} height={bh} rx={bh / 2} fill="#fff" stroke="#2B2F36" strokeWidth={6} />
          <path d={`M ${tx - 19} ${cy + bh / 2 - 4} L ${tx + 19} ${cy + bh / 2 - 4}`} stroke="#fff" strokeWidth={9} />
          <text x={cx} y={cy + fs * 0.36} textAnchor="middle" fontFamily={FONT_POP} fontSize={fs} fill="#1E2A2A">
            {text}
          </text>
        </g>
      </svg>
    </div>
  );
};

// ---------------------------------------------------------------- emotes
export const EmoteView: React.FC<{ e: Emote; f: number; fps: number; headX: number; headY: number; hw: number; W: number; H: number; flip?: boolean }> = ({ e, f, fps, headX, headY, hw, W, H, flip }) => {
  const d = f - e.at;
  if (d < 0 || (e.until !== undefined && f > e.until)) return null;
  const k = pop(d, fps, 8);
  const s = (e.s ?? 1) * hw;
  const side = flip ? -1 : 1;
  const wrap = (x: number, y: number, child: React.ReactNode, sc = k) => (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible", pointerEvents: "none" }}>
      <g transform={`translate(${x} ${y}) scale(${sc})`}>{child}</g>
    </svg>
  );
  switch (e.kind) {
    case "bang": {
      // polished "!": gradient body, dark ink outline over a white keyline, gloss streak, squash-pop + wobble, 3 burst ticks
      const wob = Math.sin(d * 0.9) * 5 * Math.exp(-d / 30);
      const sq = d < 10 ? 1 + 0.18 * Math.sin((d / 10) * Math.PI) : 1;
      const gid = `bang${e.at}`;
      const body = `M ${-s * 0.1} ${-s * 0.56} Q 0 ${-s * 0.62} ${s * 0.1} ${-s * 0.56} L ${s * 0.055} ${s * 0.04} Q 0 ${s * 0.08} ${-s * 0.055} ${s * 0.04} Z`;
      const ticks = [-40, 0, 40].map((a, i) => {
        const ar = ((a - 90) * Math.PI) / 180, t = clamp((d - 2) / 10, 0, 1);
        const r0 = s * (0.68 + 0.1 * t), r1 = r0 + s * 0.16 * (1 - t * 0.6);
        return <line key={i} x1={Math.cos(ar) * r0} y1={Math.sin(ar) * r0 - s * 0.2} x2={Math.cos(ar) * r1} y2={Math.sin(ar) * r1 - s * 0.2} stroke="#FF3B30" strokeWidth={s * 0.045} strokeLinecap="round" opacity={1 - t * 0.7} />;
      });
      return wrap(headX + side * s * 0.62, headY - s * 0.75, (
        <g transform={`rotate(${12 * side + wob}) scale(${1 / sq} ${sq})`}>
          <defs>
            <linearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#FF7A6E" />
              <stop offset="0.5" stopColor="#FF3B30" />
              <stop offset="1" stopColor="#C1121F" />
            </linearGradient>
          </defs>
          {ticks}
          <path d={body} fill="#fff" stroke="#fff" strokeWidth={s * 0.11} strokeLinejoin="round" />
          <circle cx={0} cy={s * 0.22} r={s * 0.085} fill="#fff" stroke="#fff" strokeWidth={s * 0.11} />
          <path d={body} fill={`url(#${gid})`} stroke="#5A0A10" strokeWidth={s * 0.03} strokeLinejoin="round" />
          <circle cx={0} cy={s * 0.22} r={s * 0.08} fill={`url(#${gid})`} stroke="#5A0A10" strokeWidth={s * 0.03} />
          <path d={`M ${-s * 0.05} ${-s * 0.48} L ${-s * 0.025} ${-s * 0.1}`} stroke="#fff" strokeOpacity={0.7} strokeWidth={s * 0.03} strokeLinecap="round" />
          <circle cx={-s * 0.025} cy={s * 0.195} r={s * 0.022} fill="#fff" opacity={0.75} />
        </g>
      ));
    }
    case "sweat": {
      // glossy drop: gradient fill, dark-blue rim, white highlight, stretches as it slides
      const drip = (d % 36) / 36;
      const st = 1 + 0.15 * Math.sin(drip * Math.PI);
      const gid = `sw${e.at}`;
      const drop = `M 0 ${-s * 0.22} C ${s * 0.15} ${-s * 0.02}, ${s * 0.14} ${s * 0.13}, 0 ${s * 0.14} C ${-s * 0.14} ${s * 0.13}, ${-s * 0.15} ${-s * 0.02}, 0 ${-s * 0.22} Z`;
      return wrap(headX + side * s * 0.58, headY + s * 0.05 + drip * s * 0.25, (
        <g transform={`scale(${1 / Math.sqrt(st)} ${st})`} opacity={1 - drip * 0.35}>
          <defs>
            <radialGradient id={gid} cx="0.35" cy="0.35" r="0.8">
              <stop offset="0" stopColor="#E6F7FF" />
              <stop offset="0.45" stopColor="#8FD3FF" />
              <stop offset="1" stopColor="#3B9BE0" />
            </radialGradient>
          </defs>
          <path d={drop} fill="#fff" stroke="#fff" strokeWidth={s * 0.08} strokeLinejoin="round" />
          <path d={drop} fill={`url(#${gid})`} stroke="#1E5F99" strokeWidth={s * 0.025} />
          <ellipse cx={-s * 0.045} cy={s * 0.0} rx={s * 0.03} ry={s * 0.06} fill="#fff" opacity={0.85} transform="rotate(20)" />
        </g>
      ));
    }
    case "zzz": {
      const zs = [0, 1, 2].map((i) => {
        const t = ((d + i * 14) % 42) / 42;
        return (
          <text key={i} x={side * (s * 0.1 + t * s * 0.5)} y={-t * s * 0.8} fontFamily={FONT_POP} fontSize={s * (0.22 + 0.1 * i)} fill="#EAF6FF" stroke="#2B3A55" strokeWidth={4} paintOrder="stroke" opacity={Math.sin(Math.PI * t)}>
            Z
          </text>
        );
      });
      return wrap(headX + side * s * 0.4, headY - s * 0.45, <g>{zs}</g>, 1);
    }
    case "lines": {
      // tapered impact wedges (dark ink + white keyline), staggered pop and breathing
      const rays = [-62, -36, -12, 12, 36, 62].map((a, i) => {
        const t = clamp((d - i * 0.7) / 6, 0, 1);
        if (t <= 0) return null;
        const ar = ((a - 90) * Math.PI) / 180, nx = -Math.sin(ar), ny = Math.cos(ar);
        const r0 = s * 0.64, r1 = s * (0.64 + 0.26 * t + 0.04 * Math.sin(d * 0.8 + i));
        const w0 = s * 0.055;
        const pts = `${Math.cos(ar) * r0 + nx * w0},${Math.sin(ar) * r0 + ny * w0} ${Math.cos(ar) * r1},${Math.sin(ar) * r1} ${Math.cos(ar) * r0 - nx * w0},${Math.sin(ar) * r0 - ny * w0}`;
        return (
          <g key={i}>
            <polygon points={pts} fill="#fff" stroke="#fff" strokeWidth={s * 0.05} strokeLinejoin="round" />
            <polygon points={pts} fill="#22262D" />
          </g>
        );
      });
      return wrap(headX, headY + s * 0.15, <g>{rays}</g>, 1);
    }
    case "puff": {
      const x = (e.x ?? 0.5) * W, y = (e.y ?? 0.5) * H, R = (e.s ?? 1) * 150;
      const grow = interpolate(d, [0, 10, 40], [0.3, 1.0, 1.25], { extrapolateRight: "clamp" });
      const op = interpolate(d, [0, 3, 28, 46], [0, 1, 0.9, 0], { extrapolateRight: "clamp" });
      const blobs = [[0, 0, 1], [-0.7, 0.15, 0.7], [0.7, 0.1, 0.75], [-0.35, -0.5, 0.65], [0.4, -0.45, 0.7], [0, 0.45, 0.6]];
      const stars = [0, 72, 144, 216, 288].map((a, i) => {
        const ar = (a * Math.PI) / 180, rr = R * interpolate(d, [0, 14], [0.4, 1.5], { extrapolateRight: "clamp" });
        return <path key={i} transform={`translate(${Math.cos(ar) * rr} ${Math.sin(ar) * rr}) scale(${R * 0.0016})`} d="M0,-40 L10,-10 L40,0 L10,10 L0,40 L-10,10 L-40,0 L-10,-10 Z" fill="#FFD84D" stroke="#fff" strokeWidth={6} opacity={interpolate(d, [0, 16, 22], [1, 1, 0], { extrapolateRight: "clamp" })} />;
      });
      const gid = `pf${e.at}`;
      const soot = Array.from({ length: 10 }, (_, i) => {
        const a = (i / 10) * Math.PI * 2 + i, rr = R * (0.5 + 1.1 * interpolate(d, [0, 20], [0, 1], { extrapolateRight: "clamp" })) * (0.7 + 0.5 * ((i * 37) % 10) / 10);
        return <circle key={`s${i}`} cx={Math.cos(a) * rr} cy={Math.sin(a) * rr + d * 0.6} r={R * 0.035} fill="#2A2522" opacity={interpolate(d, [0, 4, 24], [0, 1, 0], { extrapolateRight: "clamp" })} />;
      });
      return (
        <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <defs>
            <radialGradient id={gid} cx="0.4" cy="0.35" r="0.7">
              <stop offset="0" stopColor="#E9E6E2" />
              <stop offset="0.6" stopColor="#A9A49E" />
              <stop offset="1" stopColor="#6F6A65" />
            </radialGradient>
            <filter id={`${gid}b`} x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation={R * 0.03} />
            </filter>
          </defs>
          <g transform={`translate(${x} ${y}) scale(${grow})`} opacity={op}>
            <g filter={`url(#${gid}b)`}>
              {blobs.map(([bx, by, br], i) => (
                <circle key={i} cx={bx * R + Math.sin(d * 0.1 + i) * R * 0.04} cy={by * R - d * 0.4} r={br * R * 0.62} fill={`url(#${gid})`} />
              ))}
            </g>
            {soot}
          </g>
          {stars}
        </svg>
      );
    }
    case "smoke": {
      const x = (e.x ?? 0.5) * W, y = (e.y ?? 0.5) * H, R = (e.s ?? 1) * 26;
      const wisps = [0, 1, 2].map((i) => {
        const t = ((d + i * 12) % 36) / 36;
        return <circle key={i} cx={Math.sin(t * 6 + i) * R * 0.8} cy={-t * R * 6} r={R * (0.6 + t)} fill="#9AA0A8" opacity={0.6 * Math.sin(Math.PI * t)} />;
      });
      return (
        <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <g transform={`translate(${x} ${y})`}>{wisps}</g>
        </svg>
      );
    }
    case "spark": {
      const x = (e.x ?? 0.5) * W, y = (e.y ?? 0.5) * H, R = (e.s ?? 1) * 60;
      const tw = 0.6 + 0.4 * Math.abs(Math.sin(d * 0.35));
      return (
        <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          {[[0, 0, 1], [1.4, -0.9, 0.55], [-1.2, -1.1, 0.45]].map(([dx, dy, sc], i) => (
            <path key={i} transform={`translate(${x + dx * R} ${y + dy * R}) scale(${(R / 40) * sc * k * (i === 0 ? tw : 1)})`} d="M0,-40 L10,-10 L40,0 L10,10 L0,40 L-10,10 L-40,0 L-10,-10 Z" fill="#FFF3A6" stroke="#fff" strokeWidth={5} />
          ))}
        </svg>
      );
    }
    case "check": {
      const x = (e.x ?? 0.5) * W, y = (e.y ?? 0.5) * H, R = (e.s ?? 1) * 62;
      const draw = interpolate(d, [2, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      return (
        <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <g transform={`translate(${x} ${y}) scale(${k})`}>
            <circle r={R} fill="#22B573" stroke="#fff" strokeWidth={8} />
            <path d={`M ${-R * 0.45} 0 L ${-R * 0.1} ${R * 0.35} L ${R * 0.5} ${-R * 0.35}`} fill="none" stroke="#fff" strokeWidth={R * 0.2} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />
          </g>
        </svg>
      );
    }
  }
  return null;
};

// ---------------------------------------------------------------- props
const Outlet: React.FC = () => (
  <svg viewBox="0 0 200 200" width="100%" height="100%" style={{ display: "block" }}>
    <rect x={8} y={8} width={184} height={184} rx={34} fill="#F4F1EA" stroke="#B9B2A4" strokeWidth={6} />
    <circle cx={100} cy={100} r={58} fill="#E6E1D6" stroke="#B9B2A4" strokeWidth={4} />
    <circle cx={74} cy={100} r={11} fill="#3B3F47" />
    <circle cx={126} cy={100} r={11} fill="#3B3F47" />
  </svg>
);

export const StagePropView: React.FC<{ p: StageProp; f: number; fps: number; W: number; H: number }> = ({ p, f, fps, W, H }) => {
  const at = p.at ?? 0;
  if (f < at) return null;
  const k = at > 0 ? pop(f - at, fps, 11) : 1;
  const w = p.w * W;
  let tx = 0, ty = 0, rot = p.rot ?? 0, op = 1;
  if (p.shake && f >= p.shake.at && f < p.shake.at + (p.shake.dur ?? 12)) {
    const d = f - p.shake.at;
    tx += 7 * Math.sin(d * 3.1);
    rot += 3 * Math.sin(d * 2.3);
  }
  if (p.fall && f >= p.fall.at) {
    const d = f - p.fall.at, dir = p.fall.dir ?? -1;
    tx += dir * d * d * 2.2;
    ty += d * d * 1.6 - d * 6;
    rot += dir * d * 4;
    op = interpolate(d, [10, 18], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  }
  if (p.out !== undefined && f >= p.out) op *= interpolate(f - p.out, [0, 8], [1, 0], { extrapolateRight: "clamp" });
  let glow: React.ReactNode = null;
  if (p.glow && f >= p.glow.at && (p.glow.until === undefined || f < p.glow.until)) {
    const g = p.glow;
    const ramp = interpolate(f - g.at, [0, 12], [0, 1], { extrapolateRight: "clamp" });
    const pulse = 0.75 + 0.25 * Math.sin((f - g.at) * 0.45);
    const a = ramp * pulse * (g.strength ?? 1);
    glow = (
      <div
        style={{
          position: "absolute",
          left: `${g.gx * 100}%`,
          top: `${g.gy * 100}%`,
          width: w * 0.55 * (g.strength ?? 1) + 40,
          height: w * 0.55 * (g.strength ?? 1) + 40,
          transform: "translate(-50%,-50%)",
          borderRadius: "50%",
          background: `radial-gradient(circle, rgba(255,214,120,${a}) 0%, rgba(255,120,40,${a * 0.75}) 30%, rgba(255,60,20,0) 70%)`,
          mixBlendMode: "screen",
        }}
      />
    );
  }
  const body = p.src === "@outlet" ? <div style={{ width: w, height: w }}><Outlet /></div> : (
    <Img src={staticFile(p.src)} style={{ width: w, height: "auto", display: "block", filter: `${p.brightness ? `brightness(${p.brightness}) ` : ""}${p.filter ? `${p.filter} ` : ""}drop-shadow(0 10px 12px rgba(0,0,0,0.35))` }} />
  );
  const contact = p.contact ? (
    <div style={{ position: "absolute", left: "50%", bottom: -w * 0.03, width: w * (p.contact.w ?? 1.05), height: w * 0.12, transform: "translateX(-50%)", borderRadius: "50%", background: `radial-gradient(ellipse at center, rgba(0,0,0,${p.contact.opacity ?? 0.55}) 0%, rgba(0,0,0,${(p.contact.opacity ?? 0.55) * 0.5}) 45%, rgba(0,0,0,0) 72%)`, filter: "blur(4px)" }} />
  ) : null;
  return (
    <div
      style={{
        position: "absolute",
        left: p.x * W - w / 2,
        bottom: H - p.y * H,
        width: w,
        opacity: op,
        transform: `translate(${tx}px, ${ty}px) rotate(${rot}deg) scale(${k})`,
        transformOrigin: "50% 100%",
      }}
    >
      {contact}
      {body}
      {glow}
    </div>
  );
};

export const Cords: React.FC<{ cords: { d: string; at?: number; until?: number; width?: number }[]; f: number; W: number; H: number }> = ({ cords, f, W, H }) => (
  <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
    {cords.map((c, i) => {
      if ((c.at ?? 0) > f || (c.until !== undefined && f > c.until)) return null;
      return (
        <g key={i}>
          <path d={c.d} fill="none" stroke="#1C1F24" strokeWidth={(c.width ?? 9) + 3} strokeLinecap="round" opacity={0.5} />
          <path d={c.d} fill="none" stroke="#3A3F47" strokeWidth={c.width ?? 9} strokeLinecap="round" />
        </g>
      );
    })}
  </svg>
);

// ---------------------------------------------------------------- number card
export const NumberCard: React.FC<{ c: NumberCardSpec; f: number; fps: number; W: number; H: number }> = ({ c, f, fps, W, H }) => {
  const d = f - c.at;
  if (d < 0) return null;
  const k = pop(d, fps, 11);
  const t = Easing.out(Easing.cubic)(clamp((d - 3) / 18, 0, 1));
  const v = c.to * t;
  const txt = v.toFixed(c.decimals ?? 0) + (c.suffix ?? "");
  const size = c.size ?? 150;
  const cw = Math.max((c.to.toFixed(c.decimals ?? 0) + (c.suffix ?? "")).length * size * 0.62 + 90, (c.label?.length ?? 0) * 33 + 60);
  const x = (c.x ?? 0.62) * W, y = (c.y ?? 0.22) * H;
  const land = d >= 21 && d < 27 ? 1 + 0.08 * Math.sin(((d - 21) / 6) * Math.PI) : 1;
  return (
    <div
      style={{
        position: "absolute",
        left: x - cw / 2,
        top: y - size * 0.75,
        width: cw,
        transform: `translateY(${(1 - k) * 80}px) scale(${(0.6 + 0.4 * k) * land})`,
        opacity: Math.min(1, k * 1.5),
        background: "rgba(255,255,255,0.94)",
        borderRadius: 34,
        border: "6px solid #2B2F36",
        boxShadow: "0 14px 30px rgba(0,0,0,0.35)",
        textAlign: "center",
        padding: "14px 10px 18px",
      }}
    >
      <div style={{ fontFamily: FONT_POP, fontSize: size, lineHeight: 1, color: "#E8323C" }}>{txt}</div>
      {c.label ? <div style={{ fontFamily: FONT_UI, fontWeight: 700, fontSize: 34, color: "#3B3F47", marginTop: 8 }}>{c.label}</div> : null}
    </div>
  );
};

/** soft red vignette for alarm beats */
export const Alarm: React.FC<{ a: number; f: number }> = ({ a, f }) =>
  a > 0 ? <AbsoluteFill style={{ background: `radial-gradient(ellipse at center, rgba(255,40,40,0) 55%, rgba(220,20,30,${a * (0.7 + 0.3 * Math.sin(f * 0.3))}) 100%)` }} /> : null;
