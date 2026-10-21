import React, { useMemo } from "react";
import { AbsoluteFill, Easing, Freeze, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { EndCardBg, FullNumberCard, PlateView, WidgetView } from "./Widgets";
import { Alarm, Bubble, Cords, EmoteView, fxAt, NumberCard, StagePropView } from "./Stage";
import { blinkSchedule, camAt } from "./camera";
import { HostLayer } from "./HostLayer";
import { Grade, ParallaxBackground } from "./ParallaxBackground";
import { PropSlot } from "./PropSlot";
import { useEnvelope, useJson } from "./useEnvelope";
import { FADE_FRAMES, type BgMeta, type HostCue, type HostTimeline, type PoseAnchors } from "./types";

export type HostShortProps = { timeline: string; data?: HostTimeline };

/**
 * Silent 1080x1200 picture track for the tall FlipCut short. Subtitles / red [[keyword]] / title bar / CTA / credit
 * and the audio mix stay in the existing ffmpeg renderer (packages/render clip.ts) — this replaces only the
 * PIL crop + kenburns step of build_<slug>_tall.sh.
 */
export const HostShort: React.FC<HostShortProps> = ({ data }) => {
  const anchors = useJson<Record<string, PoseAnchors>>("host/anchors.json");
  const bgs = useJson<Record<string, BgMeta>>("host/bgs.json");
  const manifest = useJson<{ poses: Record<string, { file: string }> }>("host/manifest.json");
  const env = useEnvelope(data?.envelope);
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const blinks = useMemo(() => blinkSchedule(data?.seed ?? 7, durationInFrames, fps), [data?.seed, durationInFrames, fps]);
  if (!data || !anchors || !bgs || !manifest) return <AbsoluteFill style={{ backgroundColor: "#080E22" }} />;
  const cues = data.cues;
  const lw = data.loopWhip ?? 0;
  const common = { anchors, bgs, poseFiles: manifest.poses, bandaidSrc: data.bandaid ?? undefined, env, blinks, mouth: Boolean(data.mouth), width, height, fps };
  return (
    <AbsoluteFill style={{ backgroundColor: "#080E22" }}>
      {cues.map((cue, i) => {
        const len = cue.end - cue.start;
        const next = cues[i + 1];
        const tail = next && !(data.cuts || next.cut) ? FADE_FRAMES : 0;
        const prevPose = i > 0 ? cues[i - 1].pose : undefined;
        const isLast = i === cues.length - 1;
        return (
          <Sequence key={i} from={cue.start} durationInFrames={len + tail} name={`cue${i} ${cue.full ? "E0" : `${cue.pose}/${cue.bg}`}`}>
            <CueView
              cut={Boolean(data.cuts || cue.cut)}
              whipOut={isLast && lw > 0 ? { start: len - lw, frames: lw } : undefined}
              cue={cue}
              index={i}
              len={len}
              anchors={anchors}
              bgs={bgs}
              poseFiles={manifest.poses}
              poseChanged={cue.pose !== prevPose}
              prevBandaids={i > 0 ? cues[i - 1].bandaids ?? 0 : 0}
              bandaidSrc={data.bandaid ?? undefined}
              env={env}
              blinks={blinks}
              mouth={Boolean(data.mouth)}
              width={width}
              height={height}
              fps={fps}
            />
          </Sequence>
        );
      })}
      {lw > 0 && cues.length > 1 ? (
        <Sequence from={durationInFrames - lw} durationInFrames={lw} name="loop whip-in (cue0 @0)">
          <LoopWhipIn frames={lw} W={width}>
            <Freeze frame={0}>
              <CueView cue={cues[0]} index={0} len={cues[0].end - cues[0].start} poseChanged prevBandaids={0} cut {...common} />
            </Freeze>
          </LoopWhipIn>
        </Sequence>
      ) : null}
      {data.label ? <Img src={staticFile(data.label)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} /> : null}
    </AbsoluteFill>
  );
};

type Place = { x: number; floor: number; h: number };

/** incoming half of the loop seam: slides in from the right with motion blur, ending ~6% short of frame 0 */
const LoopWhipIn: React.FC<{ frames: number; W: number; children: React.ReactNode }> = ({ frames, W, children }) => {
  const f = useCurrentFrame();
  const e = Easing.out(Easing.cubic)((f + 1) / (frames + 1));
  const x = (1 - e) * W * 1.1;
  return <AbsoluteFill style={{ transform: `translateX(${x}px)`, filter: `blur(${(1 - e) * 26}px)` }}>{children}</AbsoluteFill>;
};

/** v2: pose / placement / flip at frame `f` from the cue base + beats (placement springs between beats). */
function hostStateAt(cue: HostCue, f: number, fps: number, base: Place, poseChanged: boolean) {
  let pose = cue.pose ?? "P01";
  let flip = Boolean(cue.flip);
  let lastChange = poseChanged ? 0 : -999;
  const cur: Place = { ...base };
  const beats = [...(cue.beats ?? [])].sort((a, b) => a.at - b.at);
  for (const b of beats) {
    if (b.at > f) break;
    if (b.pose && b.pose !== pose) {
      pose = b.pose;
      lastChange = b.at;
    }
    if (b.flip !== undefined) flip = b.flip;
    const k = spring({ frame: f - b.at, fps, config: { damping: 15, stiffness: 180, mass: 0.6 } });
    const prev = { ...cur };
    if (b.hostX !== undefined) cur.x = prev.x + (b.hostX - prev.x) * k;
    if (b.floorY !== undefined) cur.floor = prev.floor + (b.floorY - prev.floor) * k;
    if (b.hostH !== undefined) cur.h = prev.h + (b.hostH - prev.h) * k;
  }
  return { pose, flip, place: cur, sqFrame: lastChange > -999 ? f - lastChange : undefined };
}

const CueView: React.FC<{
  cut?: boolean;
  whipOut?: { start: number; frames: number };
  cue: HostCue;
  index: number;
  len: number;
  anchors: Record<string, PoseAnchors>;
  bgs: Record<string, BgMeta>;
  poseFiles: Record<string, { file: string }>;
  poseChanged: boolean;
  prevBandaids: number;
  bandaidSrc?: string;
  env: (f: number) => number;
  blinks: number[];
  mouth: boolean;
  width: number;
  height: number;
  fps: number;
}> = ({ cut, whipOut, cue, index, len, anchors, bgs, poseFiles, poseChanged, prevBandaids, bandaidSrc, env, blinks, mouth, width, height, fps }) => {
  const frame = useCurrentFrame();
  const opacity = index === 0 || cut ? 1 : interpolate(frame, [0, FADE_FRAMES], [0, 1], { extrapolateRight: "clamp" });
  let body: React.ReactNode;
  let flash = 0;
  const widgets = (ff: number) => (cue.widgets ?? []).map((w, i) => <WidgetView key={`w${i}`} w={w} f={ff} fps={fps} W={width} H={height} />);
  if (cue.fullCard) {
    const fxs = fxAt(cue.fx, frame, fps, width, height, { x: width / 2, y: height * 0.4 });
    flash = fxs.flash;
    body = (
      <AbsoluteFill style={{ transform: `translate(${fxs.tx}px, ${fxs.ty}px) scale(${fxs.scale})`, transformOrigin: `${fxs.ox}px ${fxs.oy}px` }}>
        <FullNumberCard c={cue.fullCard} f={frame} fps={fps} W={width} H={height} />
        {widgets(frame)}
      </AbsoluteFill>
    );
  } else if (cue.full) {
    const c = camAt(cue.cam ?? "punch", frame, len);
    body = (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img src={staticFile(cue.full)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `translateX(${c.bgX * 100}%) scale(${c.bgScale})` }} />
      </AbsoluteFill>
    );
  } else {
    const bg = bgs[cue.bg ?? "B10"];
    if (!bg) throw new Error(`HostShort: unknown bg ${cue.bg}`);
    const an0 = anchors[cue.pose ?? "P01"];
    if (!an0) throw new Error(`HostShort: unknown pose ${cue.pose}`);
    const base: Place = { x: cue.hostX ?? bg.hostX ?? 0.5, floor: cue.floorY ?? bg.floorY ?? 0.92, h: cue.hostH ?? an0.heightFrac ?? 0.55 };
    // fx need the head position at the raw frame; animations use the (possibly frozen) frame
    const raw = hostStateAt(cue, frame, fps, base, poseChanged);
    const headOf = (st: ReturnType<typeof hostStateAt>, f: number) => {
      const an = anchors[st.pose];
      const c = camAt(cue.cam, f, len);
      const Hpx = st.place.h * height, px = an.px ?? [1000, 1000], Wb = (Hpx * px[0]) / px[1], s = c.hostScale;
      const footX = (st.place.x + c.hostX) * width, footY = st.place.floor * height;
      const hd = an.head ?? { x: 0.5, y: 0.12, w: 0.25, rot: 0 };
      const dir = st.flip ? -1 : 1;
      return { x: footX + dir * (hd.x - an.foot[0]) * Wb * s, y: footY + (hd.y - an.foot[1]) * Hpx * s, hw: hd.w * Wb * s * 1.9 };
    };
    const fxs = fxAt(cue.fx, frame, fps, width, height, cue.noHost ? { x: width / 2, y: height * 0.45 } : headOf(raw, frame));
    flash = fxs.flash;
    const f = fxs.frozenAt ?? frame;
    const st = fxs.frozenAt !== null ? hostStateAt(cue, f, fps, base, poseChanged) : raw;
    const an = anchors[st.pose];
    const poseFile = poseFiles[st.pose]?.file;
    if (!an || !poseFile) throw new Error(`HostShort: unknown pose ${st.pose}`);
    const head = cue.noHost ? { x: width / 2, y: height * 0.35, hw: width * 0.25 } : headOf(st, f);
    const abs = cue.start + f;
    const slot = cue.prop ? cue.propSlot ?? "side" : undefined;
    const back = (cue.props ?? []).filter((p) => !p.front);
    const front = (cue.props ?? []).filter((p) => p.front);
    body = (
      <AbsoluteFill
        style={{
          transform: `translate(${fxs.tx}px, ${fxs.ty}px) scale(${fxs.scale})`,
          transformOrigin: `${fxs.ox}px ${fxs.oy}px`,
          filter: fxs.desat ? `saturate(${1 - fxs.desat}) contrast(1.08)` : undefined,
        }}
      >
        {cue.plate ? (
          <PlateView p={cue.plate} f={f} len={len} W={width} H={height} />
        ) : cue.endCard ? (
          <EndCardBg e={cue.endCard} f={f} fps={fps} W={width} H={height} />
        ) : (
          <ParallaxBackground bg={bg} frame={f} len={len} cam={cue.cam} />
        )}
        {back.map((p, i) => <StagePropView key={`b${i}`} p={p} f={f} fps={fps} W={width} H={height} />)}
        {cue.cords ? <Cords cords={cue.cords} f={f} W={width} H={height} /> : null}
        {slot === "side" ? (
          <PropSlot src={cue.prop!} mode="side" frame={f} fps={fps} width={width} height={height} hostX={bg.hostX} floorY={bg.floorY} hostH={height * (an.heightFrac ?? 0.55)} flip={cue.flip} />
        ) : null}
        {cue.noHost ? null : <HostLayer
          src={`host/${poseFile}`}
          anchors={an}
          bg={bg}
          frame={f}
          absFrame={abs}
          len={len}
          fps={fps}
          width={width}
          height={height}
          cam={cue.cam}
          flip={st.flip}
          poseChanged={poseChanged}
          env={env(cue.start + frame)}
          blinks={fxs.frozenAt !== null ? [] : blinks}
          mouth={mouth}
          handProp={slot === "hand" ? cue.prop : undefined}
          bandaids={cue.bandaids}
          prevBandaids={prevBandaids}
          bandaidAt={cue.bandaidAt}
          bandaidSrc={bandaidSrc}
          place={st.place}
          sqFrame={st.sqFrame}
          bouncy={Boolean(cue.beats || cue.hostX !== undefined)}
        />}
        {front.map((p, i) => <StagePropView key={`f${i}`} p={p} f={f} fps={fps} W={width} H={height} />)}
        {widgets(f)}
        {slot === "center" ? <PropSlot src={cue.prop!} mode="center" frame={f} fps={fps} width={width} height={height} /> : null}
        {(cue.emotes ?? []).map((e, i) => (
          <EmoteView key={`e${i}`} e={e} f={f} fps={fps} headX={head.x} headY={head.y} hw={head.hw} W={width} H={height} flip={st.flip} />
        ))}
        {cue.bubble ? <Bubble text={cue.bubble.text} f={f - cue.bubble.at} until={cue.bubble.until !== undefined ? cue.bubble.until - cue.bubble.at : undefined} headX={head.x} headY={head.y} hw={head.hw} side={cue.bubble.side ?? (head.x > width / 2 ? "l" : "r")} W={width} fps={fps} /> : null}
        {cue.card ? <NumberCard c={cue.card} f={f} fps={fps} W={width} H={height} /> : null}
        {cue.alarm ? <Alarm a={cue.alarm} f={f} /> : null}
      </AbsoluteFill>
    );
  }
  let wt = "", wf: string | undefined;
  if (whipOut && frame >= whipOut.start) {
    const e = Easing.in(Easing.cubic)((frame - whipOut.start + 1) / (whipOut.frames + 1));
    wt = `translateX(${-e * width * 1.1}px)`;
    wf = `blur(${e * 26}px)`;
  }
  return (
    <AbsoluteFill style={{ opacity, overflow: "hidden", transform: wt || undefined, filter: wf }}>
      {body}
      {cue.endCard ? null : <Grade />}
      {cue.dim ? <AbsoluteFill style={{ backgroundColor: "#000", opacity: 1 - cue.dim }} /> : null}
      {flash > 0 ? <AbsoluteFill style={{ backgroundColor: "#fff", opacity: flash }} /> : null}
    </AbsoluteFill>
  );
};
