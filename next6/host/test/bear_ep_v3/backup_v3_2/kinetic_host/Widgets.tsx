import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile } from "remotion";
import { FONT_POP, FONT_UI } from "./Stage";
import type { EndCardSpec, FullCardSpec, PlateSpec, Widget } from "./types";

/**
 * v3 reusable graphic widgets for 반창곰 episodes (all SVG/DOM, deterministic, frame-driven).
 * StampX · CheckBadge · ElectricTrace · Gauge · HeatHaze · StatCard · Sparkles · FullNumberCard · EndCard · PlateView.
 * Coordinates are fractions of the 1080x1200 picture; times are frames relative to the cue start.
 */
const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
const spr = (d: number, fps: number, damping = 10, stiffness = 220, mass = 0.6) => (d < 0 ? 0 : spring({ frame: d, fps, config: { damping, stiffness, mass } }));
const eo = (t: number) => Easing.out(Easing.cubic)(clamp(t));
const eio = (t: number) => Easing.inOut(Easing.cubic)(clamp(t));
const SvgFill: React.FC<{ W: number; H: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ W, H, children, style }) => (
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute", inset: 0, overflow: "visible", pointerEvents: "none", ...style }}>
    {children}
  </svg>
);
const star4 = (r: number) => `M0,${-r} C${r * 0.12},${-r * 0.12} ${r * 0.12},${-r * 0.12} ${r},0 C${r * 0.12},${r * 0.12} ${r * 0.12},${r * 0.12} 0,${r} C${-r * 0.12},${r * 0.12} ${-r * 0.12},${r * 0.12} ${-r},0 C${-r * 0.12},${-r * 0.12} ${-r * 0.12},${-r * 0.12} 0,${-r} Z`;

// ---------------------------------------------------------------- plate (free image + camera move)
export const PlateView: React.FC<{ p: PlateSpec; f: number; len: number; W: number; H: number }> = ({ p, f, len, W, H }) => {
  const t = eio(f / Math.max(1, len));
  const a = p.from, b = p.to ?? p.from;
  const z = a.z + (b.z - a.z) * t, x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t;
  // cover-fit, then zoom z with image point (x, y) placed at the frame centre (clamped so no edge shows)
  const ar = p.aspect ?? 9 / 16;
  const cw = W / H > ar ? W : H * ar, ch = cw / ar;
  const iw = cw * z, ih = ch * z;
  const left = clamp(W / 2 - x * iw, W - iw, 0), top = clamp(H / 2 - y * ih, H - ih, 0);
  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#080E22" }}>
      <Img
        src={staticFile(p.src)}
        style={{ position: "absolute", left, top, width: iw, height: ih, filter: p.brightness && p.brightness !== 1 ? `brightness(${p.brightness})` : undefined }}
      />
      {p.tint ? <AbsoluteFill style={{ backgroundColor: p.tint, opacity: p.tintAlpha ?? 0.12, mixBlendMode: "multiply" }} /> : null}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- StampX (brush-ink X, slam + ring + debris)
function brushPath(x1: number, y1: number, x2: number, y2: number, thick: number, seed: number) {
  const n = 26, dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy), nx = -dy / L, ny = dx / L;
  const top: string[] = [], bot: string[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    // pressed start, slight belly, dry tapered tail
    const prof = (0.62 + 0.38 * Math.pow(Math.sin(Math.PI * Math.min(1, t * 1.15)), 0.5)) * (t > 0.85 ? 1 - (t - 0.85) * 3.2 : 1);
    const w = thick * prof * (1 + 0.1 * (hash(seed + i) - 0.5));
    const cx = x1 + dx * t + nx * thick * 0.08 * Math.sin(t * 5 + seed), cy = y1 + dy * t + ny * thick * 0.08 * Math.sin(t * 5 + seed);
    const j1 = (hash(seed * 3 + i) - 0.5) * thick * 0.14, j2 = (hash(seed * 7 + i) - 0.5) * thick * 0.14;
    top.push(`${(cx + nx * (w / 2 + j1)).toFixed(1)},${(cy + ny * (w / 2 + j1)).toFixed(1)}`);
    bot.push(`${(cx - nx * (w / 2 + j2)).toFixed(1)},${(cy - ny * (w / 2 + j2)).toFixed(1)}`);
  }
  return `M${top.join(" L")} L${bot.reverse().join(" L")} Z`;
}
export const StampX: React.FC<{ w: Extract<Widget, { kind: "stampX" }>; f: number; fps: number; W: number; H: number }> = ({ w, f, fps, W, H }) => {
  const d = f - w.at;
  if (d < 0 || (w.until !== undefined && f > w.until)) return null;
  const S = w.size * W, cx = w.x * W, cy = w.y * H;
  const k = spr(d, fps, 9, 320, 0.7);
  const scale = 2.3 - 1.3 * k;
  const rot = (w.rot ?? -8) - (1 - k) * 12;
  const op = clamp(d / 2);
  const col = w.color ?? "#E3262E";
  const id = `stx${w.at}_${Math.round(w.x * 100)}`;
  const s1 = brushPath(-S * 0.42, -S * 0.4, S * 0.44, S * 0.42, S * 0.2, 11);
  const s2 = brushPath(S * 0.42, -S * 0.44, -S * 0.4, S * 0.4, S * 0.19, 29);
  const hit = d - 3;
  const ring = hit >= 0 ? eo(hit / 14) : -1;
  const debris = Array.from({ length: 16 }, (_, i) => {
    if (hit < 0 || hit > 26) return null;
    const a = hash(i * 5.3) * Math.PI * 2, v = S * (0.035 + 0.05 * hash(i * 9.1));
    const t = hit;
    const px = Math.cos(a) * (S * 0.35 + v * t), py = Math.sin(a) * (S * 0.35 + v * t) + 0.9 * t * t * 0.35;
    const o = clamp(1 - t / 26);
    const r = S * (0.018 + 0.03 * hash(i * 2.7));
    return i % 3 === 0 ? (
      <circle key={i} cx={px} cy={py} r={r * 0.8} fill="#fff" opacity={o * 0.85} />
    ) : (
      <path key={i} transform={`translate(${px} ${py}) rotate(${t * 18 + i * 40})`} d={`M${-r},${-r * 0.5} L${r * 1.2},0 L${-r * 0.6},${r * 0.9} Z`} fill={col} opacity={o} />
    );
  });
  const splats = [0, 1, 2, 3, 4, 5].map((i) => {
    const a = hash(i * 3.7 + 1) * Math.PI * 2, rr = S * (0.5 + 0.12 * hash(i)), r = S * (0.012 + 0.022 * hash(i * 1.9));
    return hit >= 0 ? <circle key={i} cx={Math.cos(a) * rr} cy={Math.sin(a) * rr} r={r * clamp(hit / 3)} fill={col} /> : null;
  });
  return (
    <SvgFill W={W} H={H}>
      <defs>
        <filter id={`${id}r`} x="-30%" y="-30%" width="160%" height="160%">
          <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="7" result="warp" />
          <feDisplacementMap in="SourceGraphic" in2="warp" scale={S * 0.045} xChannelSelector="R" yChannelSelector="G" result="rough" />
          <feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="1" seed="3" result="grain" />
          <feColorMatrix in="grain" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -4 3.3" result="mask" />
          <feComposite in="rough" in2="mask" operator="in" />
        </filter>
        <filter id={`${id}e`} x="-30%" y="-30%" width="160%" height="160%">
          <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="7" result="warp" />
          <feDisplacementMap in="SourceGraphic" in2="warp" scale={S * 0.045} xChannelSelector="R" yChannelSelector="G" />
        </filter>
        <filter id={`${id}s`} x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation={S * 0.02} />
        </filter>
        <linearGradient id={`${id}g`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#FF4A3D" />
          <stop offset="0.5" stopColor={col} />
          <stop offset="1" stopColor="#9A0C16" />
        </linearGradient>
      </defs>
      <g transform={`translate(${cx} ${cy})`}>
        {ring >= 0 && ring < 1 ? (
          <>
            <circle r={S * (0.45 + 0.75 * ring)} fill="none" stroke="#fff" strokeWidth={S * 0.05 * (1 - ring)} opacity={1 - ring} />
            <circle r={S * (0.38 + 0.55 * ring)} fill="none" stroke={col} strokeWidth={S * 0.025 * (1 - ring)} opacity={(1 - ring) * 0.8} />
          </>
        ) : null}
        {splats}
        <g transform={`rotate(${rot}) scale(${scale})`} opacity={op}>
          <g transform={`translate(${S * 0.035} ${S * 0.05})`} filter={`url(#${id}s)`} opacity={0.45}>
            <path d={s1} fill="#000" />
            <path d={s2} fill="#000" />
          </g>
          <g filter={`url(#${id}e)`}>
            <path d={s1} fill="#fff" stroke="#fff" strokeWidth={S * 0.055} strokeLinejoin="round" />
            <path d={s2} fill="#fff" stroke="#fff" strokeWidth={S * 0.055} strokeLinejoin="round" />
          </g>
          <g filter={`url(#${id}r)`}>
            <path d={s1} fill={`url(#${id}g)`} />
            <path d={s2} fill={`url(#${id}g)`} />
            <path d={brushPath(-S * 0.38, -S * 0.36, S * 0.4, S * 0.38, S * 0.05, 5)} fill="#FF8A80" opacity={0.3} />
            <path d={brushPath(S * 0.38, -S * 0.4, -S * 0.36, S * 0.36, S * 0.045, 17)} fill="#7A0912" opacity={0.5} />
          </g>
        </g>
        {debris}
      </g>
    </SvgFill>
  );
};

// ---------------------------------------------------------------- Sparkles (4-point stars burst)
export const Sparkles: React.FC<{ x: number; y: number; size: number; d: number; n?: number; color?: string; seed?: number }> = ({ x, y, size, d, n = 6, color = "#FFF4B0", seed = 1 }) => {
  if (d < 0 || d > 30) return null;
  return (
    <g transform={`translate(${x} ${y})`}>
      {Array.from({ length: n }, (_, i) => {
        const dd = d - i * 1.5;
        if (dd < 0) return null;
        const a = (i / n) * Math.PI * 2 + hash(seed + i) * 0.6, rr = size * (0.7 + 0.5 * eo(dd / 14));
        const sc = Math.sin(Math.PI * clamp(dd / 18)) * (0.6 + 0.6 * hash(seed * 3 + i));
        return <path key={i} transform={`translate(${Math.cos(a) * rr} ${Math.sin(a) * rr}) rotate(${dd * 6}) scale(${sc})`} d={star4(size * 0.22)} fill={color} stroke="#fff" strokeWidth={2} />;
      })}
    </g>
  );
};

// ---------------------------------------------------------------- CheckBadge
export const CheckBadge: React.FC<{ w: Extract<Widget, { kind: "check" }>; f: number; fps: number; W: number; H: number }> = ({ w, f, fps, W, H }) => {
  const d = f - w.at;
  if (d < 0 || (w.until !== undefined && f > w.until)) return null;
  const R = (w.size * W) / 2, cx = w.x * W, cy = w.y * H;
  const k = spr(d, fps, 8, 240, 0.6);
  const id = `chk${w.at}_${Math.round(w.x * 100)}`;
  const draw = eo((d - 5) / 9);
  const L = R * 1.4;
  const flt = Math.sin(d * 0.12) * R * 0.03;
  const shine = clamp((d - 16) / 12);
  const rays = Array.from({ length: 12 }, (_, i) => {
    const t = clamp((d - 4) / 12);
    if (t <= 0 || t >= 1) return null;
    const a = (i / 12) * Math.PI * 2, r0 = R * (1.15 + 0.3 * t), r1 = r0 + R * 0.35 * (1 - t);
    return <line key={i} x1={Math.cos(a) * r0} y1={Math.sin(a) * r0} x2={Math.cos(a) * r1} y2={Math.sin(a) * r1} stroke={i % 2 ? "#FFF6B8" : "#B8FFD4"} strokeWidth={R * 0.07} strokeLinecap="round" opacity={1 - t} />;
  });
  return (
    <SvgFill W={W} H={H}>
      <defs>
        <radialGradient id={`${id}g`} cx="0.4" cy="0.3" r="0.8">
          <stop offset="0" stopColor="#8DF5B4" />
          <stop offset="0.55" stopColor="#22B860" />
          <stop offset="1" stopColor="#0B7A3C" />
        </radialGradient>
        <linearGradient id={`${id}h`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity="0.75" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
        <clipPath id={`${id}c`}>
          <circle r={R} />
        </clipPath>
        <filter id={`${id}d`} x="-50%" y="-50%" width="200%" height="200%">
          <feDropShadow dx="0" dy={R * 0.1} stdDeviation={R * 0.1} floodColor="#000" floodOpacity="0.45" />
        </filter>
      </defs>
      <g transform={`translate(${cx} ${cy + flt})`}>
        {rays}
        <g transform={`scale(${k}) rotate(${(1 - k) * -30})`}>
          <g filter={`url(#${id}d)`}>
            <circle r={R * 1.1} fill="#fff" />
          </g>
          <circle r={R} fill={`url(#${id}g)`} />
          <circle r={R * 0.92} fill="none" stroke="#0B6B34" strokeOpacity={0.35} strokeWidth={R * 0.05} />
          <g clipPath={`url(#${id}c)`}>
            <ellipse cx={-R * 0.05} cy={-R * 0.5} rx={R * 0.78} ry={R * 0.42} fill={`url(#${id}h)`} />
            {shine > 0 && shine < 1 ? <rect x={-R * 2 + shine * R * 4} y={-R * 1.5} width={R * 0.35} height={R * 3} fill="#fff" opacity={0.35} transform="rotate(25)" /> : null}
          </g>
          <path d={`M${-R * 0.42},${R * 0.06} L${-R * 0.12},${R * 0.36} L${R * 0.46},${-R * 0.3}`} fill="none" stroke="#076130" strokeOpacity={0.5} strokeWidth={R * 0.2} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={L} strokeDashoffset={L * (1 - draw)} transform={`translate(0 ${R * 0.05})`} />
          <path d={`M${-R * 0.42},${R * 0.02} L${-R * 0.12},${R * 0.32} L${R * 0.46},${-R * 0.34}`} fill="none" stroke="#fff" strokeWidth={R * 0.19} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={L} strokeDashoffset={L * (1 - draw)} />
        </g>
        <Sparkles x={0} y={0} size={R * 1.25} d={d - 6} n={6} seed={w.at} />
      </g>
    </SvgFill>
  );
};

// ---------------------------------------------------------------- ElectricTrace (glowing current along a cable)
function catmull(pts: [number, number][], n: number): [number, number][] {
  const out: [number, number][] = [];
  const P = (i: number) => pts[Math.max(0, Math.min(pts.length - 1, i))];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
    for (let s = 0; s < n; s++) {
      const t = s / n, t2 = t * t, t3 = t2 * t;
      out.push([
        0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
        0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
      ]);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}
export const ElectricTrace: React.FC<{ w: Extract<Widget, { kind: "trace" }>; f: number; fps: number; W: number; H: number }> = ({ w, f, W, H }) => {
  const d = f - w.at;
  if (d < 0) return null;
  const fade = w.until !== undefined ? clamp(1 - (f - w.until) / 8) : 1;
  if (fade <= 0) return null;
  const id = `tr${w.at}`;
  const pts = catmull(w.pts.map(([x, y]) => [x * W, y * H] as [number, number]), 14);
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = cum[cum.length - 1];
  const p = eio(d / w.dur);
  const head = total * p;
  let hi = pts.findIndex((_, i) => cum[i] >= head);
  if (hi < 0) hi = pts.length - 1;
  const vis = pts.slice(0, hi + 1);
  const at = (L: number): [number, number] => {
    let i = cum.findIndex((c) => c >= L);
    if (i <= 0) return pts[0];
    const t = (L - cum[i - 1]) / Math.max(1e-6, cum[i] - cum[i - 1]);
    return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
  };
  const hp = at(head);
  const fr = Math.floor(f / 2);
  const jit = vis.map((q, i) => {
    if (i === 0 || i === vis.length - 1) return q;
    const a = vis[Math.max(0, i - 1)], b = vis[Math.min(vis.length - 1, i + 1)];
    const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1;
    const near = clamp(1 - (head - cum[i]) / 160);
    const amp = 3 + 9 * near;
    const o = (hash(i * 13.7 + fr * 7.1) - 0.5) * 2 * amp;
    return [q[0] - (dy / L) * o, q[1] + (dx / L) * o] as [number, number];
  });
  const poly = (arr: [number, number][]) => arr.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ");
  const width = w.width ?? 1;
  const pulse = 0.8 + 0.2 * Math.sin(f * 0.6);
  // current pulses after the trace is complete
  const flows = p >= 1 ? [0, 1, 2].map((j) => ((d * 9 + j * total / 3) % total)) : [];
  const branches = p < 1 ? [0, 1, 2].map((j) => {
    const a = hash(fr * 3.1 + j) * Math.PI * 2;
    const segs: [number, number][] = [hp];
    let cur = hp;
    for (let s = 0; s < 3; s++) {
      cur = [cur[0] + Math.cos(a + (hash(fr + j * 9 + s) - 0.5) * 1.6) * 16, cur[1] + Math.sin(a + (hash(fr * 2 + j + s) - 0.5) * 1.6) * 16];
      segs.push(cur);
    }
    return segs;
  }) : [];
  const trail = p < 1 ? Array.from({ length: 12 }, (_, j) => {
    const age = j * 1.2;
    const L = total * eio((d - age) / w.dur);
    if (d - age < 0) return null;
    const q = at(L);
    const a = hash(j * 4.1 + fr) * Math.PI * 2, sp = age * 3.2;
    return <circle key={j} cx={q[0] + Math.cos(a) * sp} cy={q[1] + Math.sin(a) * sp + age * age * 0.25} r={Math.max(0.5, 4.5 - age * 0.3)} fill={j % 2 ? "#FFE27A" : "#fff"} opacity={clamp(1 - age / 14)} />;
  }) : [];
  return (
    <SvgFill W={W} H={H} style={{ opacity: fade, mixBlendMode: "screen" }}>
      <defs>
        <filter id={`${id}b`} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation={12} />
        </filter>
        <filter id={`${id}b2`} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation={3} />
        </filter>
        <radialGradient id={`${id}h`}>
          <stop offset="0" stopColor="#fff" />
          <stop offset="0.35" stopColor="#FFE680" />
          <stop offset="0.7" stopColor="#FF7A1A" stopOpacity="0.6" />
          <stop offset="1" stopColor="#FF4D00" stopOpacity="0" />
        </radialGradient>
      </defs>
      <polyline points={poly(vis)} fill="none" stroke="#FF4A12" strokeWidth={38 * width} strokeLinecap="round" strokeLinejoin="round" opacity={0.55 * pulse} filter={`url(#${id}b)`} />
      <polyline points={poly(vis)} fill="none" stroke="#FF8B2B" strokeWidth={13 * width} strokeLinecap="round" strokeLinejoin="round" opacity={0.95} filter={`url(#${id}b2)`} />
      <polyline points={poly(jit)} fill="none" stroke="#FFF5CF" strokeWidth={4.5 * width} strokeLinecap="round" strokeLinejoin="round" />
      {flows.map((L, j) => {
        const q = at(L);
        return <circle key={j} cx={q[0]} cy={q[1]} r={16 * width} fill={`url(#${id}h)`} opacity={0.9} />;
      })}
      {branches.map((b, j) => (
        <polyline key={j} points={poly(b)} fill="none" stroke="#FFF2B0" strokeWidth={2.2} opacity={0.9} />
      ))}
      {trail}
      {p < 1 ? (
        <>
          <circle cx={hp[0]} cy={hp[1]} r={58 * width} fill={`url(#${id}h)`} />
          <circle cx={hp[0]} cy={hp[1]} r={9 * width} fill="#fff" />
        </>
      ) : null}
    </SvgFill>
  );
};

// ---------------------------------------------------------------- HeatHaze (rising heat streaks + glow)
export const HeatHaze: React.FC<{ w: Extract<Widget, { kind: "heat" }>; f: number; W: number; H: number }> = ({ w, f, W, H }) => {
  const d = f - w.at;
  if (d < 0 || (w.until !== undefined && f > w.until)) return null;
  const x = w.x * W, y = w.y * H, ww = w.w * W, hh = w.h * H, st = (w.strength ?? 1) * clamp(d / 10);
  const id = `ht${w.at}_${Math.round(w.x * 100)}`;
  const strands = Array.from({ length: 7 }, (_, i) => {
    const ph = ((d * 1.6 + i * 37) % 90) / 90;
    const sx = x + (i / 6 - 0.5) * ww * 0.8;
    const pts = Array.from({ length: 9 }, (_, j) => {
      const t = j / 8;
      return `${(sx + Math.sin(t * 7 + d * 0.25 + i) * ww * 0.05).toFixed(1)},${(y - t * hh - ph * hh * 0.3).toFixed(1)}`;
    });
    return <polyline key={i} points={pts.join(" ")} fill="none" stroke={i % 2 ? "#FFD7A8" : "#FFB070"} strokeWidth={ww * 0.05} strokeLinecap="round" opacity={0.22 * Math.sin(Math.PI * ph) * st} />;
  });
  const embers = Array.from({ length: 8 }, (_, i) => {
    const ph = ((d + i * 11) % 45) / 45;
    return <circle key={`e${i}`} cx={x + (hash(i) - 0.5) * ww + Math.sin(d * 0.2 + i) * 8} cy={y - ph * hh * 1.1} r={2 + 2.5 * hash(i * 3)} fill="#FFC060" opacity={Math.sin(Math.PI * ph) * 0.9 * st} />;
  });
  return (
    <SvgFill W={W} H={H} style={{ mixBlendMode: "screen" }}>
      <defs>
        <filter id={`${id}b`} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation={ww * 0.03} />
        </filter>
        <radialGradient id={`${id}g`}>
          <stop offset="0" stopColor="#FF8A2A" stopOpacity="0.9" />
          <stop offset="1" stopColor="#FF4400" stopOpacity="0" />
        </radialGradient>
      </defs>
      <ellipse cx={x} cy={y} rx={ww * 0.6} ry={ww * 0.42} fill={`url(#${id}g)`} opacity={st * (0.55 + 0.25 * Math.sin(d * 0.35))} />
      <g filter={`url(#${id}b)`}>{strands}</g>
      {embers}
    </SvgFill>
  );
};

// ---------------------------------------------------------------- Gauge (rated-capacity meter with overshoot + warning)
export const Gauge: React.FC<{ w: Extract<Widget, { kind: "gauge" }>; f: number; fps: number; W: number; H: number }> = ({ w, f, fps, W, H }) => {
  const d = f - w.at;
  if (d < 0 || (w.until !== undefined && f > w.until)) return null;
  const S = w.size * W, cx = w.x * W, cy = w.y * H;
  const id = `gg${w.at}`;
  const k = spr(d, fps, 12, 200, 0.6);
  const MAX = 1.3;
  const vRaw = w.to * spr(d - 8, fps, 5, 60, 1.0);
  const over = vRaw > 1;
  const v = clamp(vRaw + (over ? Math.sin(d * 2.1) * 0.012 : 0), 0, MAX);
  const r = S * 0.34, ocx = 0, ocy = S * 0.17;
  const ang = (val: number) => Math.PI + (val / MAX) * Math.PI;
  const P = (val: number, rr: number) => [ocx + Math.cos(ang(val)) * rr, ocy + Math.sin(ang(val)) * rr];
  const arc = (a: number, b: number, rr: number) => {
    const [x1, y1] = P(a, rr), [x2, y2] = P(b, rr);
    return `M${x1},${y1} A${rr},${rr} 0 ${(b - a) / MAX > 1 ? 1 : 0} 1 ${x2},${y2}`;
  };
  const warnK = over ? 0.5 + 0.5 * Math.sin(d * 0.9) : 0;
  const ticks = Array.from({ length: 27 }, (_, i) => {
    const val = i * 0.05, major = i % 5 === 0;
    const [x1, y1] = P(val, r * (major ? 0.74 : 0.8)), [x2, y2] = P(val, r * 0.88);
    return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke={val > 1 ? "#FF6B6B" : "#DDE3F0"} strokeWidth={major ? 4 : 2} strokeLinecap="round" />;
  });
  const [rx1, ry1] = P(1, r * 0.62), [rx2, ry2] = P(1, r * 1.12);
  const pct = Math.round(v * 100);
  const cw = S, ch = S * 0.86;
  return (
    <SvgFill W={W} H={H}>
      <defs>
        <linearGradient id={`${id}bg`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#2A3550" />
          <stop offset="1" stopColor="#131A2A" />
        </linearGradient>
        <linearGradient id={`${id}gl`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity="0.18" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
        <pattern id={`${id}hatch`} width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="14" height="14" fill="#B3121C" />
          <rect width="7" height="14" fill="#FF3B3B" />
        </pattern>
        <filter id={`${id}sh`} x="-30%" y="-30%" width="160%" height="160%">
          <feDropShadow dx="0" dy={S * 0.03} stdDeviation={S * 0.035} floodColor="#000" floodOpacity="0.55" />
        </filter>
        <filter id={`${id}glow`} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation={S * 0.04} />
        </filter>
        <radialGradient id={`${id}hub`} cx="0.35" cy="0.35">
          <stop offset="0" stopColor="#fff" />
          <stop offset="1" stopColor="#8A93A8" />
        </radialGradient>
      </defs>
      <g transform={`translate(${cx} ${cy + (1 - k) * -60}) scale(${0.7 + 0.3 * k})`} opacity={clamp(k * 1.4)}>
        {over ? <rect x={-cw / 2 - 10} y={-ch / 2 - 10} width={cw + 20} height={ch + 20} rx={S * 0.1} fill="#FF2A2A" opacity={0.55 * warnK} filter={`url(#${id}glow)`} /> : null}
        <g filter={`url(#${id}sh)`}>
          <rect x={-cw / 2} y={-ch / 2} width={cw} height={ch} rx={S * 0.08} fill={`url(#${id}bg)`} stroke={over ? `rgb(255,${Math.round(90 - 60 * warnK)},${Math.round(90 - 60 * warnK)})` : "#4A587A"} strokeWidth={5} />
        </g>
        <rect x={-cw / 2 + 6} y={-ch / 2 + 6} width={cw - 12} height={ch * 0.42} rx={S * 0.07} fill={`url(#${id}gl)`} />
        <text x={0} y={-ch / 2 + S * 0.085} textAnchor="middle" fontFamily={FONT_UI} fontWeight={800} fontSize={S * 0.075} fill="#C9D3EA" letterSpacing={2}>
          {w.label ?? "정격 용량"}
        </text>
        <path d={arc(0, 0.6, r)} stroke="#2FBF6A" strokeWidth={S * 0.07} fill="none" />
        <path d={arc(0.6, 0.85, r)} stroke="#F4C232" strokeWidth={S * 0.07} fill="none" />
        <path d={arc(0.85, 1.0, r)} stroke="#F0483E" strokeWidth={S * 0.07} fill="none" />
        <path d={arc(1.0, MAX, r)} stroke={`url(#${id}hatch)`} strokeWidth={S * 0.07} fill="none" />
        <path d={arc(0, Math.max(0.001, v), r * 0.66)} stroke={over ? "#FF5A4E" : "#9FE8C0"} strokeWidth={S * 0.03} strokeLinecap="round" fill="none" opacity={0.85} />
        {ticks}
        <line x1={rx1} y1={ry1} x2={rx2} y2={ry2} stroke="#fff" strokeWidth={5} />
        <text x={P(1, r * 1.28)[0]} y={P(1, r * 1.28)[1]} textAnchor="middle" fontFamily={FONT_UI} fontWeight={800} fontSize={S * 0.055} fill="#fff">100%</text>
        <g transform={`translate(${ocx} ${ocy}) rotate(${(ang(v) * 180) / Math.PI})`}>
          <path d={`M0,${-S * 0.022} L${r * 0.98},0 L0,${S * 0.022} L${-S * 0.05},0 Z`} fill="#000" opacity={0.35} transform={`translate(3 5)`} />
          <path d={`M0,${-S * 0.022} L${r * 0.98},0 L0,${S * 0.022} L${-S * 0.05},0 Z`} fill={over ? "#FF3B30" : "#FFFFFF"} />
        </g>
        <circle cx={ocx} cy={ocy} r={S * 0.045} fill={`url(#${id}hub)`} stroke="#222" strokeWidth={2} />
        <circle cx={ocx} cy={ocy} r={S * 0.018} fill="#E8323C" />
        <text x={0} y={ocy + S * 0.2} textAnchor="middle" fontFamily={FONT_POP} fontSize={S * 0.12} fill={over ? "#FF4A40" : v > 0.85 ? "#F4C232" : "#7FE3A8"} stroke="#0B0F18" strokeWidth={6} paintOrder="stroke">
          {pct}%
        </text>
        {over ? (
          <g transform={`translate(0 ${-ch / 2 - S * 0.09}) scale(${1 + 0.08 * warnK})`}>
            <rect x={-S * 0.27} y={-S * 0.065} width={S * 0.54} height={S * 0.13} rx={S * 0.065} fill="#E8231F" stroke="#fff" strokeWidth={4} />
            <path d={`M${-S * 0.2},${S * 0.035} L${-S * 0.165},${-S * 0.035} L${-S * 0.13},${S * 0.035} Z`} fill="#FFD400" stroke="#FFD400" strokeWidth={3} strokeLinejoin="round" />
            <text x={S * 0.04} y={S * 0.03} textAnchor="middle" fontFamily={FONT_POP} fontSize={S * 0.085} fill="#fff">{w.warn ?? "과부하"}</text>
          </g>
        ) : null}
      </g>
    </SvgFill>
  );
};

// ---------------------------------------------------------------- ticker digits
const Ticker: React.FC<{ value: number; decimals?: number; d: number; size: number; color: string; shadow: string; stagger?: number; dur?: number }> = ({ value, decimals = 0, d, size, color, shadow, stagger = 3, dur = 24 }) => {
  const s = value.toFixed(decimals);
  const chars = s.split("");
  const digitIdx = chars.map((c, i) => (/\d/.test(c) ? i : -1)).filter((i) => i >= 0);
  const lh = size * 1.18;
  return (
    <div style={{ display: "inline-flex", alignItems: "flex-end", fontFamily: FONT_POP, fontSize: size, lineHeight: `${lh}px`, color, textShadow: shadow }}>
      {chars.map((c, i) => {
        if (!/\d/.test(c)) return <span key={i}>{c}</span>;
        const order = digitIdx.length - 1 - digitIdx.indexOf(i);
        const t = clamp((d - order * stagger) / dur);
        const e = Easing.out(Easing.back(1.2))(t);
        const spins = 2 + order;
        const pos = (+c + spins * 10) * e;
        const speed = t < 1 ? (1 - t) : 0;
        const y = (pos % 10);
        return (
          <span key={i} style={{ position: "relative", display: "inline-block", height: lh, overflow: "hidden", width: size * 0.62 }}>
            <span style={{ position: "absolute", left: 0, top: 0, transform: `translateY(${-y * lh}px)`, filter: speed > 0.15 ? `blur(${(speed * 5).toFixed(1)}px)` : undefined, width: "100%", textAlign: "center" }}>
              {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0].map((n, j) => (
                <div key={j} style={{ height: lh }}>{n}</div>
              ))}
            </span>
          </span>
        );
      })}
    </div>
  );
};
const DEPTH_RED = "0 3px 0 #B81F27, 0 6px 0 #A31A21, 0 9px 0 #8C141A, 0 12px 0 #730F14, 0 22px 30px rgba(0,0,0,0.55)";

// ---------------------------------------------------------------- StatCard (side card with donut ring)
export const StatCard: React.FC<{ w: Extract<Widget, { kind: "stat" }>; f: number; fps: number; W: number; H: number }> = ({ w, f, fps, W, H }) => {
  const d = f - w.at;
  if (d < 0 || (w.until !== undefined && f > w.until)) return null;
  const k = spr(d, fps, 11, 200, 0.7);
  const size = w.size ?? 110;
  const cw = W * 0.44, x = w.x * W, y = w.y * H;
  const ring = w.ring !== false;
  const frac = clamp(w.value / 100) * eo((d - 4) / 22);
  const R = size * 0.62, C = 2 * Math.PI * R;
  return (
    <div style={{ position: "absolute", left: x - cw / 2, top: y - size, width: cw, transform: `translateX(${(1 - k) * 260}px) rotate(${(1 - k) * 8}deg)`, opacity: clamp(k * 1.5) }}>
      <div style={{ position: "absolute", inset: 0, transform: "translate(10px, 14px)", borderRadius: 36, background: "rgba(0,0,0,0.35)", filter: "blur(10px)" }} />
      <div style={{ position: "relative", borderRadius: 36, background: "linear-gradient(180deg,#FFFFFF 0%,#F2F4F8 100%)", border: "5px solid #2B2F36", padding: "18px 18px 16px", display: "flex", alignItems: "center", gap: 14, boxShadow: "inset 0 -6px 0 rgba(0,0,0,0.08)" }}>
        <div style={{ position: "absolute", left: 0, top: 22, bottom: 22, width: 12, borderRadius: 6, background: "#E8323C" }} />
        {ring ? (
          <svg width={R * 2 + 24} height={R * 2 + 24} style={{ flex: "none", marginLeft: 8 }}>
            <g transform={`translate(${R + 12} ${R + 12}) rotate(-90)`}>
              <circle r={R} fill="none" stroke="#E4E7EE" strokeWidth={22} />
              <circle r={R} fill="none" stroke="#E8323C" strokeWidth={22} strokeLinecap="round" strokeDasharray={`${C * frac} ${C}`} />
              <circle r={R - 16} fill="#FFF3F2" />
            </g>
            <path transform={`translate(${R + 12} ${R + 14}) scale(${R * 0.012})`} d="M0,-34 C14,-18 24,-8 22,10 C20,26 8,34 0,34 C-8,34 -20,26 -22,10 C-24,-4 -12,-12 -6,-24 C-4,-12 2,-8 6,-6 C8,-16 4,-26 0,-34 Z" fill="#FF7A1A" stroke="#C2410C" strokeWidth={4} />
          </svg>
        ) : null}
        <div style={{ flex: 1, textAlign: "center" }}>
          <Ticker value={w.value} decimals={w.decimals} d={d - 3} size={size} color="#E8323C" shadow="0 3px 0 #B81F27, 0 6px 0 #8C141A, 0 10px 16px rgba(0,0,0,0.25)" dur={13} stagger={2} />
          <span style={{ fontFamily: FONT_POP, fontSize: size * 0.62, color: "#E8323C", textShadow: "0 3px 0 #B81F27, 0 6px 0 #8C141A" }}>{w.suffix ?? ""}</span>
          {w.label ? <div style={{ fontFamily: FONT_UI, fontWeight: 800, fontSize: 32, color: "#3B3F47", marginTop: 4 }}>{w.label}</div> : null}
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- FullNumberCard (fullscreen data card)
export const FullNumberCard: React.FC<{ c: FullCardSpec; f: number; fps: number; W: number; H: number }> = ({ c, f, fps, W, H }) => {
  const d = f - c.at;
  const push = 1 + 0.03 * clamp(f / 70);
  const kL = spr(d, fps, 12, 220, 0.6);
  const numSize = 250;
  const tickDone = d > 30;
  const sufK = spr(d - 26, fps, 7, 260, 0.6);
  const bars = c.bars ?? [];
  const bmax = Math.max(1, ...bars.map((b) => b.value));
  const bAt = c.barsAt ?? 14;
  const panelW = W * 0.84, panelH = H * 0.29, panelTop = H * 0.50;
  const bw = (panelW - 80) / Math.max(1, bars.length) - 26;
  const sweep = ((f * 6) % (W * 2)) - W * 0.5;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "radial-gradient(ellipse at 50% 32%, #23306A 0%, #121A3D 45%, #070B1C 100%)" }}>
      <AbsoluteFill style={{ backgroundImage: "linear-gradient(rgba(255,255,255,0.045) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,0.045) 2px, transparent 2px)", backgroundSize: "60px 60px", transform: `scale(${push})` }} />
      <AbsoluteFill style={{ background: `linear-gradient(100deg, transparent ${sweep - 120}px, rgba(255,255,255,0.05) ${sweep}px, transparent ${sweep + 120}px)` }} />
      <AbsoluteFill style={{ transform: `scale(${push})` }}>
        {c.label ? (
          <div style={{ position: "absolute", top: H * 0.15, left: 0, right: 0, textAlign: "center", transform: `translateY(${(1 - kL) * -40}px)`, opacity: clamp(kL * 1.4) }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 14, padding: "12px 30px", borderRadius: 40, background: "rgba(232,50,60,0.16)", border: "3px solid rgba(255,110,110,0.7)", fontFamily: FONT_UI, fontWeight: 900, fontSize: 40, color: "#FFE3E3" }}>
              <svg width={36} height={36} viewBox="0 0 36 36"><path d="M18 3 L34 31 L2 31 Z" fill="#FFD400" stroke="#FFD400" strokeWidth={3} strokeLinejoin="round" /><rect x={16.3} y={12} width={3.4} height={10} fill="#222" /><rect x={16.3} y={24.5} width={3.4} height={3.4} fill="#222" /></svg>
              {c.label}
            </span>
          </div>
        ) : null}
        <div style={{ position: "absolute", top: H * 0.225, left: 0, right: 0, display: "flex", justifyContent: "center", alignItems: "flex-end", opacity: clamp(d / 3) }}>
          <div style={{ position: "absolute", width: 560, height: 560, top: -80, borderRadius: "50%", background: "radial-gradient(circle, rgba(255,70,70,0.35) 0%, rgba(255,70,70,0) 65%)", opacity: tickDone ? 0.9 + 0.1 * Math.sin(f * 0.3) : 0.5 }} />
          <Ticker value={c.value} d={d} size={numSize} color="#FF3D45" shadow={DEPTH_RED} dur={26} />
          <span style={{ fontFamily: FONT_POP, fontSize: numSize * 0.48, color: "#FFFFFF", marginLeft: 14, marginBottom: numSize * 0.08, display: "inline-block", transform: `scale(${sufK})`, transformOrigin: "50% 100%", textShadow: "0 4px 0 #9AA3BF, 0 8px 0 #6D7591, 0 16px 22px rgba(0,0,0,0.5)" }}>{c.suffix ?? ""}</span>
        </div>
        {bars.length ? (
          <div style={{ position: "absolute", left: (W - panelW) / 2, top: panelTop, width: panelW, height: panelH, borderRadius: 34, background: "linear-gradient(180deg, rgba(255,255,255,0.10), rgba(255,255,255,0.03))", border: "3px solid rgba(255,255,255,0.14)", boxShadow: "0 24px 40px rgba(0,0,0,0.45)", opacity: clamp((d - bAt + 6) / 6), transform: `translateY(${(1 - clamp((d - bAt + 6) / 8)) * 40}px)` }}>
            <div style={{ position: "absolute", left: 40, right: 40, bottom: 66, height: 3, background: "rgba(255,255,255,0.35)" }} />
            {bars.map((b, i) => {
              const t = clamp((d - bAt - i * 3) / 12);
              const e = Easing.out(Easing.back(1.6))(t);
              const hmax = panelH - 150;
              const h = (b.value / bmax) * hmax * e;
              const last = i === bars.length - 1;
              const x = 40 + 13 + i * (bw + 26);
              return (
                <React.Fragment key={i}>
                  <div style={{ position: "absolute", left: x, bottom: 69, width: bw, height: Math.max(0, h), borderRadius: "14px 14px 4px 4px", background: last ? "linear-gradient(180deg,#FF6A6F,#D0202A)" : "linear-gradient(180deg,#A8B5DF,#5E6B9C)", boxShadow: last ? "0 0 28px rgba(255,60,60,0.75), inset 0 4px 0 rgba(255,255,255,0.35)" : "inset 0 4px 0 rgba(255,255,255,0.3)" }} />
                  <div style={{ position: "absolute", left: x - 10, width: bw + 20, bottom: 69 + h + 8, textAlign: "center", fontFamily: FONT_POP, fontSize: 40, color: last ? "#FFD2D2" : "#E6EBFF", opacity: clamp(t * 2) }}>{Math.round(b.value * clamp(t * 1.2))}</div>
                  <div style={{ position: "absolute", left: x - 10, width: bw + 20, bottom: 18, textAlign: "center", fontFamily: FONT_UI, fontWeight: 800, fontSize: 32, color: "#AEB8D8" }}>{b.label}</div>
                  {last && t >= 1 ? (
                    <div style={{ position: "absolute", left: x + bw / 2 - 62, bottom: 69 + h + 60, width: 124, textAlign: "center", padding: "6px 0", borderRadius: 20, background: "#E8323C", fontFamily: FONT_UI, fontWeight: 900, fontSize: 28, color: "#fff", transform: `scale(${spr(d - bAt - i * 3 - 12, fps, 8, 260, 0.5)})` }}>최다 ▲</div>
                  ) : null}
                </React.Fragment>
              );
            })}
          </div>
        ) : null}
        {c.note ? <div style={{ position: "absolute", top: panelTop + panelH + 20, left: 0, right: 0, textAlign: "center", fontFamily: FONT_UI, fontWeight: 600, fontSize: 28, color: "#8A94B8" }}>{c.note}</div> : null}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 60%, rgba(0,0,0,0.45) 100%)" }} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- EndCard (fixed branded outro)
export const ENDCARD_PRESSES: [number, number, number] = [6, 21, 36];
const BandAidIcon: React.FC<{ w: number; rot?: number; op?: number }> = ({ w, rot = -30, op = 1 }) => (
  <g transform={`rotate(${rot})`} opacity={op}>
    <rect x={-w / 2} y={-w * 0.17} width={w} height={w * 0.34} rx={w * 0.17} fill="#F3C9A0" stroke="#C99467" strokeWidth={w * 0.03} />
    <rect x={-w * 0.17} y={-w * 0.13} width={w * 0.34} height={w * 0.26} rx={w * 0.05} fill="#FBE3CB" />
    {[-0.36, -0.28, 0.28, 0.36].map((u, i) => (
      <circle key={i} cx={u * w} cy={(i % 2 ? 0.05 : -0.05) * w} r={w * 0.018} fill="#C99467" />
    ))}
  </g>
);
export const EndCardBg: React.FC<{ e: EndCardSpec; f: number; fps: number; W: number; H: number }> = ({ e, f, fps, W, H }) => {
  const pr = e.presses ?? ENDCARD_PRESSES;
  const pats = Array.from({ length: 16 }, (_, i) => ({ x: hash(i * 2.3) * W, y: ((hash(i * 5.1) * H + f * 0.6 * (0.5 + hash(i))) % (H + 80)) - 40, r: -40 + hash(i * 7) * 80, s: 60 + hash(i * 3) * 50 }));
  const btns = [
    { label: "구독", done: "구독중", y: 0.27, icon: "play" as const },
    { label: "좋아요", done: "좋아요", y: 0.44, icon: "thumb" as const },
    { label: "알림", done: "알림 켜짐", y: 0.61, icon: "bell" as const },
  ];
  const bwid = W * 0.5, bh = 132, bx = W * 0.33;
  const cntK = spr(f - 4, fps, 9, 240, 0.6);
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "linear-gradient(165deg, #C6F0DF 0%, #E5F6EC 45%, #FFF1DD 100%)" }}>
      <SvgFill W={W} H={H}>
        {pats.map((p, i) => (
          <g key={i} transform={`translate(${p.x} ${p.y})`}>
            <BandAidIcon w={p.s} rot={p.r} op={0.16} />
          </g>
        ))}
        <ellipse cx={W * 0.78} cy={H * 0.95} rx={W * 0.2} ry={H * 0.025} fill="#000" opacity={0.12} />
      </SvgFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 40% 40%, rgba(255,255,255,0.55) 0%, rgba(255,255,255,0) 55%)" }} />
      {btns.map((b, i) => {
        const tp = pr[i];
        const appear = spr(f - i * 3, fps, 10, 260, 0.6);
        const dp = f - tp;
        const press = dp >= 0 && dp < 4 ? 1 : dp >= 4 ? 1 - spr(dp - 4, fps, 8, 300, 0.4) : 0;
        const on = dp >= 2;
        const onK = spr(dp - 2, fps, 7, 260, 0.5);
        const cy = b.y * H;
        const depth = 14 * (1 - press * 0.75);
        const face = i === 0 ? (on ? "linear-gradient(180deg,#4A4D55,#2E3036)" : "linear-gradient(180deg,#FF4A4A,#CC1520)") : "linear-gradient(180deg,#FFFFFF,#EEF0F4)";
        const base = i === 0 ? (on ? "#1C1D21" : "#8E0E14") : "#B9BFCB";
        const txtCol = i === 0 ? "#fff" : on ? (i === 1 ? "#2F6BFF" : "#E89B00") : "#33363D";
        const ripple = dp >= 0 && dp < 16 ? eo(dp / 16) : -1;
        const wig = i === 2 && on ? Math.sin(dp * 0.9) * 26 * Math.exp(-dp / 14) : 0;
        const icon = (() => {
          const s = 64;
          if (b.icon === "play")
            return on ? (
              <svg width={s} height={s} viewBox="0 0 64 64"><path d="M14 33 L27 46 L51 19" fill="none" stroke="#fff" strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" /></svg>
            ) : (
              <svg width={s} height={s} viewBox="0 0 64 64"><rect x={4} y={12} width={56} height={40} rx={12} fill="#fff" /><path d="M27 22 L43 32 L27 42 Z" fill="#CC1520" /></svg>
            );
          if (b.icon === "thumb")
            return (
              <svg width={s} height={s} viewBox="0 0 64 64" style={{ transform: `scale(${on ? 1 + 0.35 * (1 - onK) + 0.0 : 1}) rotate(${on ? (1 - onK) * -20 : 0}deg)` }}>
                <path d="M8 28 H18 V56 H8 Z M22 28 L32 8 C38 8 40 12 39 18 L37 26 H52 C57 26 59 30 58 34 L54 52 C53 55 51 56 48 56 H22 Z" fill={on ? "#2F6BFF" : "none"} stroke={on ? "#1D4ED8" : "#33363D"} strokeWidth={4.5} strokeLinejoin="round" />
              </svg>
            );
          return (
            <svg width={s} height={s} viewBox="0 0 64 64" style={{ transform: `rotate(${wig}deg)`, transformOrigin: "50% 10%" }}>
              <path d="M32 6 C20 6 15 16 15 27 V40 L9 48 H55 L49 40 V27 C49 16 44 6 32 6 Z" fill={on ? "#FFC21A" : "none"} stroke={on ? "#B77900" : "#33363D"} strokeWidth={4.5} strokeLinejoin="round" />
              <path d="M25 52 C26 57 29 59 32 59 C35 59 38 57 39 52" fill="none" stroke={on ? "#B77900" : "#33363D"} strokeWidth={4.5} strokeLinecap="round" />
            </svg>
          );
        })();
        return (
          <div key={i} style={{ position: "absolute", left: bx - bwid / 2, top: cy - bh / 2, width: bwid, height: bh + 14, transform: `scale(${appear})`, opacity: clamp(appear * 1.5) }}>
            <div style={{ position: "absolute", left: 0, right: 0, top: 14, height: bh, borderRadius: bh / 2, background: base, boxShadow: "0 18px 26px rgba(0,0,0,0.22)" }} />
            <div style={{ position: "absolute", left: 0, right: 0, top: 14 - depth, height: bh, borderRadius: bh / 2, background: face, border: i === 0 ? "none" : "3px solid #D5DAE3", display: "flex", alignItems: "center", justifyContent: "center", gap: 18, boxShadow: "inset 0 5px 0 rgba(255,255,255,0.35)" }}>
              {icon}
              <span style={{ fontFamily: FONT_UI, fontWeight: 900, fontSize: 60, color: txtCol, letterSpacing: -1 }}>{on ? b.done : b.label}</span>
              {i === 1 && on && dp < 24 ? (
                <span style={{ position: "absolute", right: 40, top: -30 - dp * 2.2, fontFamily: FONT_POP, fontSize: 48, color: "#2F6BFF", opacity: clamp(1 - dp / 24) }}>+1</span>
              ) : null}
              {i === 2 && on ? (
                <svg width={200} height={120} style={{ position: "absolute", left: 30, top: 6, overflow: "visible" }} viewBox="0 0 200 120">
                  {[0, 1].map((j) => (
                    <path key={j} d={`M${56 - j * 14},${30 - j * 8} Q${44 - j * 18},${60} ${56 - j * 14},${90 + j * 8}`} fill="none" stroke="#F4A100" strokeWidth={5} strokeLinecap="round" opacity={clamp(1 - Math.abs(Math.sin(dp * 0.25 + j)) * 0.6)} />
                  ))}
                </svg>
              ) : null}
            </div>
            {ripple >= 0 ? (
              <div style={{ position: "absolute", left: bwid * 0.82 - 90 * ripple, top: 14 - depth + bh / 2 - 90 * ripple, width: 180 * ripple, height: 180 * ripple, borderRadius: "50%", border: `${8 * (1 - ripple)}px solid rgba(255,255,255,0.95)`, opacity: 1 - ripple }} />
            ) : null}
            {i === 0 && on && dp < 30 ? (
              <SvgFill W={bwid} H={bh}>
                <Sparkles x={bwid * 0.5} y={bh * 0.5} size={bh * 0.9} d={dp} n={7} />
              </SvgFill>
            ) : null}
          </div>
        );
      })}
      <div style={{ position: "absolute", left: W * 0.06, top: H * 0.06, transform: `scale(${cntK})`, transformOrigin: "0 50%", display: "flex", alignItems: "center", gap: 10, padding: "10px 26px 10px 14px", borderRadius: 40, background: "rgba(255,255,255,0.9)", border: "3px solid #2B2F36", boxShadow: "0 8px 0 rgba(0,0,0,0.12)" }}>
        <svg width={92} height={56} viewBox="-46 -28 92 56"><BandAidIcon w={78} rot={-20} /></svg>
        <span style={{ fontFamily: FONT_POP, fontSize: 50, color: "#E8323C" }}>× {e.bandaids}</span>
      </div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- dispatcher
export const WidgetView: React.FC<{ w: Widget; f: number; fps: number; W: number; H: number }> = ({ w, f, fps, W, H }) => {
  switch (w.kind) {
    case "stampX":
      return <StampX w={w} f={f} fps={fps} W={W} H={H} />;
    case "check":
      return <CheckBadge w={w} f={f} fps={fps} W={W} H={H} />;
    case "trace":
      return <ElectricTrace w={w} f={f} fps={fps} W={W} H={H} />;
    case "gauge":
      return <Gauge w={w} f={f} fps={fps} W={W} H={H} />;
    case "heat":
      return <HeatHaze w={w} f={f} W={W} H={H} />;
    case "stat":
      return <StatCard w={w} f={f} fps={fps} W={W} H={H} />;
    case "sparkles": {
      const d = f - w.at;
      return (
        <SvgFill W={W} H={H}>
          <Sparkles x={w.x * W} y={w.y * H} size={w.size * W} d={d} n={w.n ?? 6} seed={w.at} />
        </SvgFill>
      );
    }
    case "img": {
      const d = f - w.at;
      if (d < 0 || (w.until !== undefined && f > w.until)) return null;
      const ks = w.keys;
      let i = 0;
      while (i < ks.length - 1 && ks[i + 1].t <= d) i++;
      const a = ks[i], b = ks[Math.min(ks.length - 1, i + 1)];
      const t = b.t > a.t ? Easing.inOut(Easing.cubic)(clamp((d - a.t) / (b.t - a.t))) : 1;
      const L = (p: number, q: number) => p + (q - p) * t;
      const x = L(a.x, b.x) * W, y = L(a.y, b.y) * H, rot = L(a.rot ?? 0, b.rot ?? 0), sc = L(a.s ?? 1, b.s ?? 1);
      const ww = w.w * W;
      return (
        <Img
          src={staticFile(w.src)}
          style={{ position: "absolute", left: x, top: y, width: ww, transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${sc})`, filter: w.shadow === false ? undefined : "drop-shadow(0 18px 18px rgba(0,0,0,0.45))" }}
        />
      );
    }
    case "shade": {
      const d = f - w.at;
      if (d < 0) return null;
      return <AbsoluteFill style={{ backgroundColor: w.color ?? "#05070F", opacity: w.to * eo(d / (w.dur ?? 8)) }} />;
    }
    case "socket":
      return <SocketKR w={w} f={f} fps={fps} W={W} H={H} />;
    case "smoke":
      return <WispSmoke w={w} f={f} W={W} H={H} />;
    default:
      return null;
  }
};

// ---------------------------------------------------------------- Korean wall socket (+ plug push-in)
export const SocketKR: React.FC<{ w: Extract<Widget, { kind: "socket" }>; f: number; fps: number; W: number; H: number }> = ({ w, f, fps, W, H }) => {
  const d = f - w.at;
  if (d < 0) return null;
  const S = w.size * W, cx = w.x * W, cy = w.y * H, id = `sk${w.at}_${Math.round(w.x * 100)}`;
  const pd = w.plugAt !== undefined ? f - w.plugAt : -999;
  const plugIn = w.plugAt === undefined ? 0 : pd < -10 ? 0 : clamp((pd + 10) / 10);
  const seat = w.plugAt === undefined ? 0 : Easing.in(Easing.cubic)(plugIn);
  const gx = w.gang === 2 ? S * 0.47 : 0;
  const wells = w.gang === 2 ? [-S * 0.47, S * 0.47] : [0];
  const bump = pd >= 0 && pd < 8 ? Math.sin((pd / 8) * Math.PI) * 0.03 : 0;
  return (
    <SvgFill W={W} H={H}>
      <defs>
        <linearGradient id={`${id}p`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#FBFAF6" />
          <stop offset="1" stopColor="#D9D6CE" />
        </linearGradient>
        <radialGradient id={`${id}w`} cx="0.5" cy="0.4" r="0.6">
          <stop offset="0" stopColor="#E9E6DE" />
          <stop offset="0.75" stopColor="#C9C4BA" />
          <stop offset="1" stopColor="#A8A298" />
        </radialGradient>
        <linearGradient id={`${id}g`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#F2F2F2" />
          <stop offset="1" stopColor="#9EA3AB" />
        </linearGradient>
        <filter id={`${id}s`} x="-40%" y="-40%" width="180%" height="180%">
          <feDropShadow dx={S * 0.02} dy={S * 0.04} stdDeviation={S * 0.04} floodColor="#000" floodOpacity="0.45" />
        </filter>
      </defs>
      <g transform={`translate(${cx} ${cy}) scale(${1 + bump})`}>
        <g filter={`url(#${id}s)`}>
          <rect x={-S / 2 - gx} y={-S / 2} width={S + gx * 2} height={S} rx={S * 0.14} fill={`url(#${id}p)`} stroke="#B9B4AA" strokeWidth={S * 0.012} />
        </g>
        <rect x={-S * 0.44 - gx} y={-S * 0.44} width={S * 0.88 + gx * 2} height={S * 0.88} rx={S * 0.11} fill="none" stroke="#fff" strokeOpacity={0.8} strokeWidth={S * 0.01} />
        {wells.map((wx) => (
        <g key={wx} transform={`translate(${wx} 0)`}>
        <circle r={S * 0.33} fill={`url(#${id}w)`} stroke="#9C968C" strokeWidth={S * 0.012} />
        <circle r={S * 0.33} fill="none" stroke="#000" strokeOpacity={0.12} strokeWidth={S * 0.05} transform={`translate(0 ${-S * 0.012})`} />
        <rect x={-S * 0.035} y={-S * 0.335} width={S * 0.07} height={S * 0.06} rx={S * 0.01} fill={`url(#${id}g)`} />
        <rect x={-S * 0.035} y={S * 0.275} width={S * 0.07} height={S * 0.06} rx={S * 0.01} fill={`url(#${id}g)`} />
        {[-1, 1].map((k) => (
          <g key={k}>
            <circle cx={k * S * 0.13} cy={0} r={S * 0.052} fill="#2A2724" />
            <circle cx={k * S * 0.13} cy={-S * 0.012} r={S * 0.04} fill="#141210" />
          </g>
        ))}
        </g>
        ))}
        {w.plugAt !== undefined && plugIn > 0 ? (
          <g transform={`translate(${wells[0]} ${(1 - seat) * S * 0.08}) scale(${1.12 - 0.12 * seat})`} opacity={clamp(plugIn * 2)}>
            <path d={w.cable ?? `M 0 ${S * 0.28} C 0 ${S * 0.6}, ${S * 0.05} ${S * 0.9}, ${-S * 0.05} ${S * 1.6}`} fill="none" stroke="#3A3D44" strokeWidth={S * 0.075} strokeLinecap="round" />
            <circle r={S * 0.3} fill="#000" opacity={0.25} transform={`translate(${S * 0.03} ${S * 0.05})`} />
            <circle r={S * 0.3} fill="#F4F3EF" stroke="#BDB8AE" strokeWidth={S * 0.012} />
            <circle r={S * 0.23} fill="none" stroke="#D6D2C9" strokeWidth={S * 0.03} />
            <ellipse cx={-S * 0.08} cy={-S * 0.12} rx={S * 0.12} ry={S * 0.06} fill="#fff" opacity={0.7} />
            <rect x={-S * 0.06} y={S * 0.22} width={S * 0.12} height={S * 0.1} rx={S * 0.03} fill="#E2DFD8" />
          </g>
        ) : null}
      </g>
    </SvgFill>
  );
};

// ---------------------------------------------------------------- WispSmoke (soft, translucent, noise-displaced, drifting)
export const WispSmoke: React.FC<{ w: Extract<Widget, { kind: "smoke" }>; f: number; W: number; H: number }> = ({ w, f, W, H }) => {
  const d = f - w.at;
  const dur = w.dur ?? 50;
  if (d < 0 || d > dur || (w.until !== undefined && f > w.until)) return null;
  const R = w.size * W, x = w.x * W, y = w.y * H, id = `ws${w.at}_${Math.round(w.x * 100)}`;
  const t = d / dur;
  const grow = w.puff ? 0.45 + 0.75 * eo(d / 14) + 0.25 * t : 0.7 + 0.5 * t;
  const op = w.puff ? interpolate(d, [0, 3, dur * 0.45, dur], [0, 0.7, 0.45, 0], { extrapolateRight: "clamp" }) : Math.sin(Math.PI * t) * 0.7;
  const blobs = Array.from({ length: 9 }, (_, i) => {
    const a = hash(i * 3.3) * Math.PI * 2, rr = R * (0.15 + 0.45 * hash(i * 7.7)) * grow;
    const rise = d * (1.2 + 1.4 * hash(i * 1.3)) * (R / 150);
    const sway = Math.sin(d * 0.08 + i * 1.7) * R * 0.12;
    return { cx: Math.cos(a) * rr + sway, cy: Math.sin(a) * rr * 0.7 - rise, r: R * (0.32 + 0.25 * hash(i * 5.1)) * grow, o: 0.35 + 0.35 * hash(i * 9.9), warm: i % 3 === 0 };
  });
  return (
    <SvgFill W={W} H={H}>
      <defs>
        <radialGradient id={`${id}g`}>
          <stop offset="0" stopColor="#F4F1EC" stopOpacity="0.9" />
          <stop offset="0.45" stopColor="#C9C4BD" stopOpacity="0.55" />
          <stop offset="1" stopColor="#9C968F" stopOpacity="0" />
        </radialGradient>
        <radialGradient id={`${id}d`}>
          <stop offset="0" stopColor="#6E6862" stopOpacity="0.7" />
          <stop offset="1" stopColor="#4A4540" stopOpacity="0" />
        </radialGradient>
        <filter id={`${id}f`} x="-60%" y="-80%" width="220%" height="260%">
          <feTurbulence type="fractalNoise" baseFrequency={0.9 / R} numOctaves="3" seed={(w.at % 97) + 3} result="n" />
          <feOffset in="n" dx={0} dy={d * 1.5} result="n2" />
          <feDisplacementMap in="SourceGraphic" in2="n2" scale={R * 0.75} xChannelSelector="R" yChannelSelector="G" result="disp" />
          <feGaussianBlur in="disp" stdDeviation={R * 0.045} />
        </filter>
      </defs>
      <g transform={`translate(${x} ${y})`} opacity={op} filter={`url(#${id}f)`}>
        {blobs.map((b, i) => (
          <circle key={i} cx={b.cx} cy={b.cy} r={b.r} fill={`url(#${b.warm ? `${id}d` : `${id}g`})`} opacity={b.o} />
        ))}
      </g>
    </SvgFill>
  );
};
